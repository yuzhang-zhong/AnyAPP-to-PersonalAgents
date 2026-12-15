"""Tests for the runtime engine (app.py) and the kit (kit.py).

Run from the repository root:  python3 -m unittest discover -s tests -v
Standard library only. Each test gets its own temporary ANYAPP_HOME.
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNTIME = ROOT / "skills" / "anyapp-to-personalagents" / "scripts" / "runtime"
APP, KIT = RUNTIME / "app.py", RUNTIME / "kit.py"

FEED = {
    "id": "demo-feed", "app": {"name": "Demo"}, "verdict": "rebuild", "loop": "feed",
    "job": {"en": "A daily audio brief", "zh": "每日音频简报"},
    "unit": {"name": "episode", "format": "audio",
             "size": {"default": 10, "min": 5, "max": 20, "unit": "minutes"}},
    "stages": [
        {"id": "research", "do": {"en": "Find sources", "zh": "找资料"}, "needs": ["web"],
         "fallback": {"web": {"en": "Use what the person pasted", "zh": "用对方贴的材料"}}},
        {"id": "script", "do": "Write the script", "needs": ["write"]},
        {"id": "voice", "do": "Voice it", "needs": ["tts"],
         "fallback": {"tts": "Deliver the script as a read-aloud page"}},
        {"id": "cover", "do": "Draw a cover", "needs": ["image"]},
    ],
    "caps": {"required": ["write"], "preferred": ["tts", "web"]},
    "state": {"profile": {"per_day": 2}, "arms": ["format"]},
    "rhythm": {"trigger": "schedule", "default": "daily 07:30"},
    "checks": ["Every claim has a source"],
}


def variant(loop, **extra):
    return dict(FEED, id="demo-" + loop, loop=loop, **extra)


def has_pillow():
    return importlib.util.find_spec("PIL") is not None


def load_kit():
    spec = importlib.util.spec_from_file_location("anyapp_kit", KIT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Tags(HTMLParser):
    """Collect start tags and text so tests can check structure and escaping."""

    def __init__(self):
        super().__init__()
        self.tags, self.text = [], []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def handle_data(self, data):
        self.text.append(data)

    def count(self, tag):
        return sum(1 for name, _ in self.tags if name == tag)


def parse_html(path):
    parser = Tags()
    parser.feed(Path(path).read_text(encoding="utf-8"))
    parser.close()
    return parser


class Base(unittest.TestCase):
    blueprint = FEED

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="anyapp-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.home = self.tmp / "home"
        self.bp = self.tmp / "blueprint.json"
        self.bp.write_text(json.dumps(self.blueprint, ensure_ascii=False), encoding="utf-8")
        self.state = self.home / self.blueprint["id"]

    def raw(self, script, *args, env=None):
        full = dict(os.environ, ANYAPP_HOME=str(self.home), ANYAPP_BLUEPRINT=str(self.bp))
        full.update(env or {})
        return subprocess.run([sys.executable, str(script)] + [str(a) for a in args],
                              capture_output=True, text=True, env=full, cwd=str(self.tmp))

    def app(self, *args, date="2026-03-02", seed=7, env=None):
        done = self.raw(APP, "--date", date, "--seed", seed, *args, env=env)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def kit(self, *args, env=None):
        done = self.raw(KIT, *args, env=env)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def fails(self, script, *args):
        done = self.raw(script, *args)
        self.assertEqual(done.returncode, 2)
        self.assertEqual(done.stdout, "")
        return json.loads(done.stderr.strip().splitlines()[-1])


class FeedLoop(Base):
    def test_init_and_profile(self):
        first = self.app("init", "--interest", "history=0.8", "--set", "language=zh")
        self.assertTrue(first["created"])
        self.assertEqual(first["profile"]["per_day"], 2)            # blueprint default
        self.assertEqual(first["profile"]["size"], 10)              # unit.size.default
        self.assertEqual(first["profile"]["interests"], {"history": 0.8})
        self.assertFalse(self.app("init")["created"])               # safe to repeat
        changed = self.app("profile", "--set", "per_day=3", "--set", "goals.read=20")
        self.assertEqual(changed["profile"]["per_day"], 3)
        self.assertEqual(changed["profile"]["goals"], {"read": 20})
        self.assertEqual(self.app("profile")["profile"]["language"], "zh")
        self.assertTrue((self.state / "profile.json").is_file())
        self.assertEqual(self.app("interest", "physics", "0.4")["interests"]["physics"], 0.4)

    def test_language_resolution(self):
        self.app("init")
        self.assertEqual(self.app("plan")["stages"][0]["do"], "Find sources")
        self.assertEqual(self.app("--lang", "zh", "plan")["stages"][0]["do"], "找资料")
        self.app("profile", "--set", "language=zh")
        self.assertEqual(self.app("plan")["stages"][0]["do"], "找资料")

    def test_queue_is_served_first(self):
        self.app("init", "--interest", "history=1", "--interest", "physics=1")
        self.app("queue", "add", "Why the Song dynasty used paper money")
        self.app("queue", "add", "How tides work", "--tag", "science")
        briefs = self.app("plan", "--n", "3")["briefs"]
        self.assertEqual([b["source"] for b in briefs], ["queue", "queue", "interest"])
        self.assertEqual(briefs[0]["topic"], "Why the Song dynasty used paper money")
        self.assertEqual(briefs[0]["unit_id"], "20260302-01")
        items = self.app("queue", "list")["items"]
        self.assertEqual([i["status"] for i in items], ["planned", "planned"])
        self.app("log", briefs[0]["unit_id"], "--title", "Paper money")
        self.assertEqual([i["id"] for i in self.app("queue", "list")["items"]], ["q002"])
        self.app("queue", "drop", "q002")
        self.assertEqual(self.app("queue", "list")["items"], [])

    def test_plan_is_deterministic_under_seed(self):
        picks = []
        for name in ("one", "two"):
            env = {"ANYAPP_HOME": str(self.tmp / name)}
            self.app("init", "--interest", "a=0.5", "--interest", "b=0.5", "--interest", "c=0.5",
                     "--interest", "d=0.5", env=env)
            picks.append([b["topic"] for b in self.app("plan", "--n", "4", seed=42, env=env)["briefs"]])
        self.assertEqual(picks[0], picks[1])
        self.assertEqual(len(picks[0]), 4)
        self.assertTrue(all(b for b in picks[0]))

    def test_never_list_is_never_picked(self):
        self.app("init", "--interest", "history=0.6", "--interest", "physics=0.2",
                 "--interest", "gossip=-1")
        for seed in range(25):
            topics = [b["topic"] for b in self.app("plan", "--n", "4", seed=seed)["briefs"]]
            self.assertNotIn("gossip", topics)
        self.assertIn("why", self.app("plan")["briefs"][0])

    def test_plan_without_interests_asks(self):
        brief = self.app("plan")["briefs"][0]
        self.assertIsNone(brief["topic"])
        self.assertTrue(brief["why"])

    def test_rating_updates_posterior_and_tunes_size(self):
        self.app("init", "--interest", "history=0.8", "--interest", "physics=0.5")
        self.app("log", "20260302-01", "--title", "Paper money", "--topic", "history")
        rated = self.app("rate", "last", "5", "--note", "too long, 再深一点")
        self.assertEqual(rated["arm"]["alpha"], 4.4)        # 1 + 3*0.8 prior, +1 for five stars
        self.assertEqual(rated["arm"]["beta"], 1)
        self.assertEqual((rated["size"], rated["depth"]), (9, 1))
        self.app("log", "20260302-02", "--title", "Quarks", "--topic", "physics", "--tag", "format=solo")
        low = self.app("rate", "20260302-02", "1", "--note", "太短 太难")
        self.assertEqual(low["arm"]["beta"], 2)
        self.assertEqual((low["size"], low["depth"]), (10, 0))
        again = self.app("rate", "20260302-02", "4")         # latest rating per unit wins
        self.assertEqual((again["arm"]["alpha"], again["arm"]["beta"]), (3.5, 1))
        stats = self.app("stats")
        self.assertEqual((stats["delivered"], stats["ratings"]), (2, 2))
        self.assertIn("format", stats["tags"])

    def test_size_stays_inside_blueprint_limits(self):
        self.app("init", "--interest", "history=0.8")
        for index in range(1, 9):
            unit = f"20260302-{index:02d}"
            self.app("log", unit, "--title", f"Unit {index}", "--topic", "history")
            size = self.app("rate", unit, "3", "--note", "too long")["size"]
        self.assertEqual(size, 5)
        for index in range(9, 25):
            unit = f"20260302-{index:02d}"
            self.app("log", unit, "--title", f"Unit {index}", "--topic", "history")
            size = self.app("rate", unit, "3", "--note", "too short")["size"]
        self.assertEqual(size, 20)

    def test_today_counts_what_is_still_needed(self):
        self.app("init", "--interest", "history=0.8")
        start = self.app("today")
        self.assertEqual(start["briefs_needed"], 2)
        self.assertEqual(start["rhythm"]["at"], "07:30")
        self.assertTrue(start["rhythm"]["due_today"])
        self.assertFalse(start["nothing_due"])
        unit = self.app("plan", "--n", "2")["briefs"][0]["unit_id"]
        planned = self.app("today")
        self.assertEqual(planned["briefs_needed"], 0)
        self.assertEqual(len(planned["pending_units"]), 2)
        self.app("log", unit, "--title", "Done")
        after = self.app("today")
        self.assertEqual(after["unrated"], [unit])
        self.assertTrue(after["streak"]["active_today"])
        self.assertEqual(self.app("streak")["current"], 1)
        self.assertEqual(self.app("today", date="2026-03-03")["briefs_needed"], 2)

    def test_missing_capability_uses_fallback(self):
        self.app("init")
        fresh = self.app("plan")
        self.assertFalse(fresh["caps_known"])
        self.assertFalse(fresh["degraded"])
        caps = self.tmp / "caps.json"
        caps.write_text(json.dumps({"caps": {"write": True, "web": True, "tts": False, "image": False}}))
        self.assertTrue(self.app("profile", "--caps", caps)["caps"])
        plan = self.app("plan")
        stages = {s["id"]: s for s in plan["stages"]}
        self.assertTrue(plan["caps_known"] and plan["degraded"])
        self.assertFalse(stages["research"]["degraded"])
        self.assertEqual(stages["voice"]["missing"], ["tts"])
        self.assertEqual(stages["voice"]["fallback"], {"tts": "Deliver the script as a read-aloud page"})
        self.assertEqual(stages["cover"]["blocked"], ["image"])     # missing with no fallback written

    def test_kit_caps_file_feeds_the_engine(self):
        self.app("init")
        saved = self.kit("caps", "--have", "web", "--save", self.state,
                         env={"ANYAPP_TTS_BACKENDS": "none"})
        self.assertTrue(Path(saved["saved"]).is_file())
        stages = {s["id"]: s for s in self.app("plan")["stages"]}
        self.assertFalse(stages["research"]["degraded"])
        self.assertTrue(stages["voice"]["degraded"])

    def test_export_reset_and_errors(self):
        self.app("init", "--interest", "history=0.8")
        self.app("log", "20260302-01", "--title", "One")
        exported = self.app("export")
        self.assertEqual(len(exported["history"]), 1)
        self.assertIn("error", self.fails(APP, "reset"))
        self.assertTrue(self.state.is_dir())
        self.app("reset", "--yes")
        self.assertFalse((self.state / "profile.json").exists())
        self.assertIn("error", self.fails(APP, "nonsense"))
        self.assertIn("error", self.fails(APP, "rate", "20260302-01", "9"))
        self.assertIn("error", self.fails(APP, "--blueprint", self.tmp / "missing.json", "init"))


class CoachLoop(Base):
    blueprint = variant("coach")

    def test_leitner_schedule_across_dates(self):
        self.app("card", "add", "--front", "bonjour", "--back", "hello")
        deck = self.tmp / "deck.tsv"
        deck.write_text("chat\tcat\tanimals\nchien\tdog\nbonjour\thello\n", encoding="utf-8")
        imported = self.app("card", "import", deck)
        self.assertEqual((imported["added"], imported["skipped"], imported["total"]), (2, 1, 3))
        plan = self.app("plan")["briefs"][0]
        self.assertEqual(plan["counts"], {"due": 0, "new": 3})
        first = self.app("grade", "c0001", "good")
        self.assertEqual((first["card"]["box"], first["card"]["due"]), (0, "2026-03-03"))
        self.assertEqual(self.app("due")["counts"], {"due": 0, "new": 2})
        day2 = self.app("due", date="2026-03-03")
        self.assertEqual([c["id"] for c in day2["due"]], ["c0001"])
        second = self.app("grade", "c0001", "good", date="2026-03-03")
        self.assertEqual((second["card"]["box"], second["card"]["due"]), (1, "2026-03-05"))
        self.assertEqual(self.app("due", date="2026-03-04")["counts"]["due"], 0)
        third = self.app("grade", "c0001", "easy", date="2026-03-05")
        self.assertEqual((third["card"]["box"], third["card"]["due"]), (3, "2026-03-12"))
        lapse = self.app("grade", "c0001", "again", date="2026-03-12")
        self.assertEqual((lapse["card"]["box"], lapse["card"]["lapses"]), (0, 1))
        self.assertEqual(lapse["card"]["due"], "2026-03-13")
        today = self.app("today", date="2026-03-13")
        self.assertEqual((today["cards_due"], today["new_available"]), (1, 2))
        self.assertTrue((self.state / "reviews.jsonl").is_file())

    def test_new_cards_respect_profile_limit(self):
        self.app("init", "--set", "new_per_day=1")
        for word in ("un", "deux", "trois"):
            self.app("card", "add", "--front", word, "--back", word.upper())
        self.assertEqual(self.app("plan")["briefs"][0]["counts"]["new"], 1)
        self.assertIn("error", self.fails(APP, "grade", "c0099", "good"))


class LedgerLoop(Base):
    blueprint = variant("ledger", rhythm={"trigger": "schedule", "default": "weekly Sunday 20:00"})

    def test_review_compares_with_previous_period(self):
        self.app("profile", "--set", 'goals.run={"target": 20, "per": "week"}', date="2026-03-01")
        for day in ("01", "03", "05"):
            self.app("add", "--kind", "run", "--value", "5", "--unit", "km", date=f"2026-03-{day}")
        for day in ("08", "10", "12", "14"):
            self.app("add", "--kind", "run", "--value", "6", "--unit", "km", date=f"2026-03-{day}")
        self.assertTrue(self.app("today", date="2026-03-14")["review"]["due"])
        self.assertTrue(self.app("plan", date="2026-03-14")["review"]["due"])
        peek = self.app("review", "--no-mark", date="2026-03-14")
        self.assertTrue(self.app("today", date="2026-03-14")["review"]["due"])
        run = peek["kinds"]["run"]
        self.assertEqual(peek["window"], {"start": "2026-03-08", "end": "2026-03-14"})
        self.assertEqual((run["count"], run["sum"]), (4, 24.0))
        self.assertEqual((run["previous"]["count"], run["previous"]["sum"]), (3, 15.0))
        self.assertEqual(run["change"], {"sum": 9.0, "pct": 60.0})
        self.assertTrue(run["goal"]["met"])
        self.assertTrue(self.app("review", date="2026-03-14")["marked"])
        after = self.app("today", date="2026-03-14")["review"]
        self.assertEqual((after["due"], after["next_due"]), (False, "2026-03-21"))
        self.assertTrue(self.app("today", date="2026-03-21")["review"]["due"])
        self.assertFalse(self.app("today", date="2026-03-14")["rhythm"]["due_today"])  # a Saturday
        self.assertTrue(self.app("today", date="2026-03-15")["rhythm"]["due_today"])


class StudioLoop(Base):
    blueprint = variant("studio", rhythm={"trigger": "on-file", "default": "when a file arrives"})

    def test_job_checksums_protect_originals(self):
        source = self.tmp / "in.txt"
        source.write_text("original\n")
        job = self.app("job", "new", "--input", source, "--preset", "clean")["job"]
        self.assertEqual(len(job["inputs"][0]["sha256"]), 64)
        self.assertTrue(Path(self.tmp, job["workdir"]).is_dir() or Path(job["workdir"]).is_dir())
        plan = self.app("plan")
        self.assertEqual(plan["briefs"], [])
        self.assertEqual([j["job_id"] for j in plan["open_jobs"]], [job["id"]])
        self.assertIn("error", self.fails(APP, "job", "done", job["id"], "--output", source))
        result = self.tmp / "out.txt"
        result.write_text("cleaned\n")
        done = self.app("job", "done", job["id"], "--output", result)
        self.assertTrue(done["originals_intact"])
        self.assertEqual(done["job"]["status"], "done")
        self.assertEqual(self.app("job", "list", "--open")["jobs"], [])

    def test_changed_original_is_reported(self):
        source = self.tmp / "photo.raw"
        source.write_text("pixels")
        job = self.app("job", "new", "--input", source)["job"]
        source.write_text("overwritten")
        result = self.tmp / "photo.out"
        result.write_text("result")
        done = self.app("job", "done", job["id"], "--output", result)
        self.assertFalse(done["originals_intact"])
        self.assertEqual(len(done["job"]["originals_changed"]), 1)


class Kit(Base):
    def test_caps_shape(self):
        caps = self.kit("caps", "--have", "web,message", env={"ANYAPP_TTS_BACKENDS": "none"})
        for name in ("write", "files", "tts", "ffmpeg", "image", "ocr", "schedule", "web",
                     "browser", "vision", "message"):
            self.assertIsInstance(caps["caps"][name], bool, name)
        self.assertTrue(caps["caps"]["web"] and caps["caps"]["message"])
        self.assertFalse(caps["caps"]["tts"])
        self.assertEqual(caps["detail"]["tts_backends"], [])
        self.assertIn("python", caps["detail"])
        self.assertIn("error", self.fails(KIT, "caps", "--have", "teleport"))

    def test_tts_falls_back_to_text(self):
        script = self.tmp / "script.md"
        script.write_text("# Episode\n\nA: 你好，欢迎收听。\nB: Thanks for having me.\n\nA: **开始**吧。\n",
                          encoding="utf-8")
        out = self.tmp / "audio" / "episode.mp3"
        result = self.kit("tts", "--in", script, "--out", out, env={"ANYAPP_TTS_BACKENDS": "none"})
        self.assertIsNone(result["backend"])
        self.assertEqual(result["fallback"], "text")
        self.assertEqual((result["segments"], result["speakers"], result["lang"]), (3, ["A", "B"], "zh"))
        text = Path(result["out"]).read_text(encoding="utf-8")
        self.assertTrue(result["out"].endswith("episode.mp3.read-aloud.txt"))
        self.assertIn("A: 开始吧。", text)
        self.assertFalse(out.exists())

    def test_wav_segments_join_without_ffmpeg(self):
        kit = load_kit()
        parts = []
        for index in range(2):
            part = self.tmp / f"part{index}.wav"
            with wave.open(str(part), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(8000)
                wav.writeframes(b"\x00\x00" * 4000)
            parts.append(part)
        os.environ["ANYAPP_NO_FFMPEG"] = "1"
        self.addCleanup(os.environ.pop, "ANYAPP_NO_FFMPEG", None)
        joined = kit.join_audio(parts, self.tmp / "joined.mp3")
        self.assertEqual(joined.suffix, ".wav")
        self.assertEqual(kit.media_seconds(joined), 1.0)

    def test_page_is_self_contained_and_escaped(self):
        doc = {"title": "Tides <script>alert(1)</script>", "subtitle": "10 minutes",
               "sections": [{"heading": "Why & how", "body": "Line one\n\nLine <b>two</b>", "items": ["a", "b"]}],
               "cards": [{"front": "Spring tide?", "back": "Sun and moon aligned"}],
               "checklist": ["Listen", "Rate it"], "footer": "Made for one person"}
        source = self.tmp / "page.json"
        source.write_text(json.dumps(doc))
        out = self.tmp / "site" / "index.html"
        result = self.kit("page", "--in", source, "--out", out, "--audio", "episode.mp3")
        self.assertEqual((result["sections"], result["cards"], result["checklist"]), (1, 1, 2))
        raw = out.read_text(encoding="utf-8")
        page = parse_html(out)
        self.assertEqual(page.count("script"), 1)                 # only the page's own script
        self.assertEqual(page.count("b"), 0)
        self.assertIn("Tides <script>alert(1)</script>", "".join(page.text))
        self.assertEqual(dict(page.tags)["audio"]["src"], "episode.mp3")
        self.assertEqual(sum(1 for t, a in page.tags if t == "button" and a.get("class") == "flip"), 1)
        self.assertEqual(sum(1 for t, a in page.tags if t == "input" and a.get("type") == "checkbox"), 2)
        self.assertIn("prefers-color-scheme:dark", raw)
        self.assertIn("localStorage", raw)
        self.assertNotIn("http://", raw)
        self.assertNotIn("https://", raw)

    def test_page_from_markdown(self):
        source = self.tmp / "note.md"
        source.write_text("# 潮汐\n\n开场白。\n\n## 要点\n- 月球引力\n- 太阳引力\n\n"
                          "Q: 大潮何时出现？\nA: 朔望时。\n\n- [ ] 听完\n", encoding="utf-8")
        result = self.kit("page", "--in", source, "--out", self.tmp / "note.html")
        self.assertEqual((result["cards"], result["checklist"]), (1, 1))
        page = parse_html(result["out"])
        self.assertEqual(dict(page.tags)["html"]["lang"], "zh")
        self.assertEqual(page.count("li"), 3)

    def test_deck_outputs(self):
        source = self.tmp / "cards.json"
        source.write_text(json.dumps([{"front": "chat", "back": "cat\tfeline", "tag": "animals basics"},
                                      {"front": "<i>chien</i>", "back": "dog"}, {"front": "", "back": "x"}]))
        result = self.kit("deck", "--in", source, "--out", self.tmp / "deck" / "french")
        self.assertEqual(result["cards"], 2)
        lines = Path(result["tsv"]).read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines[:3], ["#separator:tab", "#html:false", "#tags column:3"])
        self.assertEqual(lines[3].split("\t"), ["chat", "cat feline", "animals_basics"])
        sheet = parse_html(result["sheet"])
        self.assertEqual((sheet.count("tr"), sheet.count("td"), sheet.count("i")), (2, 4, 0))

    def test_ics_is_valid(self):
        events = [{"title": "复习：法语卡片, 第一组; 重点", "start": "2026-03-03T07:30", "minutes": 20,
                   "description": "Line one\nLine two " + "long " * 30, "rrule": "FREQ=DAILY;COUNT=5"},
                  {"title": "Weekly review", "start": "2026-03-08"},
                  {"title": "Call", "start": "2026-03-09T09:00:00+08:00", "end": "2026-03-09T09:30:00+08:00"}]
        source = self.tmp / "events.json"
        source.write_text(json.dumps(events, ensure_ascii=False), encoding="utf-8")
        out = self.tmp / "plan.ics"
        self.assertEqual(self.kit("ics", "--in", source, "--out", out, "--stamp", "20260302T000000Z")["events"], 3)
        raw = out.read_bytes()
        self.assertNotIn(b"\n", raw.replace(b"\r\n", b""))           # CRLF only
        physical = raw.decode("utf-8").split("\r\n")
        self.assertTrue(all(len(line.encode("utf-8")) <= 75 for line in physical))
        lines = raw.decode("utf-8").replace("\r\n ", "").split("\r\n")
        self.assertEqual((lines[0], lines[-2], lines[-1]), ("BEGIN:VCALENDAR", "END:VCALENDAR", ""))
        self.assertIn("VERSION:2.0", lines)
        self.assertTrue(any(line.startswith("PRODID:") for line in lines))
        self.assertEqual(lines.count("BEGIN:VEVENT"), 3)
        self.assertEqual(lines.count("END:VEVENT"), 3)
        self.assertEqual(len({line for line in lines if line.startswith("UID:")}), 3)
        self.assertEqual(lines.count("DTSTAMP:20260302T000000Z"), 3)
        self.assertIn("SUMMARY:复习：法语卡片\\, 第一组\\; 重点", lines)
        self.assertIn("DTSTART:20260303T073000", lines)
        self.assertIn("DTEND:20260303T075000", lines)
        self.assertIn("DTSTART;VALUE=DATE:20260308", lines)
        self.assertIn("DTEND;VALUE=DATE:20260309", lines)
        self.assertIn("DTSTART:20260309T010000Z", lines)
        self.assertIn("RRULE:FREQ=DAILY;COUNT=5", lines)
        self.assertIn("error", self.fails(KIT, "ics", "--in", self.bp, "--out", self.tmp / "bad.ics"))

    def test_feed_is_valid_rss(self):
        site = self.tmp / "site"
        site.mkdir()
        (site / "ep1.mp3").write_bytes(b"x" * 321)
        source = self.tmp / "feed.json"
        source.write_text(json.dumps({"title": "Tides & Co", "description": "One listener", "language": "zh",
                                      "items": [{"title": "潮汐 <1>", "file": "ep1.mp3", "date": "2026-03-02"},
                                                {"title": "Two", "file": "ep2.mp3"}]}, ensure_ascii=False),
                          encoding="utf-8")
        result = self.kit("feed", "--in", source, "--out", site / "feed.xml", "--base-url", "https://example.org/pod/")
        root = ET.parse(result["out"]).getroot()
        self.assertEqual((root.tag, root.get("version")), ("rss", "2.0"))
        self.assertEqual(root.findtext("channel/title"), "Tides & Co")
        items = root.findall("channel/item")
        self.assertEqual([i.findtext("title") for i in items], ["潮汐 <1>", "Two"])
        enclosure = items[0].find("enclosure")
        self.assertEqual(enclosure.get("url"), "https://example.org/pod/ep1.mp3")
        self.assertEqual((enclosure.get("length"), enclosure.get("type")), ("321", "audio/mpeg"))
        self.assertTrue(items[0].findtext("pubDate").startswith("Mon, 02 Mar 2026"))

    def test_cards_and_video_degrade_cleanly(self):
        source = self.tmp / "cards.json"
        source.write_text(json.dumps([{"title": "One", "body": "Body"}]))
        cards = self.kit("cards", "--in", source, "--out", self.tmp / "png", env={"ANYAPP_NO_PILLOW": "1"})
        self.assertTrue(cards["degraded"])
        self.assertEqual(cards["files"], [])
        image = self.tmp / "frame.png"
        image.write_bytes(b"not really a png")
        video = self.kit("video", "--images", image, "--out", self.tmp / "v.mp4", env={"ANYAPP_NO_FFMPEG": "1"})
        self.assertTrue(video["degraded"])
        self.assertIsNone(video["out"])
        self.assertFalse((self.tmp / "v.mp4").exists())
        self.assertIn("error", self.fails(KIT, "video", "--images", self.tmp / "none.png", "--out", self.tmp / "v.mp4"))

    @unittest.skipUnless(has_pillow(), "Pillow is not installed")
    def test_cards_render_png(self):
        source = self.tmp / "cards.md"
        source.write_text("# Tides\nThe moon pulls the sea twice a day, and the sun helps.\n---\n"
                          "# Spring tide\nSun and moon in line.\n", encoding="utf-8")
        result = self.kit("cards", "--in", source, "--out", self.tmp / "png", "--width", "540", "--height", "675")
        if result.get("degraded"):
            self.skipTest(result["reason"])
        self.assertEqual(len(result["files"]), 2)
        for path in result["files"]:
            self.assertEqual(Path(path).read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

    @unittest.skipUnless(has_pillow() and shutil.which("ffmpeg"), "needs Pillow and ffmpeg")
    def test_video_from_cards(self):
        source = self.tmp / "cards.json"
        source.write_text(json.dumps([{"title": "One", "body": "First"}, {"title": "Two", "body": "Second"}]))
        cards = self.kit("cards", "--in", source, "--out", self.tmp / "png", "--width", "320", "--height", "400")
        if cards.get("degraded"):
            self.skipTest(cards["reason"])
        result = self.kit("video", "--images", *cards["files"], "--out", self.tmp / "out" / "clip.mp4",
                          "--seconds", "0.5", "--width", "320")
        self.assertTrue(result["ok"], result)
        self.assertGreater(Path(result["out"]).stat().st_size, 500)


if __name__ == "__main__":
    unittest.main()
