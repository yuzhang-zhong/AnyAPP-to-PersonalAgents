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
                    "a TODO is still in the blueprint")

    def test_enums_and_counts(self):
        self.broken(lambda bp: bp.update(schema=1), "schema: must be 2")
        self.broken(lambda bp: bp.update(loop="social"), "loop: one of")
        self.broken(lambda bp: bp.update(verdict="network-bound"), "verdict: one of")
        self.broken(lambda bp: bp["unit"].update(format="hologram"), "unit.format: one of")
        self.broken(lambda bp: bp["caps"].update(required=[]), "caps.required: must include write")
        self.broken(lambda bp: bp.update(stages=bp["stages"][:2]), "stages: 3 to 8")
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

    def test_unknown_connector_asks_to_check_first(self):
        got = self.out("fit", "--value", "content")
        self.assertEqual(got["verdict"], "rebuild")
        self.assertIn("connector", got["note"])
        self.assertNotIn("note", self.out("fit", "--value", "people"))

    def test_bad_value_is_refused(self):
        self.cli("fit", "--value", "magic", code=2)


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
                self.assertIn("a TODO is still in the blueprint", report["problems"][path.name])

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
        self.assertIn("a TODO is still in the blueprint", anyapp.validate(skeleton))

    def test_bad_id_is_refused(self):
        done = self.cli("new", "Bad Id", "--name", "Demo", "--loop", "feed", code=2)
        self.assertIn("error", json.loads(done.stderr))


class Find(Base):
    def test_by_chinese_name(self):
        got = self.out("find", "喜马拉雅")
        self.assertEqual(got["matches"][0]["id"], "ximalaya")
        self.assertEqual(got["next"], "anyapp.py show ximalaya")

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
        self.assertEqual((got["matches"], got["excluded"]), ([], []))
        self.assertIn("fit", got["next"])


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

    def test_writes_a_standalone_skill(self):
        made = self.out("scaffold", "ximalaya", "--out", self.tmp / "skills")
        root = self.tmp / "skills" / "my-ximalaya"
        self.assertEqual((made["skill"], Path(made["path"])), ("my-ximalaya", root))
        for rel in ("SKILL.md", "blueprint.json", "scripts/app.py", "scripts/kit.py"):
            self.assertTrue((root / rel).is_file(), rel)
            self.assertIn(rel, made["files"])
        self.assertEqual(read(root / "blueprint.json"), self.example())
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

    def test_frontmatter_for_every_blueprint(self):
        for path in catalog_files():
            bp = read(path)
            for lang in ("en", "zh"):
                with self.subTest(blueprint=path.name, lang=lang):
                    text = anyapp.skill_md(bp, lang, f"my-{bp['id']}")
                    self.check_frontmatter(text, f"{path.name} ({lang})")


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
