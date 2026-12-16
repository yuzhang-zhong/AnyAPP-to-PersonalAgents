"""Tests for the catalog tool (scripts/anyapp.py) and the catalog itself.

Run from the repository root:  python3 -m unittest discover -s tests -v
Standard library only. Nothing here writes inside the repository: every file a
test creates lives in a temporary folder.
"""
import copy
import filecmp
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "anyapp-to-personalagents"
SCRIPT = SKILL / "scripts" / "anyapp.py"
CATALOG = SKILL / "catalog"
RUNTIME = SKILL / "scripts" / "runtime"
LOOPS = ("feed", "coach", "studio", "ledger", "guide")
NAME = re.compile(r"^[a-z0-9-]+$")


def load_anyapp():
    spec = importlib.util.spec_from_file_location("anyapp_cli", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


anyapp = load_anyapp()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def catalog_files():
    return sorted(p for p in CATALOG.glob("*.json") if not p.name.startswith("_"))


def sound_by_loop():
    """The first blueprint of each loop that loads and validates, found at test time."""
    found = {}
    for path in catalog_files():
        try:
            bp = read(path)
        except ValueError:
            continue
        if isinstance(bp, dict) and bp.get("loop") in LOOPS and bp["loop"] not in found:
            try:
                sound = not anyapp.validate(bp)
            except Exception:
                sound = False
            if sound:
                found[bp["loop"]] = path
    return found


def frontmatter(text):
    """The key: value lines between the two --- markers at the top of SKILL.md."""
    lines = text.split("\n")
    if lines[0] != "---" or "---" not in lines[1:]:
        raise AssertionError("SKILL.md does not open with a frontmatter block")
    fields = {}
    for line in lines[1:lines.index("---", 1)]:
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    return fields


def fill_todos(node):
    """Replace every TODO string in a skeleton with real text."""
    if isinstance(node, dict):
        return {key: fill_todos(value) for key, value in node.items()}
    if isinstance(node, list):
        return [fill_todos(value) for value in node]
    if isinstance(node, str) and "TODO" in node:
        return "Filled in by the test."
    return node


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="anyapp-cli-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def cli(self, *args, script=SCRIPT, code=0):
        env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8",
                   ANYAPP_HOME=str(self.tmp / "state"))
        done = subprocess.run([sys.executable, str(script)] + [str(a) for a in args],
                              capture_output=True, text=True, encoding="utf-8", env=env)
        self.assertEqual(done.returncode, code,
                         f"{Path(script).name} {' '.join(map(str, args))}\n{done.stdout}\n{done.stderr}")
        return done

    def out(self, *args, **kwargs):
        return json.loads(self.cli(*args, **kwargs).stdout)

    def example(self, name="ximalaya"):
        return read(CATALOG / f"{name}.json")

    def write(self, name, data):
        path = self.tmp / name
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return path


