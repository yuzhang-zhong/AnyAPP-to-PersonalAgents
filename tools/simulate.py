#!/usr/bin/env python3
"""Simulate people using the 30 workflows, through the real runtime, and score the experience.

Each round is one unit (an episode, a session, an album, a review, an answer) for one simulated person.
The agent side is the generated skill's own `app.py`, called in process: `plan` says which confirmation
points to ask and which lessons to follow, `gate` records the person's answer, `back` records a stage
sending work back, `log` and `rate` close the round. Only the person is simulated.

The person model (every number is an assumption, stated here so it can be argued with):

- Taste gates. At each one the agent's proposal is off (the person would change it) with a chance that
  starts at 30 to 55% and falls as the agent reads back what the person changed (`they_changed` in the
  brief), down to a floor. For 70% of person-gate pairs the floor is 2 to 12% (the agent can learn this
  taste); for 30% it is 15 to 40% (a choice that depends on the day, such as which question they mean).
  About once every 60 rounds a person's taste shifts and the chance jumps back up.
- Attention is counted in minutes: 0.5 for a question, 1.5 more if they edit. A consent question costs 0.5.
- Question fatigue. Being asked the same thing again after approving it k times in a row costs 0.1 minute
  more per approval (up to 1 minute more), and the person rubber-stamps it unread with a chance of 5% per
  approval (up to 50%). A rubber-stamped proposal that was off arrives wrong, like an unannounced miss.
- A gate that is skipped while the proposal is off is a miss: the unit arrives wrong. When the agent
  stated its assumption in the delivery, the person catches it 60% of the time and the miss costs 3 minutes;
  otherwise it costs 6.
- Back edges. A stage sends work back with a chance of 8 to 35% per run, cut to 35% of that while a lesson
  for that edge is in the brief. Each send-back delays the unit (counted as 0.4 minutes of waiting); after
  three, the agent delivers as is and the unit is flawed.
- Stars: 4.5, minus 1.8 for a miss, 1 for a flaw, 0.3 per minute of attention past 2, plus noise; 1 to 5.
- People leave: each round 0.3% leave anyway, plus 6% after a miss, 3% after a flaw and 1% per minute of
  attention past 3.

Usage: python3 tools/simulate.py [--rounds 30000] [--policies current,streak3,always] [--jobs 4] [--json OUT]
Separate policies with ";" when a variant has commas: --policies "streak3;adaptive:decay=0.9,max_off=0.12"
"""

import argparse
import contextlib
import importlib.util
import io
import json
import math
import os
import random
import shutil
import sys
import tempfile
import time
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "anyapp-to-personalagents"
CATALOG = SKILL / "catalog"


