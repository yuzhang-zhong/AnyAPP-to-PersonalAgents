"""Tests for the runtime engine (app.py) and the kit (kit.py).

Run from the repository root:  python3 -m unittest discover -s tests -v
Standard library only. Each test gets its own temporary ANYAPP_HOME.
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
from datetime import date, timedelta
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


PNG_1X1 = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010802000000907753de"
                        "0000000c49444154789c63f8ffff3f0005fe02fe0def46b80000000049454e44ae426082")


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

    def test_a_series_outline_gives_each_brief_its_place(self):
        self.app("init", "--interest", "history=1", "--set", "per_day=1")
        first = self.app("plan")["briefs"][0]
        self.assertNotIn("series", first)                      # no outline yet: the stage text says to write one
        self.assertIn("error", self.fails(APP, "series", "set", "history", "--episode", "only one"))
        stored = self.app("series", "set", "history", "--title", "Money in China", "--episode", "The map",
                          "--episode", "Paper money", "--episode", "Silver")
        self.assertEqual((stored["series"]["delivered"], stored["series"]["next"]), (0, "The map"))
        self.assertNotIn("note", stored)
        shown = self.app("plan", "--show")["briefs"][0]        # stored after planning: the same brief now has it
        self.assertEqual(shown["unit_id"], first["unit_id"])
        self.assertEqual(shown["series"], {"title": "Money in China", "episode": 1, "of": 3, "this": "The map",
                                           "next": "Paper money"})
        self.app("log", first["unit_id"], "--title", "The map", "--summary", "Coins, bolts of silk, then paper")
        second = self.app("plan", date="2026-03-03")["briefs"][0]
        self.assertEqual((second["series"]["episode"], second["series"]["this"]), (2, "Paper money"))
        self.assertEqual(second["so_far"], [{"title": "The map", "summary": "Coins, bolts of silk, then paper",
                                             "date": "2026-03-02"}])
        two = self.app("plan", "--n", "2", date="2026-03-03")["briefs"]
        self.assertEqual([b["series"].get("this") for b in two], ["Paper money", "Silver"])   # two the same day
        for brief, title in zip(two, ("Paper money", "Silver")):
            self.app("log", brief["unit_id"], "--title", title, date="2026-03-03")
        done = self.app("plan", date="2026-03-04")["briefs"][0]["series"]
        self.assertTrue(done["finished"])
        self.assertIn("series set", done["hint"])
        self.assertEqual(self.app("series", "list")["series"][0]["delivered"], 3)
        again = self.app("series", "set", "history", "--episode", "Banks", "--episode", "Credit", date="2026-03-04")
        self.assertEqual((again["series"]["title"], again["series"]["next"]), ("history", "Banks"))
        self.assertEqual(self.app("plan", date="2026-03-04")["briefs"][0]["series"]["episode"], 1)
        late = self.app("series", "set", "tea", "--episode", "Leaf", "--episode", "Trade", "--from", "2")
        self.assertEqual(late["series"]["next"], "Trade")
        self.assertIn("interest", late["note"])
        self.assertIn("tea", self.app("export")["series"])
        self.assertEqual([r["topic"] for r in self.app("series", "drop", "tea")["series"]], ["history"])
        self.assertIn("error", self.fails(APP, "series", "drop", "tea"))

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
        self.assertEqual((low["size"], low["depth"]), (10, -1))     # physics only: history stays deeper
        self.assertEqual(low["tuned"]["depth"], {"topic": "physics", "from": 0, "to": -1})
        again = self.app("rate", "20260302-02", "4")         # latest rating per unit wins
        self.assertEqual((again["arm"]["alpha"], again["arm"]["beta"]), (3.5, 1))
        stats = self.app("stats")
        self.assertEqual((stats["delivered"], stats["ratings"]), (2, 2))
        self.assertEqual((stats["depth"], stats["topic_depth"]), (0, {"history": 1, "physics": -1}))
        self.app("interest", "geology", "0.5")
        depths = {}
        for seed in range(30):
            for brief in self.app("plan", "--n", "3", "--dry-run", seed=seed)["briefs"]:
                depths[brief["topic"]] = brief["depth"]
        self.assertEqual(depths, {"history": 1, "physics": -1, "geology": 0})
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


    def test_plan_is_safe_to_repeat(self):
        self.app("init", "--interest", "history=0.8", "--interest", "physics=0.7")
        first = self.app("plan")
        ids = [b["unit_id"] for b in first["briefs"]]
        self.assertEqual((ids, first["added"], first["reused"]), (["20260302-01", "20260302-02"], 2, 0))
        again = self.app("plan")                               # nothing logged yet: same units back
        self.assertEqual([b["unit_id"] for b in again["briefs"]], ids)
        self.assertEqual((again["added"], again["reused"]), (0, 2))
        self.assertTrue(all(b["reused"] for b in again["briefs"]))
        self.assertEqual(len(self.app("today")["pending_units"]), 2)
        more = self.app("plan", "--more", "1")                 # one more, on purpose
        self.assertEqual([b["unit_id"] for b in more["briefs"]][-1], "20260302-03")
        shown = self.app("plan", "--show")
        self.assertEqual(([b["unit_id"] for b in shown["briefs"]], shown["shown"]), (ids + ["20260302-03"], True))
        dropped = self.app("drop", "20260302-02")
        self.assertEqual(dropped["still_planned"], ["20260302-01", "20260302-03"])
        self.app("log", "20260302-01", "--title", "One", "--file", "a.mp3", "--file", "a.html")
        self.assertIn("error", self.fails(APP, "--date", "2026-03-02", "drop", "20260302-01"))   # delivered
        self.assertIn("error", self.fails(APP, "--date", "2026-03-02", "drop", "20260302-09"))
        fresh = self.app("plan", "--more", "1")                # a dropped number is not handed out again
        self.assertEqual(fresh["briefs"][-1]["unit_id"], "20260302-04")
        self.assertEqual(self.app("export")["history"][0]["files"], ["a.mp3", "a.html"])

    def test_dry_run_looks_ahead_without_saving(self):
        self.app("init", "--interest", "history=0.8")
        self.app("queue", "add", "How tides work")
        peek = self.app("plan", "--dry-run", date="2026-03-09")
        self.assertEqual((peek["dry_run"], peek["briefs"][0]["unit_id"]), (True, "20260309-01"))
        self.assertFalse((self.state / "plans" / "2026-03-09.json").exists())
        self.assertEqual(self.app("queue", "list")["items"][0]["status"], "queued")
        self.assertEqual(self.app("today", date="2026-03-09")["pending_units"], [])

    def test_dropping_a_queued_request_puts_it_back(self):
        self.app("init")
        self.app("queue", "add", "How tides work")
        unit = self.app("plan", "--n", "1")["briefs"][0]["unit_id"]
        self.assertEqual(self.app("drop", unit)["requeued"], 1)
        self.assertEqual(self.app("queue", "list")["items"][0]["status"], "queued")
        self.assertEqual(self.app("plan", "--n", "1")["briefs"][0]["request"], "How tides work")

    def test_notes_reach_the_next_brief(self):
        self.app("init", "--interest", "history=0.8", "--set", "per_day=1", "--set", "hosts=2",
                 "--set", "style=two friends talking, no jargon")
        brief = self.app("plan")["briefs"][0]
        self.assertEqual((brief["series_episode"], brief["language"], brief["hosts"]), (1, "en", 2))
        self.assertEqual(brief["style"], "two friends talking, no jargon")
        self.assertEqual(brief["recent_notes"], [])
        self.app("log", brief["unit_id"], "--title", "Paper money")
        rated = self.app("rate", "last", "4", "--note", "more stories about real people, fewer dates")
        self.assertEqual((rated["tuned"], rated["not_tuned"], rated["carried_forward"]), ({}, True, True))
        self.assertIn("recent_notes", rated["hint"])
        tuned = self.app("rate", "last", "4", "--note", "too long")
        self.assertNotIn("not_tuned", tuned)
        self.app("rate", "last", "4", "--note", "more stories about real people, fewer dates")
        nxt = self.app("plan", date="2026-03-03")["briefs"][0]
        self.assertEqual(nxt["series_episode"], 2)
        self.assertEqual(nxt["avoid_repeating"], ["Paper money"])
        note = nxt["recent_notes"][0]
        self.assertEqual((note["note"], note["stars"], note["topic"]),
                         ("more stories about real people, fewer dates", 4, "history"))

    def test_side_interest_waits_for_main_ones(self):
        for seed in range(12):
            env = {"ANYAPP_HOME": str(self.tmp / f"h{seed}")}
            self.app("init", "--interest", "cognitive science=0.9", "--interest", "economics=0.8",
                     "--interest", "gardening=0.2", "--set", "per_day=1", env=env)
            first = self.app("plan", seed=seed, env=env)["briefs"][0]
            self.assertNotEqual(first["topic"], "gardening")
            self.app("log", first["unit_id"], "--title", "One", env=env)
            second = self.app("plan", "--more", "1", seed=seed, env=env)["briefs"][-1]
            self.assertEqual({first["topic"], second["topic"]}, {"cognitive science", "economics"})

    def test_settings_warn_instead_of_guessing(self):
        self.app("init")
        odd = self.app("profile", "--set", "lenght=12")
        self.assertIn("lenght", odd["warnings"][0])
        self.assertEqual(odd["profile"]["lenght"], 12)                    # saved, but the caller is told
        self.assertNotIn("warnings", self.app("profile", "--set", "size=12", "--set", "interests.history=0.8"))
        small = self.app("profile", "--set", "size=3")
        self.assertIn("minimum of 5", small["notes"][0])
        self.app("log", "20260302-01", "--title", "One")
        self.assertEqual(self.app("rate", "last", "3", "--note", "太长")["size"], 2)   # never pushed up to the minimum
        self.assertEqual(self.app("rate", "last", "3", "--note", "too short")["size"], 3)
        vague = self.app("profile", "--set", "rhythm=whenever I feel like it")
        self.assertIn("rhythm", vague["warnings"][0])
        self.assertIn("error", self.fails(APP, "profile", "--set", "caps.tts=true"))
        caps = self.tmp / "caps.json"
        caps.write_text(json.dumps({"caps": {"write": True, "schedule": False}, "detail": {}}))
        saved = self.app("profile", "--caps", caps)
        self.assertEqual(saved["caps"], {"write": True, "schedule": False})   # flat, not caps inside caps
        self.assertIn("no scheduler", self.app("plan")["rhythm_note"])
        self.assertIn("rhythm_note", self.app("today"))
        self.app("profile", "--set", "language=zh")
        self.assertIn("定时", self.app("today")["rhythm_note"])
        self.assertIn("星级", self.fails(APP, "rate", "last", "9")["error"])

    def test_keys_lists_what_can_be_set(self):
        listed = self.app("keys")
        keys = {row["key"]: row for row in listed["keys"]}
        for key in ("language", "rhythm", "size", "depth", "topic_depth", "style", "hosts", "per_day", "interests"):
            self.assertIn(key, keys)
        self.assertNotIn("new_per_day", keys)                              # a coach setting
        self.assertEqual(keys["per_day"]["now"], 2)
        self.assertEqual(listed["size"], {"default": 10, "min": 5, "max": 20, "unit": "minutes"})
        self.assertIn("weekly sun 20:00", listed["rhythm_examples"])

    def test_rhythm_wording(self):
        cases = {"every Sunday": ("weekly", "2026-03-08", "2026-03-09"),
                 "every sunday 20:00": ("weekly", "2026-03-08", "2026-03-07"),
                 "每周日 20:00": ("weekly", "2026-03-08", "2026-03-04"),
                 "weekdays 07:30": ("weekdays", "2026-03-06", "2026-03-07"),
                 "工作日 07:30": ("weekdays", "2026-03-02", "2026-03-08"),
                 "monthly, on the 1st": ("monthly", "2026-04-01", "2026-03-02"),
                 "每月15号 09:00": ("monthly", "2026-03-15", "2026-03-01"),
                 "monthly 09:00": ("monthly", "2026-03-01", "2026-03-09"),
                 "每天07:00": ("daily", "2026-03-02", None),
                 "21:30": ("daily", "2026-03-03", None)}
        for text, (kind, due_on, not_on) in cases.items():
            self.app("profile", "--set", "rhythm=" + text)
            beat = self.app("today", date=due_on)["rhythm"]
            self.assertEqual((beat["kind"], beat["due_today"]), (kind, True), text)
            if not_on:
                self.assertFalse(self.app("today", date=not_on)["rhythm"]["due_today"], text)
        self.assertEqual(self.app("today")["rhythm"]["at"], "21:30")

    def test_generated_language_sets_the_defaults(self):
        zh = dict(FEED, id="demo-zh", lang="zh", rhythm={"trigger": "schedule",
                                                         "default": {"en": "daily 07:30", "zh": "每天 07:30"}})
        self.bp.write_text(json.dumps(zh, ensure_ascii=False), encoding="utf-8")
        prof = self.app("init")["profile"]
        self.assertEqual((prof["language"], prof["rhythm"]), ("zh", "每天 07:30"))
        self.assertEqual(self.app("plan")["stages"][0]["do"], "找资料")


    def test_rating_is_asked_for_the_day_after(self):
        self.app("init", "--interest", "history=0.8")
        unit = self.app("plan", "--n", "1")["briefs"][0]["unit_id"]
        self.app("log", unit, "--title", "Done")
        same_day = self.app("today")
        self.assertEqual(same_day["rate_later"], [unit])
        self.assertFalse(any(step.startswith("rate ") for step in same_day["next"]))
        next_day = self.app("today", date="2026-03-03")
        self.assertIn(f"rate {unit} <1-5>", next_day["next"])
        self.assertNotIn("rate_later", next_day)


class GuideLoop(Base):
    blueprint = json.loads((ROOT / "skills" / "anyapp-to-personalagents" / "catalog" / "zhihu.json")
                           .read_text(encoding="utf-8"))

    def test_a_question_gets_its_own_brief(self):
        self.app("init")
        empty = self.app("plan", "--dry-run")
        self.assertIn("plan --ask", empty["briefs"][0]["why"])              # says how to hand the question over
        self.app("queue", "add", "saved for later")
        first = self.app("plan", "--ask", "Should we move to Postgres?")
        asked = first["asked"]
        brief = [b for b in first["briefs"] if b["unit_id"] == asked][0]
        self.assertEqual((brief["request"], brief["topic"], brief["source"]),
                         ("Should we move to Postgres?", None, "queue"))
        self.assertEqual([s["text"] for s in first["saved"]], ["saved for later"])   # not served in its place
        again = self.app("plan", "--ask", "Should we move to Postgres?")
        self.assertEqual((again["asked"], again["added"]), (asked, 0))      # asked twice: one brief
        second = self.app("plan", "--ask", "And what about SQLite?", "--topic", "databases")
        self.assertNotEqual(second["asked"], asked)                         # a new question does not wait
        self.assertEqual([b["topic"] for b in second["briefs"] if b["unit_id"] == second["asked"]], ["databases"])
        self.app("log", asked, "--title", "Postgres or not")
        self.app("rate", asked, "5")
        self.assertNotIn("Should we move to Postgres?", [a["topic"] for a in self.app("stats")["arms"]])
        self.assertIn("error", self.fails(APP, "plan", "--ask", " "))
        self.assertIn("error", self.fails(APP, "plan", "--ask", "x", "--dry-run"))


class CoachLoop(Base):
    blueprint = variant("coach")

    def test_card_import_lists_repeats_missing_sides_and_long_backs(self):
        self.app("card", "add", "--front", "Mitochondria", "--back", "Where aerobic respiration happens.")
        deck = self.tmp / "deck.json"
        deck.write_text(json.dumps([
            {"front": "mitochondria", "back": "Repeat with another case."},
            {"front": "Ribosome", "back": "Builds proteins from amino acids."},
            {"front": "Golgi apparatus", "back": ""},
            {"front": "Cell membrane", "back": " ".join(["word"] * 30)},
            {"front": "线粒体", "back": "细胞进行有氧呼吸的主要场所，" * 4},
            {"front": "核糖体", "back": "合成蛋白质的场所。"}], ensure_ascii=False), encoding="utf-8")
        out = self.app("card", "import", deck, "--max-words", "25")
        self.assertEqual((out["added"], out["skipped"], out["total"]), (2, 4, 3))
        self.assertEqual(out["duplicates"], ["mitochondria"])
        self.assertEqual(out["incomplete"], [{"row": 3, "missing": "back"}])
        self.assertEqual([c["front"] for c in out["long_backs"]], ["Cell membrane", "线粒体"])
        self.assertFalse(out["ok"])
        again = self.app("card", "import", deck)
        self.assertEqual((again["added"], len(again["duplicates"]), "long_backs" in again), (2, 3, False))

    def test_leitner_schedule_across_dates(self):
        self.app("card", "add", "--front", "bonjour", "--back", "hello")
        deck = self.tmp / "deck.tsv"
        deck.write_text("chat\tcat\tanimals\nchien\tdog\nbonjour\thello\n", encoding="utf-8")
        imported = self.app("card", "import", deck)
        self.assertEqual((imported["added"], imported["skipped"], imported["total"]), (2, 1, 3))
        plan = self.app("plan")["briefs"][0]
        self.assertEqual(plan["counts"], {"due": 0, "new": 3})
        first = self.app("grade", "c0001", "again")          # a miss comes back tomorrow
        self.assertEqual((first["card"]["box"], first["card"]["due"]), (0, "2026-03-03"))
        self.assertEqual(first["card"]["lapses"], 0)         # a first miss is not a lapse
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
        # A new card answered well the first time skips tomorrow: good = 2 days, easy = 4, hard = 1.
        good = self.app("grade", "c0002", "good", date="2026-03-13")
        self.assertEqual((good["card"]["box"], good["interval_days"], good["card"]["due"]), (1, 2, "2026-03-15"))
        easy = self.app("grade", "c0003", "easy", date="2026-03-13")
        self.assertEqual((easy["card"]["box"], easy["interval_days"]), (2, 4))
        self.assertTrue((self.state / "reviews.jsonl").is_file())

    def test_new_cards_respect_profile_limit(self):
        self.app("init", "--set", "new_per_day=1")
        for word in ("un", "deux", "trois"):
            self.app("card", "add", "--front", word, "--back", word.upper())
        brief = self.app("plan")["briefs"][0]
        self.assertEqual((brief["counts"]["new"], brief["held_back"]), (1, 2))
        self.assertIn("2", brief["why"])
        self.assertEqual(self.app("due")["held_back"], 2)
        again = self.app("plan")                              # asking twice does not open a second session
        self.assertEqual((again["briefs"][0]["unit_id"], again["reused"]), (brief["unit_id"], 1))
        self.assertEqual(len(self.app("plan", "--show")["briefs"]), 1)
        self.assertIn("error", self.fails(APP, "grade", "c0099", "good"))

    def test_card_example_and_unverified_flag(self):
        card = self.app("card", "add", "--front", "la cuenta", "--back", "the bill",
                        "--example", "La cuenta, por favor.", "--unverified")["card"]
        self.assertEqual((card["example"], card["verified"]), ("La cuenta, por favor.", False))
        deck = self.tmp / "deck.tsv"
        deck.write_text("agua\twater\tfood\tUn vaso de agua.\n", encoding="utf-8")
        self.app("card", "import", deck)
        new = self.app("due")["new"]
        self.assertEqual(new[1]["example"], "Un vaso de agua.")
        self.assertNotIn("verified", new[1])


class LedgerLoop(Base):
    blueprint = variant("ledger", rhythm={"trigger": "schedule", "default": "weekly Sunday 20:00"})

    def test_recurring_finds_steady_charges_and_flags_changes(self):
        def add(kind, value, day, note):
            self.app("add", "--kind", kind, "--value", str(value), "--unit", "USD", "--at", day, "--note", note,
                     date="2026-12-15")
        for day in ("2026-06-30", "2026-07-31", "2026-08-31", "2026-09-30", "2026-10-31"):
            add("Entertainment", 15.49, day, "NETFLIX.COM 866-579")
        add("Entertainment", 17.99, "2026-11-30", "NETFLIX.COM 866-123")
        for day in ("2026-07-21", "2026-08-21", "2026-09-21"):
            add("Software", 9.99, day, "Dropbox*AB12CD")
        for day in ("2026-11-03", "2026-11-10", "2026-11-17", "2026-11-24", "2026-12-01", "2026-12-08"):
            add("Fitness", 12, day, "ClassPass Weekly")
        for day, value in (("2026-11-02", 80), ("2026-11-09", 34), ("2026-11-30", 120)):
            add("Groceries", value, day, f"Whole Foods #{value}")
        add("Software", 99, "2025-12-20", "Adobe yearly")
        for month, value in (("06", 4), ("07", 4), ("08", 4), ("09", 6.25), ("10", 6.25)):
            add("News", value, f"2026-{month}-17", f"NYTimes Digital #{month}883")
        for month, value in (("06", 10), ("07", 20), ("08", 10)):
            add("Software", value, f"2026-{month}-02", "Zoom Video")
        out = self.app("recurring", "--out", self.tmp / "subs.csv", date="2026-12-15")
        by = {x["merchant"]: x for x in out["recurring"]}
        self.assertEqual(list(by), ["ClassPass Weekly", "NETFLIX.COM 866-123", "Dropbox*AB12CD",
                                    "NYTimes Digital #10883"])
        self.assertEqual(by["NYTimes Digital #10883"]["price_change"], {"from": 4.0, "to": 6.25, "since": "2026-09-17"})
        netflix = by["NETFLIX.COM 866-123"]
        self.assertEqual((netflix["interval"], netflix["count"], netflix["next_expected"]),
                         ("monthly", 6, "2026-12-30"))
        self.assertEqual(netflix["price_change"], {"from": 15.49, "to": 17.99, "since": "2026-11-30"})
        self.assertEqual(by["ClassPass Weekly"]["next_expected"], "2026-12-15")
        self.assertTrue(by["Dropbox*AB12CD"]["overdue"])
        self.assertNotIn("overdue", netflix)
        self.assertEqual(sorted(x["merchant"] for x in out["irregular"]), ["Whole Foods #120", "Zoom Video"])
        self.assertEqual(out["per_year_total"], round(sum(x["per_year"] for x in out["recurring"] if not x.get("overdue")), 2))
        rows = (self.tmp / "subs.csv").read_text(encoding="utf-8").splitlines()
        self.assertEqual((len(rows), rows[0].split(",")[0]), (5, "merchant"))
        self.assertIn("15.49 -> 17.99 (2026-11-30)", rows[2])
        self.assertEqual(self.app("recurring", "--min", "7", date="2026-12-15")["count"], 0)

    def test_progress_caps_the_rise_and_holds_after_a_missed_session(self):
        for day in ("07", "09", "11", "13"):
            self.app("add", "--kind", "run", "--value", "30", "--unit", "min", "--also", "km=5",
                     "--at", f"2026-12-{day}", date="2026-12-13")
            self.app("add", "--kind", "effort", "--value", "6", "--at", f"2026-12-{day}", date="2026-12-13")
        self.app("add", "--kind", "swim", "--value", "1", "--unit", "km", "--at", "2026-12-12", date="2026-12-13")
        plan = self.tmp / "next.json"
        plan.write_text(json.dumps({"events": [
            {"title": "Easy", "start": "2026-12-14T07:00", "minutes": 30},
            {"title": "Intervals", "start": "2026-12-16T07:00", "minutes": 35},
            {"title": "Easy", "start": "2026-12-18", "minutes": 30},
            {"title": "Long", "start": "2026-12-20T08:00", "end": "2026-12-20T08:40"}]}), encoding="utf-8")
        over = self.app("progress", plan, date="2026-12-13")
        self.assertFalse(over["ok"])
        self.assertEqual(over["window"], {"start": "2026-12-07", "end": "2026-12-13"})
        self.assertEqual((over["last_week"]["minutes"], over["last_week"]["mean_effort"]), (120.0, 6.0))
        self.assertEqual((over["next"]["minutes"], over["rule"]["limit_minutes"]), (135.0, 132.0))
        self.assertEqual(over["problems"][0]["over_by"], 3.0)
        self.assertNotIn("kept", over)
        plan.write_text(plan.read_text(encoding="utf-8").replace('"minutes": 35', '"minutes": 32'), encoding="utf-8")
        fine = self.app("progress", plan, date="2026-12-13")
        self.assertTrue(fine["ok"] and fine["kept"])
        for day in ("14", "16", "18"):
            self.app("add", "--kind", "run", "--value", "30", "--unit", "min", "--at", f"2026-12-{day}",
                     date=f"2026-12-{day}")
        later = self.tmp / "later.json"
        later.write_text(json.dumps([{"title": "Easy", "start": "2026-12-21", "minutes": 30},
                                     {"title": "Long", "start": "2026-12-26", "minutes": 70}]), encoding="utf-8")
        held = self.app("progress", later, "--dry-run", date="2026-12-20")
        self.assertEqual(held["last_week"]["missed_days"], ["2026-12-20"])
        self.assertEqual((held["rule"]["reason"], held["rule"]["limit_minutes"], held["ok"]),
                         ("hold_after_missed", 90.0, False))
        hard = self.app("progress", later, "--last", "200", "--effort", "9", "--missed", "0", "--dry-run",
                        date="2026-12-20")
        self.assertEqual((hard["rule"]["reason"], hard["ok"]), ("hold_after_hard_week", True))
        self.assertIsNone(self.app("progress", later, "--kind", "swim", "--dry-run",
                                   date="2026-12-20")["rule"]["limit_minutes"])
        empty = self.tmp / "empty.json"
        empty.write_text('[{"start": "2026-12-21"}]', encoding="utf-8")
        self.assertIn("no session", self.fails(APP, "progress", empty)["error"])

    def test_import_adds_an_export_once_and_shows_the_sums(self):
        bank = self.tmp / "bank.csv"
        bank.write_text("Date,Description,Category,Amount\n"
                        "2026-11-01,Netflix,Entertainment,-15.49\n"
                        "2026-11-02,Transfer to Savings,Transfer,-500.00\n"
                        "2026-11-03,Whole Foods,Groceries,\"-1,204.10\"\n"
                        "2026-11-03,Whole Foods,Groceries,-12.00\n"
                        "2026-11-04,Spotify,,(11.99)\n"
                        ",Broken row,Misc,-3.00\n", encoding="utf-8")
        self.app("add", "--kind", "Entertainment", "--value", "15.49", "--unit", "USD", "--at", "2026-11-01",
                 "--note", "Netflix")
        trial = self.app("import", bank, "--unit", "USD", "--skip", "transfer", "--negate", "--dry-run")
        self.assertTrue(trial["dry_run"])
        self.assertEqual(len(self.app("export")["entries"]), 1)
        done = self.app("import", bank, "--unit", "USD", "--skip", "transfer", "--negate")
        self.assertEqual((done["rows"], done["added"], done["already_in_ledger"]), (6, 3, 1))
        self.assertEqual([row["note"] for row in done["skipped"]], ["Transfer to Savings"])
        self.assertEqual([row["row"] for row in done["unreadable"]], [7])
        self.assertEqual(done["sums"], {"read": 1743.58, "added": 1228.09, "already_in_ledger": 15.49,
                                        "skipped": 500.0})
        self.assertTrue(done["balanced"])
        self.assertEqual(done["kinds"], {"Groceries": 2, "uncategorised": 1})
        self.assertFalse(done["ok"])
        again = self.app("import", bank, "--unit", "USD", "--skip", "transfer", "--negate")
        self.assertEqual((again["added"], again["already_in_ledger"]), (0, 4))
        alipay = self.tmp / "alipay.csv"
        alipay.write_text("交易时间,交易对方,金额\n2026年11月5日,便利店,¥35.50\n03/04/2026,超市,12\n", encoding="utf-8")
        self.assertIn("--date-order", self.fails(APP, "import", alipay, "--kind", "日用")["error"])
        cn = self.app("import", alipay, "--kind", "日用", "--date-order", "dmy")
        self.assertEqual([e["at"] for e in self.app("export")["entries"][-2:]], ["2026-11-05", "2026-04-03"])
        self.assertEqual(cn["sums"]["added"], 47.5)
        books = self.tmp / "goodreads.csv"
        books.write_text("Title,Number of Pages,Date Read,Exclusive Shelf\nA,320,2026/02/01,read\n"
                         "B,200,,to-read\n", encoding="utf-8")
        read = self.app("import", books, "--kind", "book", "--value", "1", "--at-column", "Date Read",
                        "--note-column", "Title", "--also-column", "pages=Number of Pages",
                        "--where", "Exclusive Shelf=read")
        self.assertEqual((read["added"], read["filtered_out"]), (1, 1))
        self.assertEqual(self.app("export")["entries"][-1]["also"], {"pages": 320.0})

    def test_review_compares_with_previous_period(self):
        self.app("profile", "--set", 'goals.run={"target": 20, "per": "week"}', date="2026-03-02")
        for day in ("02", "04", "06"):
            self.app("add", "--kind", "run", "--value", "5", "--unit", "km", date=f"2026-03-{day}")
        for day in ("09", "11", "13", "15"):
            self.app("add", "--kind", "run", "--value", "6", "--unit", "km", date=f"2026-03-{day}")
        self.assertTrue(self.app("today", date="2026-03-15")["review"]["due"])     # a Sunday
        self.assertTrue(self.app("plan", date="2026-03-15")["review"]["due"])
        peek = self.app("review", "--no-mark", date="2026-03-15")
        self.assertTrue(self.app("today", date="2026-03-15")["review"]["due"])
        run = peek["kinds"]["run"]
        self.assertEqual(peek["window"], {"start": "2026-03-09", "end": "2026-03-15"})
        self.assertEqual((run["count"], run["sum"]), (4, 24.0))
        self.assertEqual((run["previous"]["count"], run["previous"]["sum"]), (3, 15.0))
        self.assertEqual(run["change"], {"sum": 9.0, "pct": 60.0})
        self.assertTrue(run["goal"]["met"])
        done = self.app("review", date="2026-03-15")
        self.assertEqual((done["marked"], done["next_due"]), (True, "2026-03-22"))
        after = self.app("today", date="2026-03-15")["review"]
        self.assertEqual((after["due"], after["next_due"]), (False, "2026-03-22"))
        self.assertTrue(self.app("today", date="2026-03-22")["review"]["due"])
        self.assertFalse(self.app("today", date="2026-03-14")["rhythm"]["due_today"])  # a Saturday
        self.assertTrue(self.app("today", date="2026-03-15")["rhythm"]["due_today"])

    def test_week_is_the_one_that_ends_on_the_rhythm_day(self):
        # Three sessions in the week of Mon 7 Dec to Sun 13 Dec, reviewed late, on Tuesday 15 Dec.
        self.app("profile", "--set", 'goals.effort={"target": 8, "per": "entry", "direction": "at_most"}')
        self.app("add", "--kind", "run", "--value", "42", "--unit", "min", "--also", "km=7", "--at", "2026-12-08")
        self.app("add", "--kind", "strength", "--value", "40", "--unit", "min", "--at", "2026-12-10")
        self.app("add", "--kind", "run", "--value", "39", "--unit", "min", "--value2", "6.2", "--unit2", "km",
                 "--at", "2026-12-12")
        plan = self.app("plan", date="2026-12-15")
        self.assertEqual(plan["review"]["window"], {"start": "2026-12-07", "end": "2026-12-13"})
        self.assertEqual(plan["review"]["entries_in_window"], 3)
        review = self.app("review", date="2026-12-15")
        self.assertEqual(review["window"], {"start": "2026-12-07", "end": "2026-12-13"})
        run = review["kinds"]["run"]
        self.assertEqual((run["count"], run["by_unit"]), (2, {"km": 13.2, "min": 81.0}))
        self.assertEqual(review["kinds"]["strength"]["by_unit"], {"min": 40.0})
        self.assertEqual(review["totals_by_unit"], {"km": 13.2, "min": 121.0})   # km never added to minutes
        goal = review["kinds"]["effort"]["goal"]
        self.assertEqual((goal["met"], goal.get("no_data")), (False, True))       # nothing logged is not a pass
        # The late review does not push the next one back: it is due on the next Sunday.
        self.assertEqual(review["next_due"], "2026-12-20")
        self.assertFalse(self.app("today", date="2026-12-19")["review"]["due"])
        self.assertTrue(self.app("today", date="2026-12-20")["review"]["due"])
        self.assertIn("error", self.fails(APP, "add", "--kind", "run", "--value", "5", "--unit", "km", "--also", "km=5"))

    def test_first_review_drops_nothing_and_the_next_repeats_nothing(self):
        # Notes dated across this week, first review asked for on Tuesday 15 Dec; the rhythm day is Sunday.
        for day, note in (("2026-12-09", "a"), ("2026-12-12", "b"), ("2026-12-13", "c"), ("2026-12-15", "d")):
            self.app("add", "--kind", "memo", "--value", "1", "--unit", "note", "--note", note, "--at", day)
        first = self.app("review", date="2026-12-15")
        self.assertEqual(first["window"], {"start": "2026-12-09", "end": "2026-12-15"})
        self.assertEqual([e["note"] for e in first["list"]], ["a", "b", "c", "d"])      # the text, not only counts
        self.assertRegex(first["unit_id"], r"^20261215-\d\d$")
        self.assertEqual(self.app("review", date="2026-12-15")["window"], first["window"])   # asked again that day
        self.app("log", first["unit_id"], "--title", "week one", date="2026-12-15")
        self.app("add", "--kind", "memo", "--value", "1", "--unit", "note", "--note", "e", "--at", "2026-12-18")
        second = self.app("review", date="2026-12-20")
        self.assertEqual(second["window"], {"start": "2026-12-16", "end": "2026-12-20"})
        self.assertEqual(([e["note"] for e in second["list"]], second["days"]), (["e"], 5))
        self.assertIn("window_note", second)
        fixed = self.app("review", "--end", "2026-12-20", "--no-mark", date="2026-12-20")
        self.assertEqual(fixed["window"], {"start": "2026-12-14", "end": "2026-12-20"})     # --end: a plain 7 days

    def test_month_and_year_windows(self):
        for day, value in (("2026-10-20", 30), ("2026-11-03", 12), ("2026-11-28", 8), ("2026-12-02", 5)):
            self.app("add", "--kind", "coffee", "--value", str(value), "--unit", "USD", "--at", day)
        early = self.app("review", "--period", "month", "--no-mark", date="2026-12-03")
        self.assertEqual(early["window"], {"start": "2026-11-01", "end": "2026-11-30"})   # whole last month
        self.assertEqual(early["previous_window"]["start"], "2026-10-01")
        self.assertEqual((early["kinds"]["coffee"]["sum"], early["kinds"]["coffee"]["previous"]["sum"]), (20.0, 30.0))
        late = self.app("review", "--period", "month", "--no-mark", date="2026-12-20")
        self.assertEqual(late["window"], {"start": "2026-12-01", "end": "2026-12-20"})    # month to date
        year = self.app("review", "--period", "year", "--no-mark", date="2026-12-20")
        self.assertEqual((year["window"]["start"], year["kinds"]["coffee"]["sum"]), ("2026-01-01", 55.0))
        self.app("profile", "--set", "review_period=month", "--set", "rhythm=monthly 1 09:00")
        done = self.app("review", date="2026-12-03")
        self.assertEqual((done["window"]["end"], done["next_due"]), ("2026-11-30", "2027-01-01"))
        empty = self.app("review", "--period", "week", "--no-mark", "--end", "2026-06-07", date="2026-12-03")
        self.assertIn("empty", empty)
        self.assertIn("error", self.fails(APP, "profile", "--set", "review_period=decade"))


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


    def test_job_done_checks_the_index_against_the_inputs(self):
        scans = []
        for name in ("bill.jpg", "lease-1.jpg", "lease-2.jpg", "receipt.png"):
            path = self.tmp / name
            path.write_text(name)
            scans.append(path)
        job = self.app("job", "new", "--input", *scans)["job"]
        index = self.tmp / "index.csv"
        index.write_text("new name,type,date,original file\n"
                         "2026-03 Power bill.pdf,bill,2026-03-01,bill.jpg\n"
                         "2026 Lease.pdf,lease,2026-01-10,lease-1.jpg\n"
                         "2026 Lease.pdf,lease,2026-01-10,lease-2.jpg\n"
                         "Old receipt.pdf,receipt,,photos/bill.jpg\n"
                         "Mystery.pdf,other,,scan-9.jpg\n", encoding="utf-8")
        done = self.app("job", "done", job["id"], "--output", index, "--index", index)
        self.assertFalse(done["ok"])
        self.assertTrue(done["originals_intact"])
        problems = done["index"]["problems"]
        self.assertEqual((done["index"]["rows"], done["index"]["inputs"], len(problems)), (5, 4, 4))
        self.assertIn("receipt.png", problems[0])
        self.assertIn("bill.jpg", problems[1])
        self.assertIn("scan-9.jpg", problems[2])
        self.assertIn("2026 lease.pdf", problems[3])
        self.assertEqual(done["index"]["name_column"], "new name")
        fixed = self.tmp / "fixed.csv"
        fixed.write_text("新文件名,原文件\n电费.pdf,bill.jpg\n租约第1页.pdf,lease-1.jpg\n"
                         "租约第2页.pdf,lease-2.jpg\n收据.pdf,receipt.png\n", encoding="utf-8")
        again = self.app("job", "new", "--input", *scans)["job"]
        good = self.app("job", "done", again["id"], "--output", fixed, "--index", fixed)
        self.assertTrue(good["ok"])
        self.assertEqual(good["index"]["problems"], [])
        self.assertIn("column", self.fails(APP, "job", "done", again["id"], "--output", fixed,
                                           "--index", fixed, "--column", "source")["error"])


class Engine(Base):
    """Each loop's engine: the ranking it borrows from a large platform, and how it learns."""

    def write(self, name, data):
        path = self.tmp / name
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return path

    def use(self, loop, **extra):
        self.blueprint = variant(loop, **extra)
        self.bp.write_text(json.dumps(self.blueprint, ensure_ascii=False), encoding="utf-8")
        self.state = self.home / self.blueprint["id"]

    def test_feed_rank_scores_explains_and_spreads_topics(self):
        self.app("init", "--interest", "history=1", "--interest", "physics=0.6", "--interest", "gossip=-1")
        cands = self.write("c.json", [
            {"id": "a", "title": "Rome, part one", "topic": "history", "published": "2026-03-01"},
            {"id": "b", "title": "Rome, part two", "topic": "history", "published": "2026-03-02"},
            {"id": "c", "title": "Quarks", "topic": "physics", "published": "2026-03-02"},
            {"id": "d", "title": "Old quarks", "topic": "physics", "published": "2026-01-01"},
            {"id": "g", "title": "Gossip", "topic": "gossip"}])
        out = self.app("rank", cands, "--n", "2")
        self.assertEqual(out["engine"], "Recommender")
        self.assertEqual([x["id"] for x in out["left_out"]], ["g"])
        top = out["ranked"]
        self.assertEqual(len(top), 2)
        self.assertEqual(len({x["topic"] for x in top}), 2, "re-ranking spreads the top two over two topics")
        for item in top:
            self.assertEqual(set(item["parts"]) >= {"affinity", "freshness", "fit", "boost", "diversity_penalty"}, True)
        full = {x["id"]: x for x in self.app("rank", cands, "--dry-run")["ranked"]}
        self.assertLess(full["d"]["parts"]["freshness"], 0.01, "a story from January is stale by March")

    def test_feed_pick_counts_as_a_soft_success(self):
        self.app("init", "--interest", "history=0.5")
        cands = self.write("c.json", [{"id": "x", "title": "Inflation", "topic": "economics"}])
        self.app("rank", cands)
        before = self.app("engine")["learned"]["arms"].get("economics")
        self.assertIsNone(before)
        self.assertEqual(self.app("pick", "x")["topic"], "economics")
        self.assertGreater(self.app("engine")["learned"]["arms"]["economics"], 0.5)

    def test_pick_needs_a_ranking_and_a_known_item(self):
        self.app("init")
        self.assertIn("rank", self.fails(APP, "pick", "x")["error"])
        self.app("rank", self.write("c.json", [{"id": "x", "title": "T", "topic": "t"}]))
        self.assertIn("not in", self.fails(APP, "pick", "nope")["error"])

    def test_coach_learns_half_lives_from_grades(self):
        self.use("coach")
        self.app("init")
        for i in range(3):
            self.app("card", "add", "--front", f"w{i}", "--back", f"b{i}", "--tag", "verbs" if i else "nouns")
        ids = [c["id"] for c in json.loads((self.state / "cards.json").read_text())["cards"]]
        self.app("grade", ids[0], "good", date="2026-03-01")
        self.app("grade", ids[1], "again", date="2026-03-01")
        self.app("grade", ids[2], "easy", date="2026-03-01")
        first = self.app("engine")["learned"]["theta"]
        out = self.app("grade", ids[0], "good", date="2026-03-05")
        self.assertTrue(out["recall_model"]["recalled"])
        self.assertNotEqual(out["recall_model"]["theta"], first)
        ranked = self.app("rank", date="2026-03-06")
        self.assertEqual(ranked["ranked"][0]["id"], ids[1], "the missed card is the weakest")
        ps = [r["p_recall"] for r in ranked["ranked"]]
        self.assertEqual(ps, sorted(ps))
        self.assertEqual(set(ranked["mastery"]), {"nouns", "verbs"})
        self.assertEqual(self.app("engine")["learned"]["updates"], 1)

    def test_ledger_flags_outliers_and_price_changes(self):
        self.use("ledger")
        self.app("init")
        for month in ("2025-11", "2025-12", "2026-01", "2026-02"):
            self.app("add", "--kind", "bills", "--value", "15.99", "--note", "Netflix", "--at", month + "-03")
        self.app("add", "--kind", "bills", "--value", "17.99", "--note", "Netflix", "--at", "2026-03-01")
        for day in range(1, 9):
            self.app("add", "--kind", "food", "--value", str(20 + day % 3), "--note", "lunch", "--at", f"2026-02-{day:02d}")
        self.app("add", "--kind", "food", "--value", "240", "--note", "party", "--at", "2026-03-02")
        alerts = {a["note"]: a for a in self.app("rank")["alerts"]}
        self.assertIn("Netflix", alerts)
        self.assertEqual(alerts["Netflix"]["usual"], 15.99)
        self.assertGreater(alerts["party"]["z"], 3.5)
        self.assertNotIn("lunch", alerts)

    def test_guide_ranks_filters_and_learns_weights(self):
        self.use("guide")
        self.app("init")
        opts = self.write("o.json", {
            "criteria": {"price": {"weight": 0.6, "better": "lower", "max": 300}, "rating": {"weight": 0.4}},
            "options": [{"id": "cheap", "features": {"price": 100, "rating": 3.5}},
                        {"id": "good", "features": {"price": 250, "rating": 4.9}},
                        {"id": "dear", "features": {"price": 400, "rating": 5.0}}]})
        out = self.app("rank", opts)
        self.assertEqual([x["id"] for x in out["ranked"]], ["cheap", "good"])
        self.assertEqual(out["left_out"][0]["id"], "dear")
        self.assertAlmostEqual(out["ranked"][0]["score"], sum(out["ranked"][0]["parts"].values()), places=3)
        moved = self.app("pick", "good")["weights"]
        self.assertGreater(moved["after"]["rating"], moved["before"]["rating"])
        self.app("rank", opts)
        self.app("pick", "good")
        self.assertEqual(self.app("rank", opts)["ranked"][0]["id"], "good", "after two picks the weights follow")
        self.assertIn("criteria", self.fails(APP, "rank", self.write("n.json", [{"id": "a"}]))["error"])

    def gated(self):
        stages = [dict(s) for s in FEED["stages"]]
        stages[0]["gate"] = {"kind": "taste", "ask": {"en": "Keep these sources?", "zh": "用这些资料？"}}
        stages[1]["back"] = {"to": "research", "when": "A claim has no source"}
        stages[2]["gate"] = {"kind": "consent", "ask": "Publish the episode?"}
        self.use("feed", stages=stages)
        self.app("init")

    def test_taste_gates_stop_asking_once_trusted_consent_gates_never_do(self):
        self.gated()
        brief = self.app("plan")
        gates = {g["stage"]: g for g in brief["gates"]}
        self.assertTrue(gates["research"]["ask"])
        self.assertEqual(gates["voice"]["kind"], "consent")
        for _ in range(3):
            last = self.app("gate", "research", "ok")
            self.app("gate", "voice", "ok")
        self.assertFalse(last["ask_next_time"], "three approvals in a row earn trust")
        gates = {g["stage"]: g for g in self.app("plan")["gates"]}
        self.assertFalse(gates["research"]["ask"])
        self.assertIn("why_not", gates["research"])
        self.assertTrue(gates["voice"]["ask"], "consent is asked every time")
        self.assertTrue(self.app("gate", "research", "edit", "--note", "fewer blogs")["ask_next_time"])
        gates = {g["stage"]: g for g in self.app("plan")["gates"]}
        self.assertEqual(gates["research"]["they_changed"], ["fewer blogs"])
        self.assertIn("no gate", self.fails(APP, "gate", "script", "ok")["error"])

    def test_a_skipped_gate_is_shown_and_a_correction_brings_the_question_back(self):
        self.gated()
        for _ in range(3):
            self.app("gate", "research", "ok")
        gate = {g["stage"]: g for g in self.app("plan")["gates"]}["research"]
        self.assertFalse(gate["ask"])
        self.assertTrue(gate["show"], "the agent says what it assumed")
        self.assertIn("gate research missed", gate["why_not"])
        missed = self.app("gate", "research", "missed", "--note", "wanted primary sources")
        self.assertTrue(missed["ask_next_time"], "one correction after the fact is enough to ask again")
        self.assertIn("next", missed)
        gate = {g["stage"]: g for g in self.app("plan")["gates"]}["research"]
        self.assertEqual(gate["they_changed"], ["wanted primary sources"])

    def test_a_gate_they_often_change_keeps_asking(self):
        self.gated()
        for answer in ("ok", "edit", "ok", "ok", "edit", "ok", "ok"):
            self.app("gate", "research", answer, "--note", "x")
        gate = {g["stage"]: g for g in self.app("plan")["gates"]}["research"]
        self.assertTrue(gate["ask"], "changed 2 of the last 7 times: still worth a question")
        self.assertGreater(gate["change_chance"], 0.25)

    def test_back_edges_that_repeat_become_lessons(self):
        self.gated()
        first = self.app("back", "script", "research", "--reason", "no source for the 1971 date")
        self.assertEqual(first["redo_from"], "research")
        self.assertNotIn("lesson", first)
        second = self.app("back", "script", "research", "--reason", "quote not traced")
        self.assertEqual(second["lesson"]["to"], "research")
        self.assertTrue(self.app("plan")["lessons"])
        self.assertIn("leads to", self.fails(APP, "back", "research", "script", "--reason", "x")["error"])

    def runs(self, start, n):
        day = date.fromisoformat(start)
        for i in range(n):
            self.app("log", "r{}".format(day.isoformat()), "--title", "run", date=day.isoformat())
            day += timedelta(days=7)
        return day.isoformat()

    def test_lessons_are_counted_in_runs_and_stay_while_they_work(self):
        self.gated()
        self.app("back", "script", "research", "--reason", "no source", date="2026-01-05")
        self.app("back", "script", "research", "--reason", "quote not traced", date="2026-01-05")
        # weekly runs: a days window would have dropped the lesson months ago
        later = self.runs("2026-01-12", 25)
        self.assertTrue(self.app("plan", date=later)["lessons"], "25 weekly runs later the lesson is still there")
        self.app("back", "script", "research", "--reason", "date wrong again", date=later)
        later = self.runs(later, 10)
        kept = self.app("plan", date=later)["lessons"][0]
        self.assertEqual(kept["times"], 3, "one more send-back keeps a working lesson alive")
        later = self.runs(later, 31)
        self.assertNotIn("lessons", self.app("plan", date=later), "it fades once nothing goes back for 30 runs")

    def test_graph_draws_gates_and_back_edges(self):
        self.gated()
        graph = self.app("graph")
        kinds = {(e["from"], e["to"], e.get("kind")) for e in graph["edges"]}
        self.assertIn(("stage:script", "stage:research", "back"), kinds)
        self.assertEqual(sorted(g["stage"] for g in graph["analysis"]["gates"]), ["research", "voice"])
        self.assertTrue(graph["analysis"]["inner_loops"])

    def test_guide_drops_learned_weights_when_the_stated_ones_change(self):
        self.use("guide")
        self.app("init")
        opts = {"criteria": {"price": {"weight": 0.6, "better": "lower"}, "rating": {"weight": 0.4}},
                "options": [{"id": "cheap", "features": {"price": 100, "rating": 3.5}},
                            {"id": "good", "features": {"price": 250, "rating": 4.9}}]}
        self.app("rank", self.write("o.json", opts))
        self.app("pick", "good")
        opts["criteria"]["price"]["weight"] = 0.9
        opts["criteria"]["rating"]["weight"] = 0.1
        out = self.app("rank", self.write("o2.json", opts))
        weights = {k: v["weight"] for k, v in out["criteria"].items()}
        self.assertAlmostEqual(weights["price"], 0.9, places=3)

    def test_guide_leaves_out_options_missing_a_hard_limit(self):
        self.use("guide")
        self.app("init")
        out = self.app("rank", self.write("o.json", {
            "criteria": {"price": {"weight": 1, "better": "lower", "max": 300}},
            "options": [{"id": "a", "features": {"price": 100}}, {"id": "b", "features": {}}]}))
        self.assertEqual([x["id"] for x in out["ranked"]], ["a"])
        self.assertIn("unknown", out["left_out"][0]["why"] if "why" in out["left_out"][0] else json.dumps(out["left_out"][0]))

    def test_coach_ranks_only_due_cards(self):
        self.use("coach")
        self.app("init")
        for i in range(2):
            self.app("card", "add", "--front", f"w{i}", "--back", f"b{i}")
        ids = [c["id"] for c in json.loads((self.state / "cards.json").read_text())["cards"]]
        self.app("grade", ids[0], "easy", date="2026-03-01")
        out = self.app("rank", date="2026-03-02")
        self.assertNotIn(ids[0], [r["id"] for r in out["ranked"]])
        self.assertEqual(out["not_due"], 1)

    def test_ledger_keeps_units_apart(self):
        self.use("ledger")
        self.app("init")
        for month in ("2025-11", "2025-12", "2026-01", "2026-02"):
            self.app("add", "--kind", "bills", "--value", "15.99", "--unit", "USD", "--note", "Netflix", "--at", month + "-03")
        self.app("add", "--kind", "bills", "--value", "98", "--unit", "CNY", "--note", "Netflix", "--at", "2026-03-01")
        self.assertNotIn("Netflix", {a["note"] for a in self.app("rank")["alerts"]})

    def test_export_carries_the_engine_and_the_gates(self):
        self.gated()
        self.app("gate", "research", "ok")
        self.app("back", "script", "research", "--reason", "x")
        out = self.app("export")
        for key in ("engine", "gates", "backs"):
            self.assertIn(key, out)

    def test_studio_recommends_the_styles_that_earned_stars(self):
        self.use("studio", state={"arms": ["pace"]})
        self.app("init")
        for n, (pace, stars) in enumerate([("fast", 5), ("fast", 5), ("slow", 1), ("slow", 2)]):
            self.app("log", f"u{n}", "--title", "t", "--tag", f"pace={pace}")
            self.app("rate", f"u{n}", str(stars))
        post = self.app("rank")["posteriors"]["pace"]
        self.assertGreater(post["fast"]["mean"], post["slow"]["mean"])
        presets = self.write("p.json", [{"id": "s", "tags": {"pace": "slow"}}, {"id": "f", "tags": {"pace": "fast"}}])
        wins = sum(self.app("rank", presets, seed=s)["ranked"][0]["id"] == "f" for s in range(8))
        self.assertGreaterEqual(wins, 6)

    def test_graph_closes_one_feedback_cycle(self):
        graph = self.app("graph")
        ids = {n["id"] for n in graph["nodes"]}
        self.assertTrue({"engine", "unit", "person", "signal", "memory"} <= ids)
        edges = {(e["from"], e["to"]) for e in graph["edges"]}
        cycle = graph["cycle"]
        self.assertEqual(cycle[0], cycle[-1])
        for a, b in zip(cycle, cycle[1:]):
            self.assertIn((a, b), edges)
        self.assertEqual(graph["analysis"]["unguarded"], [], "every preferred capability here has a fallback")
        self.assertEqual(graph["analysis"]["stages_by_capability"]["web"], ["research"])
        mermaid = self.raw(APP, "graph", "--format", "mermaid").stdout
        self.assertTrue(mermaid.startswith("flowchart LR"))
        self.assertIn('memory -.->|"steers"| engine', mermaid)
        dot = self.raw(APP, "graph", "--format", "dot").stdout
        self.assertIn("digraph", dot)

    def test_every_loop_has_an_engine_in_both_languages(self):
        for loop in ("feed", "coach", "studio", "ledger", "guide"):
            self.use(loop)
            en, zh = self.app("engine"), self.app("engine", "--lang", "zh")
            self.assertTrue(en["name"] and zh["name"] and en["name"] != zh["name"])
            self.assertGreaterEqual(len(en["steps"]), 3)
            self.assertIn("learned", en)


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

    def test_page_shows_photos_and_reports_the_missing_ones(self):
        album = self.tmp / "album"
        (album / "shots").mkdir(parents=True)
        (album / "shots" / "sea view.png").write_bytes(PNG_1X1)
        (self.tmp / "far.png").write_bytes(PNG_1X1)
        source = album / "album.md"
        source.write_text("# Trip\n\n## Day 1\n\n![The sea](shots/sea view.png)\n![Gone](shots/gone.png)\n\n"
                          "Text between.\n\n![Elsewhere](../far.png)\n![Web](https://example.com/a.png)\n",
                          encoding="utf-8")
        result = self.kit("page", "--in", source, "--out", album / "album.html")
        self.assertEqual((result["images"], result["missing_images"]),
                         (4, ["shots/gone.png", "https://example.com/a.png"]))
        self.assertEqual(len(result["warnings"]), 2)             # two not shown, one outside the folder
        page = parse_html(result["out"])
        self.assertEqual(page.count("figure"), 4)
        self.assertEqual([dict(attrs)["src"] for tag, attrs in page.tags if tag == "img"],
                         ["shots/sea%20view.png", "../far.png"])
        self.assertNotIn("example.com", Path(result["out"]).read_text(encoding="utf-8"))
        one = self.kit("page", "--in", source, "--out", self.tmp / "one.html", "--embed-images")
        sources = [dict(attrs)["src"] for tag, attrs in parse_html(one["out"]).tags if tag == "img"]
        self.assertEqual(len(sources), 2)
        self.assertTrue(all(src.startswith("data:image/") for src in sources))
        (self.tmp / "none.md").write_text("# A\n\nNo photos.\n", encoding="utf-8")
        self.assertNotIn("images", self.kit("page", "--in", self.tmp / "none.md", "--out", self.tmp / "none.html"))

    def test_page_keeps_small_headings_and_rules(self):
        source = self.tmp / "week.md"
        source.write_text("# Week\n\n## Notes\n\n### Monday\n\nOne line.\n\n---\n\n#### Tuesday\n\nTwo.\n",
                          encoding="utf-8")
        result = self.kit("page", "--in", source, "--out", self.tmp / "week.html")
        self.assertEqual(result["sections"], 1)                    # ### does not open a new section
        page = parse_html(result["out"])
        self.assertEqual((page.count("h3"), page.count("hr")), (2, 1))
        text = "".join(page.text)
        self.assertNotIn("---", text)
        self.assertNotIn("###", text)

    def test_cards_lay_out_lists_and_tables_and_say_when_text_is_cut(self):
        blocks = load_kit().card_blocks("Intro **bold**\n\n- one\n2. two\n3.5 km is not a list\n"
                                 "| Item | Yuan |\n|---|---|\n| Lunch | 300 |\n")
        self.assertEqual(blocks[0], ("p", "Intro bold"))
        self.assertEqual([b for b in blocks if b[0] == "li"], [("li", None, "one"), ("li", "2", "two")])
        self.assertIn(("p", "3.5 km is not a list"), blocks)
        self.assertEqual(blocks[-1], ["table", [["Item", "Yuan"], ["Lunch", "300"]], True])
        source = self.tmp / "cards.json"
        source.write_text(json.dumps([
            {"title": "Cost", "body": "| Item | Yuan |\n|---|---|\n| Lunch | 300 |\n| Total | 420 |"},
            {"title": "Short", "body": "- one\n- two"},
            {"title": "Far too long", "body": "\n".join(f"Line {n} of a card that never ends." for n in range(80))}]))
        result = self.kit("cards", "--in", source, "--out", self.tmp / "png", "--width", "540", "--height", "720")
        if result.get("degraded"):
            self.skipTest(result["reason"])
        self.assertEqual(len(result["files"]), 3)
        self.assertEqual(result["cut"], [3])                       # dropped lines are reported, not hidden
        self.assertIn("split", result["warning"])
        short = self.tmp / "short.json"
        short.write_text(json.dumps([{"title": "Short", "body": "- one\n- two"}]))
        self.assertNotIn("cut", self.kit("cards", "--in", short, "--out", self.tmp / "png2"))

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

    @unittest.skipUnless(has_pillow(), "Pillow is not installed")
    def test_cards_can_centre_a_title_card_for_a_video(self):
        from PIL import Image
        source = self.tmp / "titles.json"
        source.write_text(json.dumps([{"title": "Saturday market", "body": "Three minutes"}]), encoding="utf-8")

        def inked_rows(*flags):
            result = self.kit("cards", "--in", source, "--out", self.tmp / ("png" + "".join(flags)),
                              "--width", "360", "--height", "640", *flags)
            if result.get("degraded"):
                self.skipTest(result["reason"])
            image = Image.open(result["files"][0]).convert("RGB")
            paper = image.getpixel((0, 0))
            return [y for y in range(640) if any(image.getpixel((x, y)) != paper for x in range(0, 360, 2))]

        plain, centred = inked_rows(), inked_rows("--center")
        self.assertLess(plain[0], 60)                 # the usual card starts at the top
        self.assertGreater(plain[-1], 560)            # and carries a page count at the bottom
        self.assertGreater(centred[0], 200)           # a title card sits in the middle
        self.assertLess(centred[-1], 440)             # with no page count
        self.assertLess(abs((centred[0] + centred[-1]) / 2 - 320), 40)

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

    def test_cut_checks_the_list_and_places_every_shot(self):
        for name in ("a.mp4", "b.mov", "title.png"):
            (self.tmp / name).write_bytes(b"stand-in")
        cutlist = self.tmp / "cutlist.csv"
        cutlist.write_text("file,in,out,seconds,note\ntitle.png,,,2,title\na.mp4,0:01,0:04.5,,opening\n"
                           "b.mov,1,,2.5,close-up\n", encoding="utf-8")
        off = {"ANYAPP_NO_FFMPEG": "1"}
        result = self.kit("cut", "--in", cutlist, "--check", "--target", "8", env=off)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["planned_seconds"], 8.0)
        self.assertEqual([(shot["kind"], shot["start"], shot["end"]) for shot in result["timeline"]],
                         [("still", 0.0, 2.0), ("clip", 2.0, 5.5), ("clip", 5.5, 8.0)])
        self.assertEqual(result["timeline"][1]["note"], "opening")
        self.assertIn("more than 10%", self.kit("cut", "--in", cutlist, "--check", "--target", "20",
                                                env=off)["problems"][0])
        captions = self.tmp / "captions.srt"
        captions.write_text("1\n00:00:00,000 --> 00:00:02,000\nTitle\n\n2\n00:00:01,500 --> 00:00:02,000\nToo soon\n\n"
                            "3\n00:00:07,000 --> 00:00:09,000\nToo late\n", encoding="utf-8")
        problems = self.kit("cut", "--in", cutlist, "--check", "--captions", captions, env=off)["problems"]
        self.assertEqual(len(problems), 3, problems)
        self.assertIn("less than 1 s", problems[0])
        self.assertIn("before the one before it ends", problems[1])
        self.assertIn("after the cut ends", problems[2])
        # with no ffmpeg a clean list is a degraded result with the timeline, never a crash
        plain = self.kit("cut", "--in", cutlist, "--out", self.tmp / "draft.mp4", env=off)
        self.assertTrue(plain["degraded"])
        self.assertIsNone(plain["out"])
        self.assertEqual(len(plain["timeline"]), 3)
        bad = self.tmp / "bad.csv"
        bad.write_text("file,in,out\nmissing.mp4,0,1\na.mp4,3,2\na.mp4,x,2\na.mp4,,\n", encoding="utf-8")
        result = self.kit("cut", "--in", bad, "--out", self.tmp / "bad.mp4", env=off)
        self.assertFalse(result["ok"])
        self.assertEqual([p.split(":")[0] for p in result["problems"]], ["row 1", "row 2", "row 3", "row 4"])
        self.assertFalse((self.tmp / "bad.mp4").exists())
        headless = self.tmp / "headless.csv"
        headless.write_text("a.mp4,0,1\n", encoding="utf-8")
        self.assertIn("header", self.fails(KIT, "cut", "--in", headless, "--check")["error"])

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs ffmpeg and ffprobe")
    def test_cut_joins_clips_and_stills_into_one_video(self):
        def make(*args):
            done = subprocess.run(["ffmpeg", "-y", "-v", "error", *args], capture_output=True)
            if done.returncode != 0:
                self.skipTest("this ffmpeg cannot make the test clips: " + done.stderr.decode(errors="replace")[-200:])
        make("-f", "lavfi", "-i", "testsrc=size=320x180:rate=25:duration=3", "-f", "lavfi", "-i",
             "sine=frequency=440:duration=3", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
             "-shortest", str(self.tmp / "wide.mp4"))
        make("-f", "lavfi", "-i", "testsrc=size=180x320:rate=30:duration=2", "-c:v", "libx264",
             "-pix_fmt", "yuv420p", str(self.tmp / "tall-silent.mp4"))
        make("-f", "lavfi", "-i", "color=c=teal:size=180x320:duration=1", "-frames:v", "1", str(self.tmp / "title.png"))
        before = {name: (self.tmp / name).read_bytes() for name in ("wide.mp4", "tall-silent.mp4")}
        cutlist = self.tmp / "cutlist.csv"
        cutlist.write_text("file,in,out,seconds,note\ntitle.png,,,1,title\nwide.mp4,0.5,2,,\n"
                           "tall-silent.mp4,,,,whole clip\n", encoding="utf-8")
        result = self.kit("cut", "--in", cutlist, "--out", self.tmp / "out" / "draft.mp4",
                          "--width", "180", "--height", "320", "--target", "4.5")
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["planned_seconds"], 4.5)
        self.assertLess(abs(result["seconds"] - 4.5), 0.5)
        self.assertEqual((result["width"], result["height"]), (180, 320))
        for name, data in before.items():
            self.assertEqual((self.tmp / name).read_bytes(), data)      # the originals are only read
        long = self.tmp / "long.csv"
        long.write_text("file,in,out\nwide.mp4,1,9\n", encoding="utf-8")
        self.assertIn("past the end of the clip", self.kit("cut", "--in", long, "--check")["problems"][0])