class Validate(Base):
    def test_accepts_the_reference_blueprints(self):
        for name in ("ximalaya", "duolingo", "camscanner"):
            with self.subTest(blueprint=name):
                self.assertEqual(anyapp.validate(self.example(name)), [])

    def broken(self, change, expect, name="ximalaya"):
        bp = self.example(name)
        change(bp)
        errs = anyapp.validate(bp)
        self.assertTrue(any(expect in e for e in errs), f"expected {expect!r} in {errs}")
        return bp

    def test_text_field_missing_zh(self):
        self.broken(lambda bp: bp.update(job={"en": "English only"}), "job: needs text")
        self.broken(lambda bp: bp["stages"][0].update(do={"en": "English only"}), "stages[0].do: needs text")
        self.broken(lambda bp: bp["unit"].update(name={"en": "episode", "zh": "  "}), "unit.name: needs text")

    def test_he_or_she_about_the_person_is_a_problem(self):
        self.broken(lambda bp: bp["stages"][0]["do"].update(zh="把清单给用户看，让他划掉已经会的。"),
                    "stages[0].do.zh: says he or she")
        self.broken(lambda bp: bp["sources"][0].update(en="Notes she wrote last week."), "sources[0].en: says he or she")
        bp = self.example()
        bp["stages"][0]["do"]["zh"] += "其他来源、他们和他人的说法都不算。"
        bp["example"]["result"]["en"] = "Reply \"let her find the letter\" and chapter two follows it."
        self.assertEqual(anyapp.validate(bp), [])

    def test_unknown_capability(self):
        self.broken(lambda bp: bp["caps"]["preferred"].append("teleport"), "unknown capability 'teleport'")
        self.broken(lambda bp: bp["stages"][0].update(needs=["teleport"]), "unknown capability 'teleport'")

    def test_preferred_capability_needs_a_fallback(self):
        def drop_fallback(bp):
            preferred = bp["caps"]["preferred"]
            stage = next(s for s in bp["stages"] if set(s.get("needs") or []) & set(preferred))
            stage.pop("fallback")
            self.cap = next(n for n in stage["needs"] if n in preferred)

        self.broken(drop_fallback, "is optional, so it needs a fallback")
        self.assertIn(self.cap, self.example()["caps"]["preferred"])

    def test_required_capability_needs_no_fallback(self):
        bp = self.example()
        bp["stages"][0]["needs"] = ["write"]
        self.assertEqual(anyapp.validate(bp), [])

    def test_fallback_must_match_needs(self):
        self.broken(lambda bp: bp["stages"][0].update(fallback={"web": "no web"}), "web is not in needs")

    def test_size_min_above_max(self):
        def flip(bp):
            size = bp["unit"]["size"]
            size["min"] = size["max"] + 1

        self.broken(flip, "unit.size: numbers with min <= default <= max")

    def test_leftover_todo(self):
        self.broken(lambda bp: bp["job"].update(en="TODO: say what the app is for"),
                    "1 TODO still to replace: job.en")

    def test_enums_and_counts(self):
        self.broken(lambda bp: bp.update(schema=1), "schema: must be 2")
        self.broken(lambda bp: bp.update(loop="social"), "loop: one of")
        self.broken(lambda bp: bp.update(verdict="network-bound"), "verdict: one of")
        self.broken(lambda bp: bp["unit"].update(format="hologram"), "unit.format: one of")
        self.broken(lambda bp: bp["caps"].update(required=[]), "caps.required: must include write")
        self.broken(lambda bp: bp.update(stages=bp["stages"][:2]), "stages: 3 to 10")
        self.broken(lambda bp: bp.update(id="Not A Slug"), "id: lowercase words joined by hyphens")
        self.broken(lambda bp: bp["app"].update(checked="yesterday"), "app.checked: YYYY-MM-DD")

    def test_cli_reports_a_broken_file(self):
        bp = self.example()
        bp["job"] = {"en": "English only"}
        path = self.write("broken.json", bp)
        report = json.loads(self.cli("validate", path, code=1).stdout)
        self.assertFalse(report["ok"])
        self.assertIn("broken.json", report["problems"])
        good = self.write("good.json", self.example())
        self.assertTrue(self.out("validate", good)["ok"])


class Fit(Base):
    TABLE = {
        "people": ("network-bound", None), "inventory": ("network-bound", None),
        "payments": ("network-bound", None), "device": ("network-bound", None),
        "content": ("rebuild", "feed"), "practice": ("rebuild", "coach"),
        "decision": ("rebuild", "guide"),
        "own-files": ("companion", "studio"), "own-records": ("companion", "ledger"),
    }

    def test_table_covers_every_value(self):
        self.assertEqual(set(self.TABLE), set(anyapp.FIT))

    def test_decision_table(self):
        for value, (verdict, loop) in self.TABLE.items():
            with self.subTest(value=value):
                got = self.out("fit", "--value", value, "--connector", "no")
                self.assertEqual((got["verdict"], got["loop"]), (verdict, loop))
                self.assertTrue(got["reason"] and got["next"])
                if loop:
                    self.assertIn(f"--loop {loop}", got["next"])

    def test_connector_wins_over_a_rebuild(self):
        for value, (verdict, _) in self.TABLE.items():
            with self.subTest(value=value):
                got = self.out("fit", "--value", value, "--connector", "yes")
                if verdict == "network-bound":
                    self.assertEqual((got["verdict"], got["loop"]), ("network-bound", None))
                else:
                    self.assertEqual((got["verdict"], got["loop"]), ("use-connector", None))

    def test_a_connector_does_not_make_a_network_app_rebuildable(self):
        got = self.out("fit", "--value", "people", "--connector", "yes")
        self.assertEqual(got["verdict"], "network-bound")
        self.assertIn("connector", got["route"])
        self.assertNotIn("route", self.out("fit", "--value", "people", "--connector", "no"))

    def test_values_are_listed_with_their_meaning(self):
        got = self.out("fit", "--values")
        self.assertEqual(set(got["values"]), set(anyapp.FIT))
        self.assertTrue(all(v["means"] for v in got["values"].values()))
        self.assertEqual(got, self.out("fit"))
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        for value in anyapp.FIT:
            self.assertIn(f"`{value}`", skill, f"SKILL.md does not name the fit value {value}")

    def test_unknown_connector_asks_to_check_first(self):
        got = self.out("fit", "--value", "content")
        self.assertEqual(got["verdict"], "rebuild")
        self.assertIn("connector", got["note"])
        self.assertNotIn("note", self.out("fit", "--value", "people"))

    def test_bad_value_is_refused(self):
        self.cli("fit", "--value", "magic", code=2)


    def test_closed_connector_has_a_road_and_chinese_reads_chinese(self):
        closed = self.out("fit", "--value", "own-records", "--connector", "yes", "--can-connect", "no", "--lang", "zh")
        self.assertEqual((closed["verdict"], closed["loop"]), ("companion", "ledger"))
        self.assertIn("连接器", closed["reason"])
        self.assertIn("list --loop ledger", closed["next"])
        self.assertIn("--lang zh", closed["next"])
        told = self.out("fit", "--value", "own-records", "--connector", "yes")
        self.assertEqual(told["verdict"], "use-connector")
        self.assertIn("--can-connect no", told["next"])                # the way on is named, not left to guess
        # A network-bound app stays network-bound whatever the host can connect.
        self.assertEqual(self.out("fit", "--value", "people", "--connector", "yes", "--can-connect", "no")["verdict"],
                         "network-bound")
        self.assertIn("重建不了", self.out("fit", "--value", "inventory", "--lang", "zh")["reason"])
        self.assertIn("练习", self.out("fit", "--values", "--lang", "zh")["values"]["practice"]["means"])