def load_runtime():
    spec = importlib.util.spec_from_file_location("anyapp_runtime_sim", SKILL / "scripts" / "runtime" / "app.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


APP = load_runtime()
# Scales for the sensitivity check (--miss-cost, --ask-cost): how much worse a wrong unit is than a question.
SCALE = {"miss": 1.0, "ask": 1.0}
PARSER = APP.build_parser()
DEFAULT_GATE = dict(APP.GATE_POLICY)
DEFAULT_LESSON = dict(APP.LESSON_POLICY)

# Policies to compare. "current" is whatever app.py ships; the others are alternatives.
POLICIES = {
    "current": {},
    "streak3": {"gate": {"mode": "streak", "trust_after": 3}, "lesson": {"window": "days", "days": 30, "min": 2},
                "show": False, "report_miss": False},
    "always": {"gate": {"mode": "streak", "trust_after": 10 ** 9}},
    "adaptive-no-spot": {"gate": {"spot_every": 10 ** 9}},
    "adaptive-loose": {"gate": {"max_off": 0.2, "min_answers": 3}},
    "adaptive-strict": {"gate": {"max_off": 0.06, "min_answers": 6}},
    "lesson-days": {"lesson": {"window": "days", "days": 30, "min": 2}},
    "lesson-once": {"lesson": {"min": 1}},
    "lesson-none": {"lesson": {"min": 10 ** 9}},
    "lesson-runs10": {"lesson": {"runs": 10}},
    "lesson-runs60": {"lesson": {"runs": 60, "keep_runs": 60}},
    "lesson-no-keep": {"lesson": {"keep_runs": 30}},
    "lesson-keep60": {"lesson": {"keep_runs": 60}},
    "lesson-keep150": {"lesson": {"keep_runs": 150}},
    "lesson-min3": {"lesson": {"min": 3}},
    "no-show": {"show": False},
    "no-missed": {"report_miss": False},
}


def call(bp, home, day, *argv):
    args = PARSER.parse_args(["--blueprint", str(bp), "--home", str(home), "--date", day.isoformat(),
                              "--seed", "1", *argv])
    return args.fn(APP.Ctx(args), args)


class Person:
    def __init__(self, rng, bp):
        self.rng = rng
        self.gates = {}
        for stage in bp["stages"]:
            gate = stage.get("gate")
            if gate and gate.get("kind", "taste") == "taste":
                start = rng.uniform(0.30, 0.55)
                floor = rng.uniform(0.02, 0.12) if rng.random() < 0.7 else rng.uniform(0.15, 0.40)
                self.gates[stage["id"]] = {"start": start, "floor": floor, "learned": 0, "oks": 0}
        self.backs = {(s["id"], s["back"]["to"]): rng.uniform(0.08, 0.35) for s in bp["stages"] if s.get("back")}
        self.left = False

    def off_chance(self, gid):
        g = self.gates[gid]
        return g["floor"] + (g["start"] - g["floor"]) * math.exp(-0.45 * g["learned"])

    def maybe_shift(self):
        if self.rng.random() < 1 / 60:
            for g in self.gates.values():
                g["learned"] = 0


DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def cadence(bp):
    """Days between runs, from the blueprint's default rhythm. On-demand skills run every 5 days on average."""
    rhythm = bp["rhythm"]
    text = rhythm["default"]["en"] if isinstance(rhythm.get("default"), dict) else str(rhythm.get("default", ""))
    if rhythm["trigger"] != "schedule":
        return None
    if text.startswith("monthly"):
        return 30.0
    if text.startswith("weekdays"):
        return 7 / 5
    if text.startswith("weekly"):
        return 7 / max(1, sum(1 for d in DAYS if d in text.split()))
    return 1.0


def run_person(bp_path, bp, home, rng, rounds, policy, stats):
    person = Person(rng, bp)
    call(bp_path, home, date(2026, 1, 1), "init")
    day = date(2026, 1, 1)
    every = cadence(bp)
    for n in range(rounds):
        if person.left:
            break
        day += timedelta(days=max(1, round(every if every else rng.expovariate(1 / 5))))
        person.maybe_shift()
        with contextlib.redirect_stdout(io.StringIO()):
            brief = call(bp_path, home, day, "plan")
        unit = (brief.get("briefs") or [{}])[0].get("unit_id") or "u{}".format(n)
        lessons = {(l["from"], l["to"]) for l in brief.get("lessons") or []}
        attention = waiting = 0.0
        miss = flaw = False
        asked = skipped = 0
        for g in brief.get("gates") or []:
            gid = g["stage"]
            if g["kind"] == "consent":
                attention += 0.5
                asked += 1
                continue
            off = rng.random() < person.off_chance(gid)
            if g["ask"]:
                asked += 1
                oks = person.gates[gid]["oks"]
                attention += SCALE["ask"] * (0.5 + 0.1 * min(oks, 10))
                if off and rng.random() < min(0.5, 0.05 * oks):
                    off = False                 # approved without reading: the unit arrives wrong
                    miss = True
                    attention += SCALE["miss"] * 6.0
                    stats["misses"] += 1
                    stats["stamped"] += 1
                if off:
                    attention += 1.5
                    person.gates[gid]["oks"] = 0
                    call(bp_path, home, day, "gate", gid, "edit", "--note", "changed at round {}".format(n))
                    person.gates[gid]["learned"] += 1
                else:
                    person.gates[gid]["oks"] += 1
                    call(bp_path, home, day, "gate", gid, "ok")
            else:
                skipped += 1
                if off:
                    shown = policy.get("show", True) and g.get("show", False)
                    caught = shown and rng.random() < 0.6
                    miss = True
                    attention += SCALE["miss"] * (3.0 if caught else 6.0)
                    stats["misses"] += 1
                    person.gates[gid]["oks"] = 0
                    if policy.get("report_miss", True):
                        call(bp_path, home, day, "gate", gid, "missed", "--note", "wrong at round {}".format(n))
                        person.gates[gid]["learned"] += 1
        for (frm, to), p in person.backs.items():
            chance = p * (0.35 if (frm, to) in lessons else 1.0)
            tries = 0
            while rng.random() < chance:
                tries += 1
                if tries > 3:
                    flaw = True
                    break
                waiting += 0.4
                call(bp_path, home, day, "back", frm, to, "--reason", "same problem", "--unit", unit)
            stats["backs"] += min(tries, 3)
            stats["by_app"].setdefault(bp["id"], {"rounds": 0, "asked": 0, "misses": 0, "backs": 0, "cost": 0.0})["backs"] += min(tries, 3)
        call(bp_path, home, day, "log", unit, "--title", "unit {}".format(n))
        stars = 4.5 - 1.8 * miss - 1.0 * flaw - 0.3 * max(0.0, attention - 2) + rng.gauss(0, 0.4)
        stars = int(max(1, min(5, round(stars))))
        call(bp_path, home, day, "rate", unit, str(stars))
        app_row = stats["by_app"].setdefault(bp["id"], {"rounds": 0, "asked": 0, "misses": 0, "backs": 0, "cost": 0.0})
        app_row["rounds"] += 1
        app_row["asked"] += asked
        app_row["misses"] += miss
        app_row["cost"] += attention + waiting
        stats["rounds"] += 1
        stats["asked"] += asked
        stats["skipped"] += skipped
        stats["attention"] += attention
        stats["waiting"] += waiting
        stats["flaws"] += flaw
        stats["stars"] += stars
        stats["late_stars"] += stars if n >= rounds // 2 else 0
        stats["late_rounds"] += 1 if n >= rounds // 2 else 0
        leave = 0.003 + 0.06 * miss + 0.03 * flaw + 0.01 * max(0.0, attention - 3)
        if rng.random() < leave:
            person.left = True
            stats["left"] += 1
    stats["people"] += 1


def policy_for(name):
    """A name from POLICIES, or "adaptive:decay=0.9,max_off=0.12,..." for a variant of the shipped gate policy."""
    if name in POLICIES:
        return POLICIES[name]
    kind, _, spec = name.partition(":")
    if kind != "adaptive":
        raise KeyError(name)
    gate = {"mode": "adaptive"}
    for part in filter(None, spec.split(",")):
        key, _, value = part.partition("=")
        gate[key] = float(value) if "." in value else int(value)
    return {"gate": gate}


def simulate(name, total_rounds, per_person, seed, miss_scale=1.0, ask_scale=1.0):
    SCALE.update(miss=miss_scale, ask=ask_scale)
    over = policy_for(name)
    APP.GATE_POLICY = dict(DEFAULT_GATE, **over.get("gate", {}))
    APP.LESSON_POLICY = dict(DEFAULT_LESSON, **over.get("lesson", {}))
    rng = random.Random(seed)
    blueprints = sorted(CATALOG.glob("[a-z0-9]*.json"))
    stats = dict.fromkeys(["rounds", "people", "asked", "skipped", "attention", "waiting", "misses", "flaws",
                           "backs", "stars", "late_stars", "late_rounds", "left", "stamped"], 0)
    stats["by_app"] = {}
    start = time.time()
    base = Path(tempfile.mkdtemp(prefix="anyapp-sim-"))
    real_fsync = os.fsync
    os.fsync = lambda fd: None          # the simulation's state is thrown away; skip disk flushes
    try:
        k = 0
        while stats["rounds"] < total_rounds:
            bp_path = blueprints[k % len(blueprints)]
            bp = json.loads(bp_path.read_text(encoding="utf-8"))
            home = base / "p{}".format(k)
            run_person(bp_path, bp, home, random.Random(rng.random()), min(per_person, total_rounds - stats["rounds"]),
                       over, stats)
            shutil.rmtree(home, ignore_errors=True)
            k += 1
    finally:
        os.fsync = real_fsync
        shutil.rmtree(base, ignore_errors=True)
        APP.GATE_POLICY, APP.LESSON_POLICY = dict(DEFAULT_GATE), dict(DEFAULT_LESSON)
    r = max(1, stats["rounds"])
    return {"policy": name, "rounds": stats["rounds"], "people": stats["people"],
            "questions_per_unit": round(stats["asked"] / r, 3),
            "skipped_per_unit": round(stats["skipped"] / r, 3),
            "miss_rate": round(stats["misses"] / r, 4),
            "stamped_rate": round(stats["stamped"] / r, 4),
            "sendbacks_per_unit": round(stats["backs"] / r, 3),
            "flaw_rate": round(stats["flaws"] / r, 4),
            "attention_per_unit": round(stats["attention"] / r, 3),
            "waiting_per_unit": round(stats["waiting"] / r, 3),
            "stars": round(stats["stars"] / r, 3),
            "late_stars": round(stats["late_stars"] / max(1, stats["late_rounds"]), 3),
            "left_share": round(stats["left"] / max(1, stats["people"]), 3),
            "cost_per_unit": round((stats["attention"] + stats["waiting"]) / r, 3),
            "seconds": round(time.time() - start, 1),
            "by_app": {k: {"questions": round(v["asked"] / v["rounds"], 2), "miss_rate": round(v["misses"] / v["rounds"], 3),
                           "sendbacks": round(v["backs"] / v["rounds"], 3), "cost": round(v["cost"] / v["rounds"], 2)}
                       for k, v in sorted(stats["by_app"].items()) if v["rounds"]}}


INK, MUTE, FAINT, LINE, RULE, PAPER = "#1b1a17", "#625e56", "#6b675f", "#e3ddd1", "#cdc6b8", "#f4f1ea"
SANS = "Inter,-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif"
CHART_TEXT = {
    "en": {"title": "30,000 simulated rounds per rule, 30 workflows", "rows": [
               ("streak3", "2.23: stop after 3 approvals in a row"), ("always", "Always ask"),
               ("current", "2.24: ask while you still change it")],
           "panels": [("miss_rate", "Units that arrive wrong", "pct"), ("questions_per_unit", "Questions per unit", "n"),
                      ("cost_per_unit", "Minutes of your attention per unit", "n"),
                      ("sendbacks_per_unit", "Send-backs per unit", "n")],
           "foot": "Average stars out of 5: {}. Lower is better in every panel."},
    "zh": {"title": "每条规则模拟 3 万轮，覆盖 30 条工作流", "rows": [
               ("streak3", "2.23：连续通过 3 次就不问"), ("always", "每次都问"), ("current", "2.24：你还会改就问")],
           "panels": [("miss_rate", "交付时做错的比例", "pct"), ("questions_per_unit", "每份要回答的问题", "n"),
                      ("cost_per_unit", "每份占用你的分钟数", "n"), ("sendbacks_per_unit", "每份被退回重做的次数", "n")],
           "foot": "平均评分（满分 5）：{}。每一格都是越低越好。"},
}


def chart(results, lang):
    """A 2x2 bar chart of the shipped rule against 2.23 and always asking."""
    text = CHART_TEXT[lang]
    by = {r["policy"]: r for r in results}
    w, h = 880, 470
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {} {}" width="{}" height="{}" role="img" '
           'aria-label="{}" font-family="{}">'.format(w, h, w, h, text["title"], SANS),
           '<rect width="{}" height="{}" fill="{}"/>'.format(w, h, PAPER),
           '<text x="40" y="48" font-size="20" font-weight="600" fill="{}">{}</text>'.format(INK, text["title"])]
    pw, ph = 380, 160
    for i, (key, label, kind) in enumerate(text["panels"]):
        x0, y0 = 40 + (i % 2) * (pw + 40), 86 + (i // 2) * (ph + 24)
        out.append('<text x="{}" y="{}" font-size="13.5" font-weight="600" fill="{}">{}</text>'.format(x0, y0 + 14, INK, label))
        top = max(by[p][key] for p, _ in text["rows"]) or 1
        for j, (pol, name) in enumerate(text["rows"]):
            y = y0 + 34 + j * 40
            value = by[pol][key]
            bar = max(2.0, (pw - 70) * value / top)
            shipped = pol == "current"
            out.append('<text x="{}" y="{}" font-size="11.5" fill="{}">{}</text>'.format(
                x0, y, INK if shipped else MUTE, name))
            out.append('<rect x="{}" y="{}" width="{:.1f}" height="12" rx="2" fill="{}"/>'.format(
                x0, y + 6, bar, INK if shipped else RULE))
            shown = "{:.1f}%".format(value * 100) if kind == "pct" else "{:.2f}".format(value)
            out.append('<text x="{:.1f}" y="{}" font-size="11.5" fill="{}" font-weight="{}">{}</text>'.format(
                x0 + bar + 8, y + 16, INK if shipped else MUTE, 600 if shipped else 400, shown))
    stars = " · ".join("{:.1f}".format(by[p]["stars"]) for p, _ in text["rows"])
    out.append('<line x1="40" y1="{}" x2="{}" y2="{}" stroke="{}"/>'.format(h - 44, w - 40, h - 44, LINE))
    out.append('<text x="40" y="{}" font-size="12" fill="{}">{}</text>'.format(h - 20, FAINT, text["foot"].format(stars)))
    out.append("</svg>\n")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rounds", type=int, default=30000, help="rounds per policy (default 30000)")
    ap.add_argument("--per-person", type=int, default=100, help="rounds per simulated person")
    ap.add_argument("--policies", default="current,streak3,always", help="comma-separated: " + ", ".join(POLICIES))
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--json", metavar="OUT", help="also write the results here")
    ap.add_argument("--jobs", type=int, default=1, help="policies to simulate in parallel")
    ap.add_argument("--chart", metavar="JSON", help="draw docs/simulation.svg and docs/simulation.zh.svg from a results file, then stop")
    ap.add_argument("--miss-cost", type=float, default=1.0, help="multiply the cost of a wrong unit (sensitivity check)")
    ap.add_argument("--ask-cost", type=float, default=1.0, help="multiply the cost of a question (sensitivity check)")
    args = ap.parse_args()
    if args.chart:
        results = json.loads(Path(args.chart).read_text(encoding="utf-8"))["results"]
        for lang, name in (("en", "simulation.svg"), ("zh", "simulation.zh.svg")):
            (ROOT / "docs" / name).write_text(chart(results, lang), encoding="utf-8")
        return
    names = args.policies.split(";") if ";" in args.policies else args.policies.split(",")
    for name in names:
        try:
            policy_for(name)
        except KeyError:
            ap.error("unknown policy {}".format(name))
    jobs = [(name, args.rounds, args.per_person, args.seed, args.miss_cost, args.ask_cost) for name in names]
    if args.jobs > 1:
        import multiprocessing
        with multiprocessing.Pool(args.jobs) as pool:
            results = pool.starmap(simulate, jobs)
    else:
        results = [simulate(*job) for job in jobs]
    for row in results:
        print(json.dumps({k: v for k, v in row.items() if k != "by_app"}), flush=True)
    if args.json:
        Path(args.json).write_text(json.dumps({"rounds_per_policy": args.rounds, "per_person": args.per_person,
                                               "seed": args.seed, "results": results}, indent=2) + "\n",
                                   encoding="utf-8")


if __name__ == "__main__":
    main()