class KitScripts(Base):
    """What a script means before any voice engine is involved."""

    def script(self, text, name="script.md"):
        path = self.tmp / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_a_colon_in_a_sentence_is_not_a_speaker(self):
        kit = load_kit()
        solo = kit.parse_script(self.script("# 第三集\n\n今天聊潮汐。\n举个例子：钱塘江大潮。\n注意：这句也要读。\n"))
        self.assertEqual([i["speaker"] for i in solo], [None, None, None])
        self.assertEqual(solo[1]["text"], "举个例子：钱塘江大潮。")
        talk = kit.parse_script(self.script("A: Welcome.\nB: Hello.\nA: For example: tides.\n", "talk.md"))
        self.assertEqual([(i["speaker"], i["text"]) for i in talk],
                         [("A", "Welcome."), ("B", "Hello."), ("A", "For example: tides.")])
        named = kit.parse_script(self.script("Host: One line only.\nThen plain text.\nAnd more.\nAnd more.\n", "n.md"),
                                 declared=["Host"])
        self.assertEqual(named[0], {"speaker": "Host", "text": "One line only."})
        front = kit.parse_script(self.script("---\nspeakers: 主持, 嘉宾\n---\n主持：开场。\n正文一。\n正文二。\n正文三。\n", "f.md"))
        self.assertEqual(front[0], {"speaker": "主持", "text": "开场。"})

    def test_pauses_and_cues_are_read_from_the_script(self):
        kit = load_kit()
        items = kit.parse_script(self.script("One.\n\nTwo.\n[pause 8]\n[停顿 2.5]\n<!-- pause 3 -->\n[at 05:00]\nThree.\n"),
                                 gap=0.4)
        self.assertEqual(items, [{"speaker": None, "text": "One."}, {"pause": 0.4}, {"speaker": None, "text": "Two."},
                                 {"pause": 8.0}, {"pause": 2.5}, {"pause": 3.0}, {"at": 300.0},
                                 {"speaker": None, "text": "Three."}])
        data = self.script(json.dumps([{"text": "Breathe in."}, {"pause": 4}, {"speaker": "B", "text": "Out."}]), "s.json")
        self.assertEqual(kit.parse_script(data)[1], {"pause": 4.0})

    def test_estimate_needs_no_engine(self):
        path = self.script("慢慢吸气。\n[pause 10]\n慢慢呼气。\n")
        result = self.kit("tts", "--in", path, "--out", self.tmp / "calm.mp3", "--estimate",
                          env={"ANYAPP_TTS_BACKENDS": "none"})
        self.assertTrue(result["estimate"])
        self.assertEqual(result["pauses"], {"count": 1, "seconds": 10.0})
        self.assertGreater(result["seconds"], 10)
        self.assertFalse((self.tmp / "calm.mp3").exists())
        slow = self.kit("tts", "--in", path, "--out", self.tmp / "calm.mp3", "--estimate", "--rate", "0.5")
        self.assertGreater(slow["seconds"], result["seconds"])

    def test_text_fallback_keeps_pauses_and_guesses_length(self):
        path = self.script("Easy pace.\n[pause 30]\n[at 02:00]\nPick it up.\n")
        result = self.kit("tts", "--in", path, "--out", self.tmp / "run.mp3", env={"ANYAPP_TTS_BACKENDS": "none"})
        text = Path(result["out"]).read_text(encoding="utf-8")
        self.assertIn("[pause 30]", text)
        self.assertIn("[at 02:00]", text)
        self.assertGreaterEqual(result["estimated_seconds"], 120)

    def test_language_is_not_guessed_wrong_in_silence(self):
        path = self.script("La cuenta, por favor. ¿Dónde está el baño?\n")
        guessed = self.kit("tts", "--in", path, "--out", self.tmp / "es.mp3", env={"ANYAPP_TTS_BACKENDS": "none"})
        self.assertEqual(guessed["lang"], "en")
        self.assertIn("--lang", guessed["warnings"][0])
        told = self.kit("tts", "--in", path, "--out", self.tmp / "es.mp3", "--lang", "es",
                        env={"ANYAPP_TTS_BACKENDS": "none"})
        self.assertEqual(told["lang"], "es")
        self.assertNotIn("warnings", told)
        kit = load_kit()
        self.assertTrue(kit.can_speak("edge-tts", "es") and kit.can_speak("piper", "es"))
        self.assertFalse(kit.can_speak("sherpa-onnx", "es"))

    def test_a_one_voice_model_is_wrapped_not_broken(self):
        kit = load_kit()

        class Clip:
            samples, sample_rate = [0.0] * 800, 8000

        class OneVoice:
            num_speakers = 1

            def generate(self, text, sid, speed):
                self.asked = sid
                return Clip()

        engine = OneVoice()
        kit._SHERPA["tts"] = engine
        try:
            args = type("Args", (), {"rate": 1.0})()
            made = kit.synth_sherpa("hello", 1, "en", self.tmp / "b", args)
            self.assertEqual(engine.asked, 0)
            self.assertTrue(made.is_file())
            self.assertEqual(kit._SHERPA.get("short_of_voices"), 1)
        finally:
            kit._SHERPA.clear()

    def test_silence_matches_the_voice_it_joins(self):
        kit = load_kit()
        voice = self.tmp / "voice.wav"
        with wave.open(str(voice), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(16000)
            wav.writeframes(b"\x01\x00" * 16000)
        quiet = kit.make_silence(2.5, voice, self.tmp / "gap")
        self.assertEqual(kit.media_seconds(quiet), 2.5)
        os.environ["ANYAPP_NO_FFMPEG"] = "1"
        self.addCleanup(os.environ.pop, "ANYAPP_NO_FFMPEG", None)
        joined = kit.join_audio([voice, quiet, voice], self.tmp / "all.wav")
        self.assertEqual(kit.media_seconds(joined), 4.5)

    def test_formats_show_a_working_example_for_each_renderer(self):
        formats = self.kit("formats")
        self.assertEqual(set(formats), {"tts", "page", "deck", "ics", "cards", "video", "cut", "compare", "feed"})
        self.assertEqual(list(self.kit("formats", "ics")), ["ics"])
        self.assertIn("error", self.fails(KIT, "formats", "teleport"))
        tts = self.kit("tts", "--in", self.script(formats["tts"]["example"]), "--out", self.tmp / "a.mp3", "--estimate")
        self.assertEqual((tts["segments"], tts["speakers"], tts["pauses"]["count"]), (2, [], 1))
        page = self.kit("page", "--in", self.script(formats["page"]["example"], "p.md"), "--out", self.tmp / "p.html")
        self.assertEqual((page["cards"], page["checklist"]), (1, 1))
        deck = self.script(json.dumps(formats["deck"]["example"]), "d.json")
        self.assertEqual(self.kit("deck", "--in", deck, "--out", self.tmp / "d")["cards"], 1)
        ics = self.script(json.dumps(formats["ics"]["example"]), "e.json")
        self.assertEqual(self.kit("ics", "--in", ics, "--out", self.tmp / "e.ics")["events"], 1)
        feed = self.script(json.dumps(formats["feed"]["example"], ensure_ascii=False), "f.json")
        self.assertEqual(self.kit("feed", "--in", feed, "--out", self.tmp / "feed.xml")["items"], 1)
        cut = self.script(formats["cut"]["example"], "cutlist.csv")
        for name in ("title.png", "clips/IMG_0412.mov", "clips/IMG_0415.mov"):
            (self.tmp / name).parent.mkdir(exist_ok=True)
            (self.tmp / name).write_bytes(b"stand-in")
        checked = self.kit("cut", "--in", cut, "--check", env={"ANYAPP_NO_FFMPEG": "1"})
        self.assertEqual((checked["ok"], checked["planned_seconds"]), (True, 14.0))
        example = formats["compare"]
        same = self.kit("compare", "--source", self.script(example["example"], "zh.md"),
                        "--result", self.script(example["result"], "en.md"),
                        "--terms", self.script(example["terms"], "glossary.md"), "--structure")
        self.assertEqual((same["ok"], same["numbers"]["source"], same["terms"]), (True, 5, []))

    @unittest.skipUnless(has_pillow(), "Pillow is not installed")
    def test_photos_are_ordered_by_day_with_soft_and_look_alike_shots_marked(self):
        import random
        from PIL import Image, ImageDraw, ImageFilter
        shots = self.tmp / "shots"
        shots.mkdir()

        def shot(name, seed, when, blur=0):
            rand = random.Random(seed)
            image = Image.new("RGB", (320, 240), (rand.randrange(256), rand.randrange(256), rand.randrange(256)))
            draw = ImageDraw.Draw(image)
            for _ in range(30):
                x, y = rand.randrange(320), rand.randrange(240)
                draw.rectangle([x, y, x + rand.randrange(10, 80), y + rand.randrange(10, 60)],
                               fill=(rand.randrange(256), rand.randrange(256), rand.randrange(256)))
            if blur:
                image = image.filter(ImageFilter.GaussianBlur(blur))
            exif = Image.Exif()
            exif[306] = when
            image.save(shots / name, exif=exif, quality=90)

        shot("d.jpg", 4, "2026:10:02 09:10:00")
        shot("a.jpg", 1, "2026:10:01 10:00:00")
        shot("b.jpg", 1, "2026:10:01 10:00:20")                  # the same picture, twenty seconds later
        shot("c.jpg", 3, "2026:10:01 15:30:00", blur=5)
        shot("e.jpg", 5, "2026:10:02 18:45:00")
        (shots / "notes.txt").write_text("not a photo", encoding="utf-8")
        out = self.kit("photos", "--images", shots, "--out", self.tmp / "photos.json")
        self.assertEqual((out["photos"], out["soft"], out["look_alike"], out["from_file_time"]), (5, 1, 1, 0))
        self.assertEqual([(day["date"], day["count"]) for day in out["days"]], [("2026-10-01", 3), ("2026-10-02", 2)])
        first = out["days"][0]["photos"]
        self.assertEqual([Path(p["file"]).name for p in first], ["a.jpg", "b.jpg", "c.jpg"])
        self.assertEqual(Path(first[1]["like"]).name, "a.jpg")
        self.assertTrue(first[2]["soft"])
        self.assertNotIn("like", first[0])
        self.assertEqual(json.loads((self.tmp / "photos.json").read_text(encoding="utf-8"))["photos"], 5)
        far = self.kit("photos", "--images", shots / "a.jpg", shots / "b.jpg", "--within", "5")
        self.assertEqual(far["look_alike"], 0)
        bare = self.kit("photos", "--images", shots, env={"ANYAPP_NO_PILLOW": "1"})
        self.assertTrue(bare["degraded"])
        self.assertEqual((bare["photos"], bare["from_file_time"]), (5, 5))

    @unittest.skipUnless(has_pillow(), "Pillow is not installed")
    def test_pdf_joins_page_images_in_the_order_given(self):
        from PIL import Image
        for name, size in (("p1.png", (900, 1200)), ("p2.jpg", (3000, 4000)), ("p3.png", (800, 600))):
            Image.new("RGB", size, "white").save(self.tmp / name)
        out = self.kit("pdf", "--images", self.tmp / "p1.png", self.tmp / "p2.jpg", self.tmp / "p3.png",
                       "--out", self.tmp / "scan.pdf")
        self.assertEqual(out["pages"], 3)
        data = Path(out["out"]).read_bytes()
        self.assertTrue(data.startswith(b"%PDF"))
        self.assertEqual(len(re.findall(rb"/Type\s*/Page\b", data)), 3)
        bare = self.kit("pdf", "--images", self.tmp / "p1.png", "--out", self.tmp / "no.pdf",
                        env={"ANYAPP_NO_PILLOW": "1"})
        self.assertTrue(bare["degraded"])
        self.assertFalse((self.tmp / "no.pdf").exists())
        self.assertIn("missing.png", self.fails(KIT, "pdf", "--images", self.tmp / "missing.png",
                                                "--out", self.tmp / "x.pdf")["error"])

    def test_timecheck_holds_a_watch_plan_to_its_transcript(self):
        transcript = self.script("1\n00:00:00,000 --> 00:01:30,000\nIntro\n\n2\n00:01:30,000 --> 00:04:10,000\n"
                                 "Why tides happen\n\n3\n00:04:10,000 --> 00:07:45,000\nThe moon\n\n"
                                 "4\n00:07:45,000 --> 00:10:20,000\nThe sun\n\n5\n00:10:20,000 --> 00:14:00,000\n"
                                 "Spring tides\n", "transcript.srt")
        plan = self.script("# Plan\n\n- 1:30-4:10 why\n- 4:10 – 7:45 the moon\n- 10:20-14:00 spring tides\n\n"
                           "- The moon pulls the water (4:30).\n\nQ: What pulls most?\nA: The moon (5:00).\n"
                           "Q: When are spring tides?\nA: At new and full moon (12:10).\n", "plan.md")
        good = self.kit("timecheck", "--transcript", transcript, "--plan", plan, "--target", "10", "--questions", "2")
        self.assertTrue(good["ok"], good["problems"])
        self.assertEqual((good["total"], good["timestamps"], good["questions"], len(good["cuts"])),
                         ("9:55", 3, 2, 3))
        bad = self.script("- 4:10-7:45 the moon\n- 1:30-4:20 why\n- 13:00-15:30 too far\n- 9:02-9:40 mid-line\n\n"
                          "Q: One?\nA: Yes (8:00).\n", "bad.md")
        out = self.kit("timecheck", "--transcript", transcript, "--plan", bad, "--target", "20", "--questions", "2")
        self.assertFalse(out["ok"])
        text = "\n".join(out["problems"])
        for expected in ("4:20", "15:30 is after the transcript ends", "9:02", "line 2 (1:30-4:20) starts before",
                         "not 20 minutes", "answer 8:00", "1 questions"):
            self.assertIn(expected, text)
        self.assertIn("no time ranges", "\n".join(self.kit("timecheck", "--transcript", transcript, "--plan",
                                                         self.script("Just notes at 1:00.\n", "n.md"))["problems"]))

    def test_costs_multiplies_adds_and_checks_the_budget(self):
        costs = self.tmp / "costs.json"
        costs.write_text(json.dumps({"people": 3, "budget": 5000, "currency": "¥", "items": [
            {"item": "迪士尼门票", "amount": 599, "per": "person", "seen": "2026-12-15"},
            {"item": "酒店两晚", "amount": 680, "qty": 2, "seen": "2026-12-15"},
            {"item": "高铁往返", "amount": 146, "qty": 2, "per": "person", "seen": "2026-12-14"},
            {"item": "晚饭", "amount": 120, "per": "person", "qty": 2, "seen": "2026-12-14"},
            {"item": "打车", "amount": "80"}]}, ensure_ascii=False), encoding="utf-8")
        out = self.kit("costs", "--in", costs, "--out", self.tmp / "card.md")
        self.assertEqual((out["total"], out["per_person"], out["ok"]), (4833.0, 1611.0, True))
        self.assertEqual(out["undated"], ["打车"])
        card = (self.tmp / "card.md").read_text(encoding="utf-8").splitlines()
        self.assertEqual(card[0], "# 费用合计")
        self.assertEqual(card[1:], ["- 迪士尼门票 ¥1,797", "- 酒店两晚 ¥1,360", "- 高铁往返 ¥876",
                                    "- 其他 2 项 ¥800", "合计 ¥4,833，每人 ¥1,611"])
        tight = self.kit("costs", "--in", costs, "--budget", "3000", "--budget-per-person", "1500")
        self.assertEqual([p["problem"] for p in tight["problems"]], ["over_budget", "over_budget_per_person"])
        self.assertEqual(tight["problems"][0]["over_by"], 1833.0)
        mixed = self.tmp / "mixed.json"
        mixed.write_text(json.dumps([{"item": "Hotel", "amount": 200, "currency": "USD", "seen": "2026-12-01"},
                                     {"item": "Museum", "amount": 25, "currency": "EUR", "seen": "2026-12-01"},
                                     {"item": "Dinner", "amount": "ask"}]), encoding="utf-8")
        bad = self.kit("costs", "--in", mixed)
        self.assertFalse(bad["ok"])
        self.assertEqual([p["problem"] for p in bad["problems"]], ["unpriced", "mixed_currencies"])
        self.assertNotIn("total", bad)
        alone = self.tmp / "alone.json"
        alone.write_text(json.dumps([{"item": "Hotel", "amount": 1200.5, "currency": "USD", "seen": "2026-12-01"}]),
                         encoding="utf-8")
        self.assertEqual(self.kit("costs", "--in", alone)["card"], "# Cost\n- Hotel 1,200.5 USD\nTotal 1,200.5 USD\n")

    def test_weather_turns_the_forecast_into_decisions_and_refuses_a_stale_one(self):
        forecast = self.tmp / "forecast.json"
        forecast.write_text(json.dumps({
            "source": "北京市气象台", "issued": "2026-12-16T05:00+08:00",
            "places": {"home": [{"time": "2026-12-16T08:00", "temp": 3, "feels": -1, "rain_pct": 10, "wind": 4,
                                 "aqi": 62},
                                {"time": "2026-12-16T18:00", "temp": 2, "feels": -3, "rain_pct": 55, "wind": 3}],
                       "park": [{"time": "2026-12-16T15:00", "temp": 5, "feels": 2, "rain_pct": 70, "rain_mm": 6,
                                 "wind": 6, "aqi": 160}]},
            "warnings": [{"place": "home", "kind": "大风", "level": "蓝色", "issuer": "北京市气象台",
                          "from": "2026-12-16T17:00+08:00", "until": "2026-12-16T23:00+08:00"}]},
            ensure_ascii=False), encoding="utf-8")
        points = self.tmp / "points.json"
        points.write_text(json.dumps({"profile": {"rain_gear_above_percent": 40}, "points": [
            {"name": "骑车上班", "place": "home", "start": "2026-12-16T08:10", "end": "2026-12-16T08:50",
             "kind": "commute"},
            {"name": "公园跑步", "place": "park", "start": "2026-12-16T15:00", "end": "2026-12-16T16:00",
             "kind": "plan"},
            {"name": "骑车回家", "place": "home", "start": "2026-12-16T18:00", "kind": "commute"},
            {"name": "周六爬香山", "place": "hills", "start": "2026-12-19T08:00", "kind": "plan"}]},
            ensure_ascii=False), encoding="utf-8")
        out = self.kit("weather", "--forecast", forecast, "--points", points, "--now", "2026-12-16T06:45",
                       "--out", self.tmp / "brief.txt")
        self.assertTrue(out["ok"])
        self.assertEqual(out["age_hours"], 1.8)
        ride, run, home, hike = out["decisions"]
        self.assertEqual((ride["decision"], ride["wear"], ride["rain_gear"]), ("go", "羽绒服、手套和帽子，要防风", False))
        self.assertEqual((run["decision"], run["because"]), ("reconsider", ["rain", "wind", "air"]))
        self.assertEqual((home["decision"], home["rain_gear"], home["warnings"][0]["issuer"]),
                         ("move_or_cancel", True, "北京市气象台"))
        self.assertEqual((hike["decision"], hike["recheck"]), ("holds_for_now", "2026-12-17"))
        brief = (self.tmp / "brief.txt").read_text(encoding="utf-8").splitlines()
        self.assertEqual(brief[0], "预警：北京市气象台发布蓝色大风预警，17:00–23:00。")
        self.assertEqual(brief[1], "骑车上班（08:10）：3°C，体感 -1，风 4 级，降水概率 10%，空气质量指数 62。"
                                   "穿羽绒服、手套和帽子，要防风。不用带雨具。")
        self.assertEqual(brief[4], "周六爬香山（12-19 08:00）：暂时照常，2026-12-17 再看一次。")
        self.assertEqual(brief[-1], "来源：北京市气象台，2026-12-16 05:00 发布。")
        stale = self.kit("weather", "--forecast", forecast, "--points", points, "--now", "2026-12-16T19:30",
                         "--out", self.tmp / "late.txt")
        self.assertFalse(stale["ok"])
        self.assertEqual(stale["problems"], [{"problem": "stale_forecast", "age_hours": 14.5, "max_hours": 12}])
        self.assertFalse((self.tmp / "late.txt").exists())
        thin = self.tmp / "thin.json"
        thin.write_text(json.dumps({"issued": "2026-12-16T05:00", "wind_unit": "km/h", "places": {"home": [
            {"time": "2026-12-16T08:00", "temp": 12, "feels": 11, "rain_pct": 45, "wind": 20}]},
            "warnings": [{"kind": "heat", "level": "yellow"}]}), encoding="utf-8")
        english = self.tmp / "english.json"
        english.write_text(json.dumps([{"name": "Bike to work", "place": "home", "start": "2026-12-16T08:10"},
                                       {"name": "School run", "place": "school", "start": "2026-12-16T15:30"}]),
                           encoding="utf-8")
        loose = self.kit("weather", "--forecast", thin, "--points", english, "--now", "2026-12-16T06:45",
                         "--feels-cold")
        self.assertEqual([p["problem"] for p in loose["problems"]], ["no_source", "warning_without_issuer",
                                                                     "no_forecast"])
        self.assertEqual(loose["thresholds"]["wind_limit"], 39)
        self.assertEqual(loose["decisions"][0]["wear"], "a warm jacket")
        self.assertIn("Take rain gear.", loose["brief"])

    def test_paper_checks_sources_ages_and_repeats_and_writes_the_paper(self):
        stories = self.tmp / "stories.json"
        stories.write_text(json.dumps({"title": "12 月 16 日早报", "unconfirmed": ["网传某银行裁员 30%，没有一手来源。"],
                                       "stories": [
            {"headline": "央行下调存款准备金率 0.25 个百分点", "what": "人民银行宣布 12 月 20 日起降准。",
             "why": "你的房贷是浮动利率。",
             "sources": [{"outlet": "新华社", "time": "2026-12-15T18:02+08:00", "url": "https://example.cn/a"},
                         {"outlet": "财新", "time": "2026-12-15T18:30+08:00", "url": "https://example.cn/b"}]},
            {"headline": "史上最强寒潮来袭？", "sources": [{"outlet": "中国天气网", "time": "2026-12-15T21:00+08:00"}]},
            {"headline": "苹果发布 iOS 27.2 更新", "sources": [{"outlet": "The Verge", "time": "2026-12-13T09:00+08:00"}]},
            {"headline": "央行下调存款准备金率0.25个百分点",
             "sources": [{"outlet": "新华社", "time": "2026-12-15T18:02+08:00", "url": "https://example.cn/a"}]},
            {"headline": "深圳地铁 16 号线二期开通", "update": True,
             "sources": [{"outlet": "深圳特区报", "time": "2026-12-14T08:00+08:00"}]},
            {"headline": "无来源的一条", "sources": [{"outlet": "某网站"}]}]}, ensure_ascii=False),
            encoding="utf-8")
        recent = self.script("- 苹果发布 iOS 27.2 更新\n- 深圳地铁 16 号线二期下月开通\n", "recent.txt")
        out = self.kit("paper", "--in", stories, "--now", "2026-12-16T07:00+08:00", "--max", "5", "--recent", recent,
                       "--need-unconfirmed", "--out", self.tmp / "paper.md")
        self.assertFalse(out["ok"])
        self.assertEqual([(p["problem"], p.get("story", p.get("stories"))) for p in out["problems"]], [
            ("too_many_stories", 6), ("old_story", 3), ("repeats_recent", 3), ("same_report_twice", [1, 4]),
            ("duplicate_story", [1, 4]), ("source_without_time", 6)])
        self.assertEqual(out["single_source"], [2, 3, 4, 5, 6])
        self.assertEqual(out["stories"][0]["age_hours"], 12.5)
        self.assertEqual(out["review_headlines"], [{"story": 2, "headline": "史上最强寒潮来袭？", "words": ["史上", "最", "？"]}])
        paper = (self.tmp / "paper.md").read_text(encoding="utf-8")
        self.assertIn("**和你的关系：** 你的房贷是浮动利率。", paper)
        self.assertIn("来源：[新华社 2026-12-15 18:02](https://example.cn/a)；[财新 2026-12-15 18:30](https://example.cn/b)\n",
                      paper)
        self.assertIn("## 深圳地铁 16 号线二期开通（后续）", paper)
        self.assertIn("来源：中国天气网 2026-12-15 21:00（单一来源）", paper)
        self.assertTrue(paper.rstrip().endswith("## 没能确认的\n\n- 网传某银行裁员 30%，没有一手来源。"))
        plain = self.tmp / "plain.json"
        plain.write_text(json.dumps([{"headline": "City council passes the 2027 budget", "sources": [
            {"outlet": "Local Paper", "time": "2026-12-15T20:00"}, {"outlet": "City Hall", "time": "2026-12-15T19:00"}]}]),
            encoding="utf-8")
        calm = self.kit("paper", "--in", plain, "--now", "2026-12-16T07:00", "--need-unconfirmed")
        self.assertEqual([p["problem"] for p in calm["problems"]], ["no_unconfirmed_list"])
        self.assertEqual(calm["single_source"], [])
        self.assertIn("Sources: Local Paper 2026-12-15 20:00; City Hall 2026-12-15 19:00", calm["markdown"])
        self.assertIn("note", self.kit("paper", "--in", plain))

    def test_roundtable_checks_positions_sources_and_disputes_and_writes_the_answer(self):
        def position(name, holder, claim, text, url, weakest, opened=True):
            return {"name": name, "holders": [holder] if holder else [], "claim": claim, "weakest": weakest,
                    "evidence": [{"text": text, "source": {"title": name + "的来源", "url": url, "opened": opened}}]}
        answer = {"question": "三十岁转行做程序员还来得及吗？", "kind": "预测",
                  "short": "能不能转成，主要看能否在一年内拿出作品。招聘市场对新人比五年前紧。分歧在 AI 工具会让入门岗位变多还是变少。",
                  "positions": [
                      position("看作品", "一线招聘经理", "年龄不是门槛，作品集才是。", "三十岁以上学员的就业率和年轻学员相差不大。",
                               "https://example.org/a", "样本可能只统计了成功的人。"),
                      position("岗位在收缩", "劳动经济学研究者", "新人岗位招聘量下降。", "初级岗位发布量比高峰期少了约三成。",
                               "https://example.org/b", "发布量不等于录用人数。"),
                      position("换个方向", "做行业软件的工程师", "用原行业经验做行业软件。", "懂业务的开发者更容易被录用。",
                               "https://example.org/c", "依赖原行业有软件需求。")],
                  "disputes": [{"about": "AI 会让初级岗位变多还是变少", "between": ["看作品", "岗位在收缩"], "kind": "预测"},
                               {"about": "发布量能不能代表录用", "between": ["岗位在收缩", "看作品"], "kind": "fact"}],
                  "would_change": ["初级岗位录用数据连续两个季度回升"]}
        good = self.tmp / "good.json"
        good.write_text(json.dumps(answer, ensure_ascii=False), encoding="utf-8")
        out = self.kit("roundtable", "--in", good, "--out", self.tmp / "answer.md")
        self.assertTrue(out["ok"], out["problems"])
        self.assertEqual(out["dispute_kinds"], {"fact": 1, "forecast": 1, "values": 0})
        self.assertEqual(out["sources_opened"], 3)
        text = (self.tmp / "answer.md").read_text(encoding="utf-8")
        self.assertIn("这是一个预测问题。", text)
        self.assertIn("**谁在主张：**劳动经济学研究者", text)
        self.assertIn("- 初级岗位发布量比高峰期少了约三成。（[岗位在收缩的来源](https://example.org/b)）", text)
        self.assertIn("| 发布量能不能代表录用 | 岗位在收缩、看作品 | 事实 |", text)
        self.assertIn("## 什么情况下答案会变\n\n- 初级岗位录用数据连续两个季度回升", text)
        answer["short"] += "第四句。"
        answer["positions"][1]["evidence"][0]["source"]["opened"] = False
        answer["positions"][2] = position("换个方向", "", "用原行业经验做行业软件。", "懂业务的开发者更容易被录用。",
                                          "https://example.org/c", "")
        answer["disputes"][0]["kind"] = ""
        answer["disputes"][1]["between"] = ["岗位在收缩", "没人提过的立场"]
        answer["would_change"] = []
        answer["recommendation"] = "显然应该转。"
        bad = self.tmp / "bad.json"
        bad.write_text(json.dumps(answer, ensure_ascii=False), encoding="utf-8")
        out = self.kit("roundtable", "--in", bad)
        self.assertFalse(out["ok"])
        self.assertEqual([p["problem"] for p in out["problems"]], [
            "short_version_too_long", "source_not_opened", "position_without_opened_source",
            "position_without_holder", "position_without_weakest_point", "dispute_without_kind",
            "dispute_names_unknown_position", "nothing_would_change_it", "recommendation_not_asked_for"])
        self.assertEqual(out["review"][0]["words"], ["显然"])
        self.assertEqual([p["problem"] for p in self.kit("roundtable", "--in", bad, "--recommend")["problems"]][-1],
                         "nothing_would_change_it")
        plain = self.tmp / "plain.json"
        plain.write_text(json.dumps({
            "question": "Should cities ban cars from the center?", "kind": "values",
            "short": "It turns on how much weight you give access against quiet streets.",
            "positions": [
                {"name": "Ban them", "holders": ["urbanists"], "claim": "Streets are for people.",
                 "evidence": ["Pedestrian zones in several European cities kept their shops busy, footfall rose and "
                              "noise and accidents fell in the years after the change, by most published counts."],
                 "weakest": "Delivery and disabled access get harder."},
                {"name": "Charge them", "holders": ["transport economists"], "claim": "Price the road.",
                 "evidence": ["Congestion charges cut traffic."], "weakest": "Hits poorer drivers."},
                {"name": "Leave them", "holders": ["shop owners"], "claim": "Customers drive.",
                 "evidence": ["Some shops lost trade."], "weakest": "Counts are anecdotal."}],
            "disputes": [{"about": "who the street is for", "between": ["Ban them", "Leave them"], "kind": "values"}],
            "would_change": ["A study of shop takings before and after"],
            "recommendation": "Try a charge first.", "own_view": "I lean toward charging."}), encoding="utf-8")
        calm = self.kit("roundtable", "--in", plain, "--no-web", "--recommend", "--max-words", "60")
        self.assertEqual([p["problem"] for p in calm["problems"]], ["too_long"])
        self.assertEqual(calm["review"][0]["names"], ["Charge them", "Leave them"])
        self.assertIn("*No sources were checked for this answer", calm["markdown"])
        self.assertIn("| who the street is for | Ban them, Leave them | values |", calm["markdown"])
        self.assertIn("## My own view (not one of the positions above)\n\nI lean toward charging.", calm["markdown"])

    def test_shopping_adds_up_ingredients_across_recipes(self):
        eggs = self.script("# 番茄炒蛋\n\n## 用料\n- 鸡蛋 3 个\n- 番茄两个\n- 猪肉 2 两\n- 盐 适量\n\n## 步骤\n1. 打蛋 2 分钟\n",
                           "tomato-eggs.md")
        pancakes = self.script("# Pancakes\n\n## Ingredients\n- 200 g flour\n- 2 eggs\n- 300 ml milk\n"
                               "- 1 1/2 tbsp sugar\n- pinch of salt\n- 3 tomatoes, sliced\n\n## Steps\n"
                               "1. Rest for 10 minutes.\n", "pancakes.md")
        bread = self.script("# Bread\n\n- 0.5 kg flour\n- 1 tsp peanut oil\n- 350ml milk\n- 1 tomato\n"
                            "- 2 tbsp butter\n- 30 g butter\n- 200 g 猪肉\n", "bread.md")
        home = self.script("egg\n", "pantry.txt")
        avoid = self.script("peanut\n", "avoid.txt")
        out = self.kit("shopping", "--recipes", eggs, pancakes, bread, "--home", home, "--avoid", avoid,
                       "--out", self.tmp / "list.md")
        items = {(e["name"], e.get("unit")): e for e in out["items"]}
        self.assertEqual(items[("flour", "g")]["amount"], 700)
        self.assertEqual(items[("flour", "g")]["dishes"], ["pancakes", "bread"])
        self.assertEqual(items[("milk", "ml")]["amount"], 650)
        self.assertEqual(items[("sugar", "tbsp")]["amount"], 1.5)
        self.assertEqual(items[("tomatoes", None)]["amount"], 4)             # "3 tomatoes" and "1 tomato"
        self.assertEqual(items[("番茄", "个")]["amount"], 2)
        self.assertEqual(items[("猪肉", "g")]["amount"], 300)                 # 2 两 and 200 g
        self.assertTrue(items[("salt", None)]["to_taste"])
        self.assertTrue(items[("eggs", None)]["at_home"])
        self.assertTrue(items[("butter", "tbsp")]["mixed_units"])
        self.assertFalse(out["ok"])
        self.assertEqual(out["avoid"], [{"word": "peanut", "dish": "bread", "times": 1}])
        lines = (self.tmp / "list.md").read_text(encoding="utf-8").splitlines()
        self.assertIn("- [ ] flour 700 g · pancakes, bread", lines)
        self.assertTrue(lines[-1].startswith("- [x] eggs 2 (at home)"))
        big = self.script("## Ingredients\n- 800 g flour\n- 2 kg flour\n- ??\n", "big.md")
        more = self.kit("shopping", "--recipes", big)
        self.assertEqual((more["items"][0]["amount"], more["items"][0]["unit"]), (2.8, "kg"))
        self.assertEqual(len(more["unparsed"]), 1)

    def test_compare_finds_changed_numbers_avoided_words_and_dropped_terms(self):
        source = self.script("# Offer\n\nWe ship on 05/03. The fee is 1,250.50 dollars for 3 seats, up 12% on 2025.\n\n"
                             "The product manager signs, and the product manager pays.\n", "draft.md")
        result = self.script("# Offer\n\nWe ship on 5 March. The fee is $1250.5 for three seats, up 15% on 2025, "
                             "and we leveraged 2 teams. The product manager signs and the PM pays.\n", "edited.md")
        avoid = self.script("- leverage\n- synergy\n", "avoid.txt")
        terms = self.script("# Terms\n\nproduct manager = product manager (never PM)\nfee -> fee\n", "glossary.md")
        out = self.kit("compare", "--source", source, "--result", result, "--avoid", avoid, "--terms", terms,
                       "--structure", "--no-longer")
        self.assertFalse(out["ok"])
        self.assertEqual([row["value"] for row in out["numbers"]["missing"]], ["3", "12"])
        self.assertEqual([row["value"] for row in out["numbers"]["added"]], ["15", "2"])
        self.assertIn("up 12%", out["numbers"]["missing"][1]["near"])
        self.assertEqual(out["avoid"], [{"word": "leverage", "times": 1}])
        self.assertEqual(out["terms"], [{"term": "product manager", "agreed": "product manager",
                                         "in_source": 2, "in_result": 1}])
        self.assertEqual((out["paragraphs"], out["headings"]),
                         ({"source": 3, "result": 2}, {"source": 1, "result": 1}))
        self.assertEqual(len(out["problems"]), 6)
        self.assertIn("longer than the source", out["problems"][3])
        shorter = self.kit("compare", "--source", result, "--result", source, "--no-longer")
        self.assertNotIn("longer than the source", " ".join(shorter["problems"]))
        same = self.kit("compare", "--source", source, "--result", source, "--avoid", avoid, "--terms", terms,
                        "--structure", "--no-longer")
        self.assertEqual((same["ok"], same["problems"]), (True, []))
        self.assertIn("no file", self.fails(KIT, "compare", "--source", self.tmp / "none.md", "--result", result)["error"])


class KitPages(Base):
    def test_markdown_tables_lists_and_links(self):
        source = self.tmp / "week.md"
        source.write_text("# Week 3\n\nOpening with **bold**, *soft*, `code` and a [link](https://example.org/a?b=1).\n"
                          "Second line, see https://example.org/plan.\n\n## Sessions\n1. Tuesday easy\n2. Thursday hard\n\n"
                          "| Day | Minutes |\n|---|---|\n| Tue | 30 |\n| Thu | 45 |\n\n- loose <b>item</b>\n"
                          "- [bad](javascript:alert(1))\n", encoding="utf-8")
        result = self.kit("page", "--in", source, "--out", self.tmp / "week.html")
        page = parse_html(result["out"])
        self.assertEqual((page.count("ol"), page.count("table"), page.count("th"), page.count("td")), (1, 1, 2, 4))
        self.assertEqual((page.count("strong"), page.count("em"), page.count("code"), page.count("b")), (1, 1, 1, 0))
        links = [a["href"] for t, a in page.tags if t == "a"]
        self.assertEqual(links, ["https://example.org/a?b=1", "https://example.org/plan"])
        self.assertIn("[bad](javascript:alert(1))", "".join(page.text))

    def test_audio_is_linked_from_where_the_page_sits(self):
        site = self.tmp / "site"
        (site / "audio").mkdir(parents=True)
        (site / "audio" / "ep1.mp3").write_bytes(b"ID3" + b"\x00" * 64)
        (self.tmp / "elsewhere.mp3").write_bytes(b"ID3")
        source = self.tmp / "p.md"
        source.write_text("# Ep 1\n\nNotes.\n", encoding="utf-8")
        near = self.kit("page", "--in", source, "--out", site / "index.html", "--audio", site / "audio" / "ep1.mp3")
        self.assertEqual(near["audio"], "audio/ep1.mp3")
        self.assertNotIn("warnings", near)
        self.assertEqual(dict(parse_html(near["out"]).tags)["audio"]["src"], "audio/ep1.mp3")
        far = self.kit("page", "--in", source, "--out", site / "index.html", "--audio", self.tmp / "elsewhere.mp3")
        self.assertEqual(far["audio"], "../elsewhere.mp3")
        self.assertIn("--embed-audio", far["warnings"][0])
        one = self.kit("page", "--in", source, "--out", site / "one.html", "--audio",
                       site / "audio" / "ep1.mp3", "--embed-audio")
        self.assertEqual(one["audio"], "embedded")
        self.assertTrue(dict(parse_html(one["out"]).tags)["audio"]["src"].startswith("data:audio/mpeg;base64,"))
        self.assertIn("error", self.fails(KIT, "page", "--in", source, "--out", site / "x.html",
                                          "--audio", site / "missing.mp3", "--embed-audio"))

    def test_deck_from_the_engine_cards_with_examples(self):
        source = self.tmp / "cards.json"
        source.write_text(json.dumps({"cards": [
            {"id": "c1", "front": "la cuenta", "back": "the bill", "tag": "food", "example": "La cuenta, <por> favor.",
             "box": 1, "due": "2026-03-03", "source": "menu photo"},
            {"id": "c2", "front": "el tren", "back": "the train", "tag": "travel"}]}), encoding="utf-8")
        result = self.kit("deck", "--in", source, "--out", self.tmp / "es.tsv", "--title", "Week 1")
        lines = Path(result["tsv"]).read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines[1], "#html:true")
        self.assertEqual(lines[3].split("\t"), ["la cuenta", "the bill<br><i>La cuenta, &lt;por&gt; favor.</i>", "food"])
        sheet = parse_html(result["sheet"])
        self.assertEqual((sheet.count("tr"), sheet.count("i"), sheet.count("small")), (2, 1, 1))
        self.assertIn("Week 1", "".join(sheet.text))
        self.assertEqual(self.kit("deck", "--in", source, "--out", self.tmp / "food", "--tag", "food")["cards"], 1)
        self.assertIn("error", self.fails(KIT, "deck", "--in", source, "--out", self.tmp / "none", "--tag", "nope"))
        tsv = self.tmp / "in.tsv"
        tsv.write_text("#separator:tab\nword\tmeaning\ttag\tan example\n", encoding="utf-8")
        self.assertIn("<i>an example</i>", Path(self.kit("deck", "--in", tsv, "--out", self.tmp / "t")["tsv"]).read_text())

    def test_ics_repeat_and_reminder(self):
        source = self.tmp / "events.json"
        source.write_text(json.dumps({"events": [{"title": "Easy run", "start": "2026-03-03T07:00", "minutes": 30,
                                                  "repeat": "weekdays", "alarm_minutes": 15}]}))
        text = Path(self.kit("ics", "--in", source, "--out", self.tmp / "run.ics")["out"]).read_text(encoding="utf-8")
        self.assertIn("RRULE:FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR", text)
        self.assertIn("BEGIN:VALARM\nACTION:DISPLAY\nDESCRIPTION:Easy run\nTRIGGER:-PT15M\nEND:VALARM", text)

    def test_feed_without_an_address_says_so(self):
        source = self.tmp / "feed.json"
        source.write_text(json.dumps({"title": "Mine", "items": [{"title": "One", "file": "ep1.mp3"}]}))
        result = self.kit("feed", "--in", source, "--out", self.tmp / "feed.xml")
        self.assertTrue(result["degraded"])
        self.assertIn("--base-url", result["reason"])
        self.assertNotIn("about:blank", Path(result["out"]).read_text(encoding="utf-8"))
        ET.parse(result["out"])


if __name__ == "__main__":
    unittest.main()