class New(Base):
    def test_skeleton_fails_until_todos_are_replaced(self):
        for loop in LOOPS:
            with self.subTest(loop=loop):
                path = self.tmp / f"new-{loop}.json"
                made = self.out("new", f"demo-{loop}", "--name", "Demo App", "--loop", loop, "--out", path)
                self.assertTrue(made["ok"])
                skeleton = read(path)
                self.assertEqual((skeleton["id"], skeleton["loop"], skeleton["app"]["name"]),
                                 (f"demo-{loop}", loop, "Demo App"))
                report = json.loads(self.cli("validate", path, code=1).stdout)
                self.assertTrue(any("TODO still to replace: app.category" in e
                                    for e in report["problems"][path.name]))

                filled = fill_todos(skeleton)
                filled["app"]["checked"] = "2026-01-01"
                filled["unit"]["format"] = "text"
                filled["unit"]["size"].update(min=1, default=2, max=3)
                path.write_text(json.dumps(filled, ensure_ascii=False), encoding="utf-8")
                self.assertEqual(anyapp.validate(filled), [])
                self.assertTrue(self.out("validate", path)["ok"])

    def test_prints_to_stdout_without_out(self):
        skeleton = json.loads(self.cli("new", "demo", "--name", "Demo", "--loop", "feed").stdout)
        self.assertEqual(skeleton["schema"], 2)
        self.assertTrue(any("TODO still to replace" in e for e in anyapp.validate(skeleton)))

    def test_one_language_skeleton_halves_the_writing(self):
        both = json.loads(self.cli("new", "demo", "--name", "Demo", "--loop", "feed").stdout)
        made = self.out("new", "demo-zh", "--name", "演示", "--loop", "feed", "--lang", "zh", "--out", self.tmp)
        path = Path(made["out"])
        self.assertEqual(path, self.tmp / "demo-zh.json")                       # a folder is a fine --out
        one = read(path)
        self.assertEqual((one["lang"], one["job"]), ("zh", "TODO"))
        self.assertLess(len(anyapp.todo_paths(one)), len(anyapp.todo_paths(both)) * 0.7)
        self.assertIn("note", self.out("new", "ximalaya", "--name", "X", "--loop", "feed", "--out", self.tmp))
        filled = fill_todos(one)
        filled["app"]["checked"] = "2026-01-01"
        filled["unit"]["format"] = "text"
        filled["unit"]["size"].update(min=1, default=2, max=3)
        path.write_text(json.dumps(filled, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(anyapp.validate(filled), [])
        skill = self.out("scaffold", path, "--out", self.tmp / "skills")         # no --lang: the blueprint's own
        self.assertEqual(skill["skill"], "my-demo-zh")
        mine = dict(filled, id="my-notes")                                      # the id SKILL.md's example uses
        (self.tmp / "my-notes.json").write_text(json.dumps(mine, ensure_ascii=False), encoding="utf-8")
        self.assertEqual(self.out("scaffold", self.tmp / "my-notes.json", "--out", self.tmp / "skills")["skill"],
                         "my-notes")                                            # not my-my-notes
        text = (Path(skill["path"]) / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("## 第一次运行", text)

    def test_chinese_skeleton_gives_chinese_hints_and_real_flags(self):
        bp = json.loads(self.cli("new", "my-notes", "--name", "笔记", "--loop", "ledger", "--lang", "zh").stdout)
        self.assertNotIn("usage", bp["app"])                          # one person: no usage figure to research
        does = [stage["do"] for stage in bp["stages"]]
        self.assertTrue(all(text.startswith("TODO：") for text in does), does)
        self.assertIn("--at YYYY-MM-DD", does[0])
        self.assertIn("unit_id", does[1])
        both = json.loads(self.cli("new", "my-notes", "--name", "Notes", "--loop", "ledger").stdout)
        self.assertIn("usage", both["app"])
        self.assertTrue(both["stages"][0]["do"]["zh"].startswith("TODO："))
        # Every flag a hint names is one the engine takes.
        helps = {}
        for loop in LOOPS:
            for _, _, text in anyapp.SKELETON_STAGES[loop]:
                for command in re.findall(r"`app\.py ([^`]+)`", text):
                    words = command.split()
                    name = words[:2] if words[0] in ("card", "job") else words[:1]
                    key = " ".join(name)
                    if key not in helps:
                        done = subprocess.run([sys.executable, str(RUNTIME / "app.py"), *name, "--help"],
                                              capture_output=True, text=True)
                        self.assertEqual(done.returncode, 0, key)
                        helps[key] = done.stdout
                    for flag in re.findall(r"--[a-z-]+", command):
                        self.assertIn(flag, helps[key], f"{key}: {flag}")
            self.assertEqual(len(anyapp.SKELETON_STAGES[loop]), len(anyapp.SKELETON_STAGES_ZH[loop]), loop)

    def test_validate_names_every_todo_and_wants_a_size(self):
        bp = json.loads(self.cli("new", "demo", "--name", "Demo", "--loop", "guide").stdout)
        errs = anyapp.validate(bp)
        left = anyapp.todo_paths(bp)
        self.assertGreater(len(left), 12)
        line = [e for e in errs if "TODO still to replace" in e][0]
        for path in left:
            self.assertIn(path, line)
        self.assertNotIn(" more", line)
        self.assertTrue(any("unit.size.default: above zero" in e for e in errs), errs)

    def test_bad_id_is_refused(self):
        done = self.cli("new", "Bad Id", "--name", "Demo", "--loop", "feed", code=2)
        self.assertIn("error", json.loads(done.stderr))


class Find(Base):
    def test_by_chinese_name(self):
        got = self.out("find", "喜马拉雅")
        self.assertEqual(got["matches"][0]["id"], "ximalaya")
        self.assertEqual(got["next"], "anyapp.py show ximalaya")

    def test_next_step_keeps_the_language(self):
        self.assertEqual(self.out("find", "喜马拉雅", "--lang", "zh")["next"], "anyapp.py show ximalaya --lang zh")

    def test_by_alias(self):
        aliases = self.example()["app"]["aliases"]
        self.assertTrue(aliases, "ximalaya.json lists no aliases")
        for alias in aliases:
            with self.subTest(alias=alias):
                self.assertEqual(self.out("find", alias)["matches"][0]["id"], "ximalaya")
        self.assertEqual(self.out("find", "XIMALAYA  fm")["matches"][0]["id"], "ximalaya")

    def test_excluded_app_is_reported(self):
        got = self.out("find", "微信")
        names = [item["name"] for item in got["excluded"]]
        self.assertIn("WeChat", names)
        wechat = got["excluded"][names.index("WeChat")]
        self.assertEqual(wechat["verdict"], "network-bound")
        self.assertTrue(wechat["reason"]["en"] and wechat["reason"]["zh"])
        self.assertIn("out of scope", got["next"])

    def test_unknown_app_points_to_the_fit_gate(self):
        got = self.out("find", "zzqx-no-such-app")
        self.assertEqual((got["matches"], got["similar"], got["excluded"]), ([], [], []))
        self.assertIn("fit", got["next"])
        self.assertIn("what the app does", got["next"])

    def test_by_what_the_app_does(self):
        table = {"播客": "ximalaya", "背单词": "baicizhan", "记账": "rocket-money", "冥想": "calm", "健身": "keep",
                 "菜谱": "xiachufang", "天气": "moji-weather", "扫描": "camscanner", "剪辑": "jianying",
                 "翻译": "google-translate", "跑步": "nike-run-club", "相册": "google-photos", "简历": "linkedin",
                 "解谜": "nyt-games", "podcast": "ximalaya", "a meditation app": "calm", "这个背单词的软件": "baicizhan",
                 "flashcards": "anki", "weather": "moji-weather"}
        for query, expected in table.items():
            with self.subTest(query=query):
                got = self.out("find", query)
                ids = [m["id"] for m in got["matches"] + got["similar"]]
                self.assertIn(expected, ids)
                self.assertTrue(got["next"])
                self.assertLessEqual(len(got["similar"]), 3)

    def test_every_blueprint_can_be_found_by_its_job(self):
        for path in catalog_files():
            bp = read(path)
            words = anyapp.KEYWORDS.get(bp["id"], "").split()
            self.assertTrue(any(re.search(r"[^\x00-\x7f]", w) for w in words), f"{bp['id']}: no Chinese search words")
            self.assertTrue(any(re.fullmatch(r"[a-z]+", w) for w in words), f"{bp['id']}: no English search words")

    def test_unlisted_app_with_a_hint_gets_the_nearest(self):
        bare = self.out("find", "Headspace")
        self.assertEqual((bare["matches"], bare["similar"]), ([], []))
        hinted = self.out("find", "Headspace", "--like", "meditation")
        self.assertEqual([m["id"] for m in hinted["similar"]], ["calm"])
        self.assertIn("show ID --json", hinted["next"])

    def test_short_and_empty_queries(self):
        for query in ("", "a", "app", "这个软件", "the"):
            with self.subTest(query=query):
                done = self.cli("find", query, code=2)
                self.assertIn("at least two letters", json.loads(done.stderr.strip().splitlines()[-1])["error"])
        self.assertEqual(self.out("find", "ke")["matches"], [])                  # not Keep, not anything
        self.assertEqual([m["id"] for m in self.out("find", "nyt")["matches"]], ["nyt-games"])
        self.assertEqual(self.out("find", "keep")["next"], "anyapp.py show keep")

    def test_connector_apps_say_how_to_connect(self):
        got = self.out("find", "Notion")
        notion = next(item for item in got["excluded"] if item["name"] == "Notion")
        self.assertEqual(notion["verdict"], "use-connector")
        self.assertTrue(notion["how"]["en"] and notion["how"]["zh"])
        self.assertNotIn("http", notion["how"]["en"])
        self.assertIn("`how`", got["next"])
        listed = read(CATALOG / "_excluded.json")["apps"]
        for item in listed:
            self.assertEqual("how" in item, item["verdict"] == "use-connector", item["name"])


class ReadCatalog(Base):
    def test_list_and_filters(self):
        everything = self.out("list")
        self.assertEqual(everything["count"], len(everything["apps"]))
        self.assertGreaterEqual(everything["count"], 3)
        coach = self.out("list", "--loop", "coach")
        self.assertTrue(coach["apps"])
        self.assertEqual({app["loop"] for app in coach["apps"]}, {"coach"})

    def test_show_in_both_languages(self):
        english = self.cli("show", "ximalaya").stdout
        chinese = self.cli("show", "ximalaya", "--lang", "zh").stdout
        self.assertTrue(english.startswith("# Ximalaya"))
        self.assertIn("## Stages", english)
        self.assertIn("## 步骤", chinese)
        self.assertEqual(self.out("show", "ximalaya", "--json"), self.example())
        self.cli("show", "zzqx-no-such-app", code=2)

    def test_check_resolves_fallbacks(self):
        bp = self.example()
        got = self.out("check", "ximalaya")
        self.assertTrue(got["runnable"])
        research = next(s for s in got["stages"] if "web" in s.get("missing", []))
        self.assertIn("web", research["fallback"])
        self.assertFalse(got["full_quality"])
        declared = self.out("check", "ximalaya", "--have", "web")
        self.assertTrue(declared["caps"]["web"])
        self.assertFalse(any("web" in s.get("missing", []) for s in declared["stages"]))
        self.assertEqual([s["id"] for s in got["stages"]], [s["id"] for s in bp["stages"]])

    def test_check_says_when_nothing_can_schedule(self):
        got = self.out("check", "ximalaya", "--have", "web", "--lang", "zh")
        self.assertTrue(got["needs_telling"] and got["rhythm"]["degraded"])
        self.assertRegex(got["rhythm"]["say"], r"[\u4e00-\u9fff]")
        self.assertIn("by itself", self.out("check", "ximalaya")["rhythm"]["say"])
        self.assertNotIn("rhythm", self.out("check", "ximalaya", "--have", "web,schedule"))
        self.assertFalse(self.out("check", "ximalaya")["caps"]["schedule"])      # never guessed from cron
        self.assertNotIn("rhythm", self.out("check", "camscanner"))            # on demand: nothing to schedule


class Scaffold(Base):
    def check_frontmatter(self, text, where):
        fields = frontmatter(text)
        self.assertEqual(set(fields), {"name", "description"}, where)
        name, raw = fields["name"], fields["description"]
        self.assertRegex(name, NAME, where)
        self.assertLessEqual(len(name), 64, where)
        self.assertTrue(len(raw) >= 2 and raw[0] == raw[-1] == '"', f"{where}: description is not quoted")
        description = raw[1:-1]
        self.assertTrue(description.strip(), where)
        self.assertLessEqual(len(description), 1024, where)
        for char in "<>":
            self.assertNotIn(char, description, where)
        for char in ('"', "\\"):
            self.assertNotIn(char, description, f"{where}: {char!r} breaks the quoted YAML string")
        return name

    def test_every_skill_carries_its_engine_and_graph(self):
        for app, name_en, name_zh in (("ximalaya", "Recommender", "推荐系统"), ("anki", "Knowledge tracing", "掌握度追踪"),
                                      ("rocket-money", "Anomaly and trend detection", "异常和趋势检测")):
            self.out("scaffold", app, "--out", self.tmp / "en", "--name", app + "-en")
            self.out("scaffold", app, "--out", self.tmp / "zh", "--lang", "zh", "--name", app + "-zh")
            en = (self.tmp / "en" / (app + "-en") / "SKILL.md").read_text(encoding="utf-8")
            zh = (self.tmp / "zh" / (app + "-zh") / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("## Engine", en)
            self.assertIn(f"**{name_en}.**", en)
            self.assertIn("## 引擎", zh)
            self.assertIn(f"**{name_zh}。**", zh)
            for text in (en, zh):
                self.assertIn("scripts/app.py rank", text)
                self.assertIn("graph --format mermaid", text)

    def test_graph_command(self):
        graph = self.out("graph", "zhihu")
        self.assertEqual(graph["loop"], "guide")
        self.assertEqual(graph["analysis"]["engine"], "Learning to rank")
        self.assertEqual(graph["cycle"][0], "engine")
        mermaid = self.cli("graph", "zhihu", "--format", "mermaid", "--lang", "zh").stdout
        self.assertTrue(mermaid.startswith("flowchart LR"))
        self.assertIn("排序学习", mermaid)

    def test_writes_a_standalone_skill(self):
        made = self.out("scaffold", "ximalaya", "--out", self.tmp / "skills")
        root = self.tmp / "skills" / "my-ximalaya"
        self.assertEqual((made["skill"], Path(made["path"])), ("my-ximalaya", root))
        for rel in ("SKILL.md", "blueprint.json", "scripts/app.py", "scripts/kit.py"):
            self.assertTrue((root / rel).is_file(), rel)
            self.assertIn(rel, made["files"])
        self.assertEqual(read(root / "blueprint.json"), {**self.example(), "lang": "en"})
        for file in ("app.py", "kit.py"):
            self.assertTrue(filecmp.cmp(root / "scripts" / file, RUNTIME / file, shallow=False), file)
        text = (root / "SKILL.md").read_text(encoding="utf-8")
        self.assertEqual(self.check_frontmatter(text, "my-ximalaya"), "my-ximalaya")
        for heading in ("## First run", "## Every run", "## Stages", "## Checks before delivery", "## Rules"):
            self.assertIn(heading, text)
        self.assertNotIn("TODO", text)

    def test_force_and_name(self):
        out = self.tmp / "skills"
        self.cli("scaffold", "ximalaya", "--out", out, "--name", "morning-station")
        self.assertTrue((out / "morning-station" / "SKILL.md").is_file())
        self.cli("scaffold", "ximalaya", "--out", out, "--name", "morning-station", code=2)
        (out / "morning-station" / "stale.txt").write_text("old", encoding="utf-8")
        self.cli("scaffold", "ximalaya", "--out", out, "--name", "morning-station", "--force")
        self.assertFalse((out / "morning-station" / "stale.txt").exists())
        self.cli("scaffold", "ximalaya", "--out", out, "--name", "Not A Slug", code=2)
        self.cli("scaffold", "ximalaya", "--out", out, "--name", "a" * 65, code=2)

    def test_invalid_blueprint_is_not_scaffolded(self):
        bp = self.example()
        bp["job"] = "TODO"
        path = self.write("draft.json", bp)
        self.cli("scaffold", path, "--out", self.tmp / "skills", code=2)
        self.assertFalse((self.tmp / "skills").exists())

    def test_one_skill_per_loop_runs(self):
        found = sound_by_loop()
        self.assertTrue(found, "no valid blueprint in the catalog")
        for loop, path in sorted(found.items()):
            with self.subTest(loop=loop, blueprint=path.name):
                bp = read(path)
                out = self.tmp / "skills" / loop
                made = self.out("scaffold", path, "--out", out, "--lang", "zh" if loop == "feed" else "en")
                root = Path(made["path"])
                self.check_frontmatter((root / "SKILL.md").read_text(encoding="utf-8"), path.name)
                app, home = root / "scripts" / "app.py", self.tmp / "home" / loop
                init = self.out("--home", home, "init", script=app)
                self.assertEqual((init["id"], init["loop"]), (bp["id"], loop))
                self.assertTrue(Path(init["home"]).is_dir())
                plan = self.out("--home", home, "plan", script=app)
                self.assertEqual((plan["id"], plan["loop"]), (bp["id"], loop))
                self.assertEqual([s["id"] for s in plan["stages"]], [s["id"] for s in bp["stages"]])
                self.assertIsInstance(plan["briefs"], list)

    def prose(self, text):
        """Lines of a generated SKILL.md with code, stage ids and the frontmatter taken out."""
        body = text.split("\n---\n", 1)[1]
        for line in body.split("\n"):
            bare = re.sub(r"`[^`]*`", "", line)
            bare = re.sub(r"\*\*[a-z0-9-]+\*\*", "", bare)
            if bare.strip():
                yield line, bare

    def test_a_chinese_skill_is_written_in_chinese(self):
        for path in catalog_files():
            bp = read(path)
            text = anyapp.skill_md(bp, "zh", f"my-{bp['id']}")
            self.assertRegex(frontmatter(text)["description"], r"[\u4e00-\u9fff]")
            for line, bare in self.prose(text):
                with self.subTest(blueprint=bp["id"], line=line[:60]):
                    if re.search(r"[A-Za-z]{2,}", bare):
                        self.assertRegex(bare, r"[\u4e00-\u9fff]", "an English-only line in a Chinese skill")
                    self.assertNotRegex(bare, r"[\u4e00-\u9fff]\.(\s|$)", "an English full stop after Chinese")
            for heading in ("## 第一次运行", "## 每次运行", "## 步骤", "## 交付前检查", "## 规则"):
                self.assertIn(heading, text, bp["id"])

    def test_an_english_skill_has_no_chinese_prose(self):
        for path in catalog_files():
            bp = read(path)
            local = bp["app"].get("name_local") or ""
            text = anyapp.skill_md(bp, "en", f"my-{bp['id']}")
            for line, bare in self.prose(text):
                rest = bare.replace(local, "") if local else bare
                if re.search(r"[\u4e00-\u9fff]", rest):
                    # Chinese inside quotes is an example of what the person might say or a name; a bare sentence is not.
                    self.assertRegex(rest, r"[A-Za-z]{3,}", f"{bp['id']}: {line[:60]}")

    def test_the_skill_names_what_its_loop_needs(self):
        feed = anyapp.skill_md(self.example("ximalaya"), "en", "x")
        for needle in ("`per_day`", "app.py keys", "WHAT_THIS_HOST_HAS", "recent_notes", "plan --show", "--sample",
                       "`backend`", "kit.py formats", "## Renderers", "plan --size"):
            self.assertIn(needle, feed)
        self.assertNotIn("--have web,schedule", feed)
        studio = anyapp.skill_md(self.example("camscanner"), "en", "x")
        for word in ("interest", "per_day", "topic", "plan --size"):
            self.assertNotIn(word, studio, f"a studio skill talks about {word}")
        self.assertIn("wins over", studio)
        ledger = anyapp.skill_md(self.example("keep"), "en", "x")
        self.assertIn("`review_period`", ledger)
        self.assertIn("simply asks for a review", ledger)
        self.assertNotIn("interest", ledger)
        self.assertIn("kit.py ics", ledger)

    def test_scaffold_language_reaches_the_engine(self):
        made = self.out("scaffold", "ximalaya", "--out", self.tmp / "skills", "--lang", "zh")
        root = Path(made["path"])
        self.assertEqual(read(root / "blueprint.json")["lang"], "zh")
        init = self.out("--home", self.tmp / "home", "init", script=root / "scripts" / "app.py")
        self.assertEqual(init["profile"]["language"], "zh")
        bad = {**self.example(), "lang": "fr"}
        self.assertTrue(any("lang" in e for e in anyapp.validate(bad)))

    def test_frontmatter_for_every_blueprint(self):
        for path in catalog_files():
            bp = read(path)
            for lang in ("en", "zh"):
                with self.subTest(blueprint=path.name, lang=lang):
                    text = anyapp.skill_md(bp, lang, f"my-{bp['id']}")
                    self.check_frontmatter(text, f"{path.name} ({lang})")


    def test_ledger_skill_says_how_a_review_is_made(self):
        self.out("scaffold", "goodreads", "--out", self.tmp / "skills", "--lang", "en")
        text = (self.tmp / "skills" / "my-goodreads" / "SKILL.md").read_text(encoding="utf-8")
        for needle in ("--at YYYY-MM-DD", "`unit_id`", "`list`", "--end", "STATE_FOLDER", "next_books",
                       "scripts/kit.py ics", "Hand it over in one message"):
            self.assertIn(needle, text)
        self.assertNotIn("--save HOME", text)


    def test_guide_skill_hands_the_question_to_the_engine(self):
        for app_id in ("zhihu", "netflix", "xiaohongshu"):
            self.out("scaffold", app_id, "--out", self.tmp / "skills", "--lang", "en")
            text = (self.tmp / "skills" / f"my-{app_id}" / "SKILL.md").read_text(encoding="utf-8")
            self.assertGreaterEqual(text.count("plan --ask"), 2, app_id)     # the recipe and the first stage
            self.assertNotIn("per_day", text, app_id)                        # on demand: nothing per day
            self.assertIn("how to ask for the next one", text, app_id)
        self.out("scaffold", "ximalaya", "--out", self.tmp / "skills", "--lang", "en")
        feed = (self.tmp / "skills" / "my-ximalaya" / "SKILL.md").read_text(encoding="utf-8")
        for needle in ("per_day=2", "when the next one comes", 'plan --ask "X"'):
            self.assertIn(needle, feed)


class Build(Base):
    def test_build_writes_index_and_pages(self):
        copy_root = self.tmp / "anyapp-to-personalagents"
        shutil.copytree(SKILL, copy_root, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        for stale in ("catalog/_index.json", "references/catalog.md", "references/catalog.zh.md"):
            if (copy_root / stale).exists():
                (copy_root / stale).unlink()
        ids = sorted(read(p)["id"] for p in (copy_root / "catalog").glob("*.json")
                     if not p.name.startswith("_"))
        made = self.out("build", script=copy_root / "scripts" / "anyapp.py")
        self.assertTrue(made["ok"])
        self.assertEqual(made["apps"], len(ids))

        index = read(copy_root / "catalog" / "_index.json")
        self.assertEqual((index["schema"], index["count"]), (2, len(ids)))
        self.assertEqual(sorted(app["id"] for app in index["apps"]), ids)
        for app in index["apps"]:
            for key in ("app", "region", "loop", "verdict", "behavior", "behavior_zh", "format", "category"):
                self.assertTrue(app.get(key), f"{app['id']}: {key}")

        for file, marker in (("catalog.md", "| App | Loop |"), ("catalog.zh.md", "| App | 循环 |")):
            page = (copy_root / "references" / file).read_text(encoding="utf-8")
            self.assertIn(marker, page, file)
            rows = [line for line in page.splitlines() if line.startswith("| ") and "`" in line]
            self.assertEqual(len(rows), len(ids), file)
            for app_id in ids:
                self.assertIn(f"`{app_id}`", page, file)
            for row in rows:
                self.assertEqual(row.count("|"), 6, f"{file}: a cell breaks the table: {row}")

    def test_build_refuses_a_broken_catalog(self):
        copy_root = self.tmp / "anyapp-to-personalagents"
        shutil.copytree(SKILL, copy_root, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        bp = copy.deepcopy(self.example())
        bp["id"], bp["job"] = "zz-broken", "TODO"
        (copy_root / "catalog" / "zz-broken.json").write_text(json.dumps(bp, ensure_ascii=False), encoding="utf-8")
        done = self.cli("build", script=copy_root / "scripts" / "anyapp.py", code=2)
        self.assertIn("zz-broken", json.loads(done.stderr)["error"])


class Catalog(Base):
    def test_every_blueprint_validates_and_is_named_after_its_id(self):
        files = catalog_files()
        self.assertTrue(files, "the catalog is empty")
        failed = {}
        for path in files:
            try:
                bp = read(path)
            except ValueError as exc:
                failed[path.name] = [f"not valid JSON: {exc}"]
                continue
            try:
                errs = list(anyapp.validate(bp))
            except Exception as exc:  # validate() should report, not raise
                errs = [f"validate() raised {type(exc).__name__}: {exc}"]
            if isinstance(bp, dict) and path.stem != bp.get("id"):
                errs.append(f"file name {path.name} does not match id {bp.get('id')!r}")
            if errs:
                failed[path.name] = errs
        self.assertEqual(failed, {}, "catalog files that failed:\n" + json.dumps(failed, ensure_ascii=False, indent=2))

    def test_cli_validates_the_whole_catalog(self):
        report = self.out("validate")
        self.assertTrue(report["ok"], report["problems"])
        self.assertGreaterEqual(report["checked"], 3)


if __name__ == "__main__":
    unittest.main()
