#!/usr/bin/env python3
"""Simulate people using the 30 workflows, through the real runtime, and score each round on four things.

Each round is one unit (an episode, a session, an album, a review, an answer) for one simulated person.
The agent side is the generated skill's own `app.py`, called in process: `plan` says which stages run on this
machine, which confirmation points to ask and which lessons to follow; `rank` and `pick` (or `grade`, or the
ledger's anomaly check) run the loop's engine with the app's own settings; `gate`, `back`, `log` and `rate`
close the round. Only the person and their machine are simulated.

The reward is the average of four parts, each from 0 to 1:

- run_ok: the workflow ran through. 0 when the unit arrived wrong (a missed confirmation), flawed (sent back
  more than three times) or could not be made (a stage needs something the machine lacks and has no fallback).
- long_term: how good the later half of a person's rounds was (stars mapped to 0..1), counting 0 for every
  round after they stopped using it. It rewards learning and punishes driving people away.
- algo_fit: how well the loop's engine served this person, measured against what the simulated person really
  wants. Feed: the true value of the three items `rank` puts first, over the best three possible. Coach: the
  share of the person's cards they would still recall. Studio: the share of style choices `rank` gets right.
  Guide: the true value of the option `rank` puts first, over the best one. Ledger: F1 of the anomaly alerts.
- human_fit: whether a person takes the unit in and accepts it. It drops when the unit is far from the size the
  person likes, when more items arrive at once than a person holds in mind, when a situation the workflow has
  no branch for comes up, and a little when a stage ran in its fallback form.

The person model (every number is an assumption, stated here so it can be argued with):

- Machine: each optional capability is there with a fixed chance (web 92%, schedule 80%, message 70%,
  ffmpeg 65%, tts 60%, vision 60%, image 50%, ocr 50%, browser 50%).
- Taste gates. At each one the agent's proposal is off (the person would change it) with a chance that
  starts at 30 to 55% and falls as the agent reads back what the person changed, down to a floor. For 70% of
  person-gate pairs the floor is 2 to 12%; for 30% it is 15 to 40%. About once every 60 rounds a person's
  taste shifts and the chance jumps back up.
- Attention is counted in minutes: 0.5 for a question, 1.5 more if they edit. A consent question costs 0.5.
  Asking again after k approvals in a row costs 0.1 minute more per approval (up to 1 more), and the person
  rubber-stamps it unread with a chance of 5% per approval (up to 50%).
- A gate that is skipped while the proposal is off is a miss. When the agent stated its assumption, the
  person catches it 60% of the time and the miss costs 3 minutes; otherwise 6.
- Send-backs: each back edge fires with a chance of 8 to 35% per run, cut to 35% of that while a lesson for it
  is in the brief. Each costs 0.4 minutes of waiting; after three, the unit is delivered flawed.
- Conditional stages: the situation each `when` stage is for comes up in 8 to 30% of a person's runs. A
  workflow without that branch handles it badly (human_fit halves for that round). Repeat stages run 1 to
  `max` rounds.
- The engine's truth follows the app's own dynamics as its `native` entry describes them (how fast items go
  stale, how much a series in progress matters, how much variety a person needs, how fast memory fades), with
  person-to-person spread of about a third. So algo_fit checks that the engine uses those settings well, and
  how much a generic engine loses; it is not evidence that the description of the app is right.
- Size: each person likes units of a size spread around the blueprint's default; half of them say so when
  first asked. A person holds 3 to 7 items in mind at once.
- Stars: 4.5, minus 1.8 for a miss, 1 for a flaw, 0.3 per minute of attention past 2, 1.5 x (1 - algo_fit),
  1.5 x (1 - human_fit), plus noise; 1 to 5. People leave: 0.3% a round, plus 6% after a miss, 3% after a flaw,
  1% per minute of attention past 3 and 4% x (1 - human_fit).

Usage: python3 tools/simulate.py [--rounds 30000] [--policies current,v224,streak3] [--jobs 4] [--json OUT]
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
import subprocess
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

# Policies to compare. "current" is whatever app.py and the catalog ship; the others are alternatives.
# catalog "v224": the 2.24 blueprints (one straight line of stages, no app-specific engine settings).
# native False: today's graphs, with the generic engine settings instead of each app's own.
POLICIES = {
    "current": {},
    "v224": {"catalog": "v224", "gate": {"max_off": 0.25}},
    "gate-0.25": {"gate": {"max_off": 0.25}},
    "no-native": {"native": False},
    "streak3": {"gate": {"mode": "streak", "trust_after": 3}, "lesson": {"window": "days", "days": 30, "min": 2},
                "show": False, "report_miss": False},
    "always": {"gate": {"mode": "streak", "trust_after": 10 ** 9}},
    "adaptive-no-spot": {"gate": {"spot_every": 10 ** 9}},
    "adaptive-loose": {"gate": {"max_off": 0.2, "min_answers": 3}},
    "adaptive-strict": {"gate": {"max_off": 0.06, "min_answers": 6}},
    "lesson-days": {"lesson": {"window": "days", "days": 30, "min": 2}},
    "lesson-once": {"lesson": {"min": 1}},
    "lesson-none": {"lesson": {"min": 10 ** 9}},
    "no-show": {"show": False},
    "no-missed": {"report_miss": False},
    "show5": {"shown": 5},
    "show1": {"shown": 1},
    "size-ignored": {"ask_size": False, "notes": False},
}
V224 = "0deaee5"            # the 2.24.0 merge commit
MACHINE = {"web": 0.92, "schedule": 0.80, "message": 0.70, "ffmpeg": 0.65, "tts": 0.60, "vision": 0.60,
           "image": 0.50, "ocr": 0.50, "browser": 0.50}


def call(bp, home, day, *argv):
    args = PARSER.parse_args(["--blueprint", str(bp), "--home", str(home), "--date", day.isoformat(),
                              "--seed", "1", *argv])
    return args.fn(APP.Ctx(args), args)


def backs_of(stage):
    back = stage.get("back")
    return [] if back is None else (back if isinstance(back, list) else [back])


def spread(rng, value, width=0.33):
    return value * math.exp(rng.gauss(0, width))


def truth_for(bp):
    """The app's own dynamics, read from today's catalog entry for the app (the 2.24 file has none)."""
    native = json.loads((CATALOG / (bp["id"] + ".json")).read_text(encoding="utf-8")).get("native") or {}
    return dict(APP.RANK_DEFAULTS, **(native.get("settings") or {}))


class Person:
    def __init__(self, rng, bp, situations):
        self.rng = rng
        self.gates = {}
        for stage in bp["stages"]:
            gate = stage.get("gate")
            if gate and gate.get("kind", "taste") == "taste":
                start = rng.uniform(0.30, 0.55)
                floor = rng.uniform(0.02, 0.12) if rng.random() < 0.7 else rng.uniform(0.15, 0.40)
                self.gates[stage["id"]] = {"start": start, "floor": floor, "learned": 0, "oks": 0}
        self.backs = {(s["id"], b["to"]): rng.uniform(0.08, 0.35) for s in bp["stages"] for b in backs_of(s)}
        self.situations = {sid: rng.uniform(0.08, 0.30) for sid in situations}
        self.machine = {cap: rng.random() < p for cap, p in MACHINE.items()}
        self.machine.update(write=True, files=True)
        default = (bp.get("unit") or {}).get("size", {}).get("default") or 1
        self.size = spread(rng, default, 0.35)
        self.says_size = rng.random() < 0.5
        self.capacity = rng.randint(3, 7)
        truth = truth_for(bp)
        self.half_life = spread(rng, truth["half_life_days"])
        self.series = max(1.0, spread(rng, truth["series_boost"], 0.2))
        self.variety = min(0.95, spread(rng, max(0.05, truth["diversity"]), 0.3))
        self.recall_goal = truth["target_recall"]
        self.topics = {"t{}".format(i): rng.betavariate(2, 2) for i in range(6)}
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


def write_items(home, name, key, items, extra=None):
    path = Path(home) / name
    path.write_text(json.dumps(dict({key: items}, **(extra or {}))), encoding="utf-8")
    return str(path)


# ------------------------------------------------------------- the engine, one round per loop

def engine_feed(ctx_call, person, rng, day, home, shown, mem):
    if "series" not in mem:
        mem["series"] = rng.choice(sorted(person.topics)) if person.series > 1.2 else None
        for topic, value in sorted(person.topics.items()):
            stated = max(-1.0, min(1.0, 2 * value - 1 + rng.gauss(0, 0.3)))
            ctx_call("interest", topic, "{:.2f}".format(stated))
        if mem["series"]:
            ctx_call("series", "set", mem["series"], *sum((["--episode", "e{}".format(k)] for k in range(80)), []))
    items = []
    for k in range(10):
        topic = rng.choice(sorted(person.topics))
        age = min(60.0, rng.expovariate(1 / max(0.3, person.half_life)))
        items.append({"id": "i{}".format(k), "title": "item {} on {}".format(k, topic), "topic": topic,
                      "published": (day - timedelta(days=int(age))).isoformat()})

    def value(item):
        age = (day - date.fromisoformat(item["published"])).days
        boost = person.series if item["topic"] == mem["series"] else 1.0
        return person.topics[item["topic"]] * 0.5 ** (age / person.half_life) * boost

    def set_value(chosen):
        seen, total = {}, 0.0
        for item in chosen:
            total += value(item) * (1 - person.variety) ** seen.get(item["topic"], 0)
            seen[item["topic"]] = seen.get(item["topic"], 0) + 1
        return total

    ranked = ctx_call("rank", write_items(home, "candidates.json", "candidates", items), "--n", str(shown))["ranked"]
    by = {i["id"]: i for i in items}
    got = [by[r["id"]] for r in ranked]
    best, pool = [], list(items)
    for _ in range(len(got)):                         # greedy best set under the person's own taste
        pick = max(pool, key=lambda i: set_value(best + [i]))
        best.append(pick)
        pool.remove(pick)
    fit = set_value(got) / max(1e-9, set_value(best))
    choice = max(got, key=value)
    ctx_call("pick", choice["id"])
    return min(1.0, fit), choice["topic"], {}


def engine_coach(ctx_call, person, rng, day, home, shown, mem):
    cards = mem.setdefault("cards", {})
    for _ in range(2):
        cid = ctx_call("card", "add", "--front", "front {}".format(len(cards)), "--back", "back")["card"]["id"]
        cards[cid] = {"h": spread(rng, 1.5, 0.4), "last": None, "ease": spread(rng, 2.5, 0.2)}

    def recall(card):
        if card["last"] is None:
            return 0.0
        return 0.5 ** ((day - card["last"]).days / card["h"])

    seen = [c for c in cards.values() if c["last"] is not None]
    fit = sum(recall(c) for c in seen) / len(seen) if seen else 1.0

    def review(cid, first):
        card = cards[cid]
        ok = True if first else rng.random() < recall(card)
        if not first:
            card["h"] = card["h"] * card["ease"] if ok else max(0.5, card["h"] * 0.4)
        card["last"] = day
        ctx_call("grade", cid, "good" if ok else "again")

    for cid, card in list(cards.items()):
        if card["last"] is None:
            review(cid, True)
    for row in ctx_call("rank", "--n", "12")["ranked"]:
        if cards[row["id"]]["last"] != day:
            review(row["id"], False)
    return fit, None, {}


def engine_studio(ctx_call, person, rng, day, home, shown, mem, bp):
    dims = (bp.get("state") or {}).get("arms") or ["style"]
    if "fav" not in mem:
        mem["fav"] = {d: rng.choice("abc") for d in dims}
    # the agent drafts a few versions in different styles; the engine says which to finish
    drafts = [{"id": "d{}".format(k), "title": "draft {}".format(k), "tags": {d: rng.choice("abc") for d in dims}}
              for k in range(4)]
    top = ctx_call("rank", write_items(home, "candidates.json", "candidates", drafts), "--n", "1")["ranked"][0]
    tags = next(d for d in drafts if d["id"] == top["id"])["tags"]
    best = max(sum(d["tags"][x] == mem["fav"][x] for x in dims) for d in drafts)
    hits = sum(tags[x] == mem["fav"][x] for x in dims)
    return hits / best if best else 1.0, None, tags


def engine_guide(ctx_call, person, rng, day, home, shown, mem):
    names = ("c1", "c2", "c3")
    if "true" not in mem:
        mem["true"] = {n: rng.random() for n in names}
        total = sum(mem["true"].values())
        mem["true"] = {n: v / total for n, v in mem["true"].items()}
        for n in names:
            stated = max(0.05, mem["true"][n] + rng.gauss(0, 0.15))
            ctx_call("profile", "--set", 'criteria.{}={{"weight": {:.3f}}}'.format(n, stated))
    options = [{"id": "o{}".format(k), "title": "option {}".format(k), "features": {n: rng.random() for n in names}}
               for k in range(6)]

    def value(o):
        return sum(mem["true"][n] * o["features"][n] for n in names)

    ranked = ctx_call("rank", write_items(home, "options.json", "options", options), "--n", str(max(1, shown)))["ranked"]
    by = {o["id"]: o for o in options}
    top = by[ranked[0]["id"]]
    fit = value(top) / max(value(o) for o in options)
    ctx_call("pick", max((by[r["id"]] for r in ranked), key=value)["id"])
    return fit, None, {}


def engine_ledger(ctx_call, person, rng, day, home, shown, mem):
    shops = mem.setdefault("shops", {"m{}".format(k): spread(rng, 40, 0.8) for k in range(4)})
    odd = set()
    for k in range(6):
        shop = rng.choice(sorted(shops))
        amount = spread(rng, shops[shop], 0.15)
        wrong = mem.get("n", 0) > 2 and rng.random() < 0.06
        if wrong:
            amount *= rng.choice((4.0, 6.0, 0.15))
        entry = ctx_call("add", "--kind", "spend", "--value", "{:.2f}".format(amount), "--note", shop,
                         "--at", day.isoformat())["entry"]
        if wrong:
            odd.add(entry["id"])
    mem["n"] = mem.get("n", 0) + 1
    alerts = {a["entry"] for a in ctx_call("rank", "--since", day.isoformat())["alerts"]}
    if not odd and not alerts:
        return 1.0, None, {}
    hit = len(odd & alerts)
    return 2 * hit / (len(odd) + len(alerts)), None, {}


def run_person(bp_path, bp, home, rng, rounds, policy, stats, situations):
    person = Person(rng, bp, situations)
    start = date(2026, 1, 1)
    init = ["init"]
    if person.says_size and policy.get("ask_size", True):
        init += ["--set", "size={:.1f}".format(person.size)]
    call(bp_path, home, start, *init)
    caps = {c: bool(v) for c, v in person.machine.items()}
    call(bp_path, home, start, "profile", "--caps", write_items(home, "caps-probe.json", "caps", caps))
    stage_ids = {s["id"] for s in bp["stages"]}
    day, every, mem = start, cadence(bp), {}
    shown = policy.get("shown", 3)
    loop = bp["loop"]
    late, late_sum = 0, 0.0
    for n in range(rounds):
        second_half = n >= rounds // 2
        if person.left:
            late += second_half
            continue
        day += timedelta(days=max(1, round(every if every else rng.expovariate(1 / 5))))
        person.maybe_shift()

        def ctx_call(*argv):
            with contextlib.redirect_stdout(io.StringIO()):
                return call(bp_path, home, day, *argv)
        brief = ctx_call("plan")
        unit = (brief.get("briefs") or [{}])[0].get("unit_id") or "u{}".format(n)
        lessons = {(l["from"], l["to"]) for l in brief.get("lessons") or []}
        attention = waiting = 0.0
        miss = flaw = False
        asked = skipped = 0
        blocked = any(s.get("blocked") for s in brief.get("stages") or [])
        degraded = any(s.get("degraded") for s in brief.get("stages") or [])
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
                    off = False
                    miss = True
                    attention += SCALE["miss"] * 6.0
                    stats["misses"] += 1
                    stats["stamped"] += 1
                if off:
                    attention += 1.5
                    person.gates[gid]["oks"] = 0
                    ctx_call("gate", gid, "edit", "--note", "changed at round {}".format(n))
                    person.gates[gid]["learned"] += 1
                else:
                    person.gates[gid]["oks"] += 1
                    ctx_call("gate", gid, "ok")
            else:
                skipped += 1
                if off:
                    shown_assumption = policy.get("show", True) and g.get("show", False)
                    caught = shown_assumption and rng.random() < 0.6
                    miss = True
                    attention += SCALE["miss"] * (3.0 if caught else 6.0)
                    stats["misses"] += 1
                    person.gates[gid]["oks"] = 0
                    if policy.get("report_miss", True):
                        ctx_call("gate", gid, "missed", "--note", "wrong at round {}".format(n))
                        person.gates[gid]["learned"] += 1
        tries_total = 0
        for (frm, to), p in person.backs.items():
            chance = p * (0.35 if (frm, to) in lessons else 1.0)
            tries = 0
            while rng.random() < chance:
                tries += 1
                if tries > 3:
                    flaw = True
                    break
                waiting += 0.4
                ctx_call("back", frm, to, "--reason", "same problem", "--unit", unit)
            tries_total += min(tries, 3)
        # the graph as it ran: which branches fired, how many repeat rounds, how many steps to the unit
        fired = {sid for sid, p in person.situations.items() if rng.random() < p}
        unhandled = len(fired - stage_ids)
        depth = {}
        for i, stage in enumerate(bp["stages"]):
            after = stage["after"] if "after" in stage else ([bp["stages"][i - 1]["id"]] if i else [])
            runs = 0 if (stage.get("when") and stage["id"] not in fired) else 1
            if runs and stage.get("repeat"):
                runs = rng.randint(1, stage["repeat"]["max"])
            depth[stage["id"]] = runs + max((depth[a] for a in after), default=0)
        steps = max(depth.values()) + tries_total
        # the engine
        if loop == "feed":
            fit, topic, tags = engine_feed(ctx_call, person, rng, day, home, shown, mem)
        elif loop == "coach":
            fit, topic, tags = engine_coach(ctx_call, person, rng, day, home, shown, mem)
        elif loop == "studio":
            fit, topic, tags = engine_studio(ctx_call, person, rng, day, home, shown, mem, bp)
        elif loop == "guide":
            fit, topic, tags = engine_guide(ctx_call, person, rng, day, home, shown, mem)
        else:
            fit, topic, tags = engine_ledger(ctx_call, person, rng, day, home, shown, mem)
        # how the unit lands with a person
        size = ((brief.get("briefs") or [{}])[0].get("size") or {}).get("value")
        size_fit = math.exp(-math.log(max(1e-6, size) / person.size) ** 2 / 0.5) if isinstance(size, (int, float)) and size > 0 else 1.0
        items = shown if loop in ("feed", "guide") else (2 if loop == "coach" else 3)
        chunk_fit = max(0.4, 1 - 0.08 * max(0, items - person.capacity))
        human = size_fit * chunk_fit * (0.5 ** unhandled) * (0.92 if degraded else 1.0)
        if blocked:
            human *= 0.5
        argv = ["log", unit, "--title", "unit {}".format(n)]
        if topic:
            argv += ["--topic", topic]
        for k, v in sorted(tags.items()):
            argv += ["--tag", "{}={}".format(k, v)]
        ctx_call(*argv)
        stars = (4.5 - 1.8 * miss - 1.0 * flaw - 1.0 * blocked - 0.3 * max(0.0, attention - 2)
                 - 1.5 * (1 - fit) - 1.5 * (1 - human) + rng.gauss(0, 0.4))
        stars = int(max(1, min(5, round(stars))))
        rate = ["rate", unit, str(stars)]
        if isinstance(size, (int, float)) and size > 0 and policy.get("notes", True) and rng.random() < 0.6:
            if size > 1.2 * person.size:
                rate += ["--note", "too long"]
            elif size < person.size / 1.2:
                rate += ["--note", "too short"]
        ctx_call(*rate)
        run_ok = 0.0 if (miss or flaw or blocked) else 1.0
        if second_half:
            late += 1
            late_sum += (stars - 1) / 4
        app_row = stats["by_app"].setdefault(bp["id"], dict.fromkeys(
            ["rounds", "asked", "misses", "backs", "cost", "run_ok", "algo_fit", "human_fit", "steps", "late",
             "late_sum"], 0))
        for key, value in (("rounds", 1), ("asked", asked), ("misses", miss), ("backs", tries_total),
                           ("cost", attention + waiting), ("run_ok", run_ok), ("algo_fit", fit),
                           ("human_fit", human), ("steps", steps)):
            app_row[key] += value
        for key, value in (("rounds", 1), ("asked", asked), ("skipped", skipped), ("attention", attention),
                           ("waiting", waiting), ("flaws", flaw), ("stars", stars), ("backs", tries_total),
                           ("run_ok", run_ok), ("algo_fit", fit), ("human_fit", human), ("steps", steps),
                           ("blocked", blocked), ("degraded", degraded)):
            stats[key] += value
        leave = 0.003 + 0.06 * miss + 0.03 * flaw + 0.01 * max(0.0, attention - 3) + 0.04 * (1 - human)
        if rng.random() < leave:
            person.left = True
            stats["left"] += 1
    stats["late"] += late
    stats["late_sum"] += late_sum
    app_row = stats["by_app"].get(bp["id"])
    if app_row is not None:
        app_row["late"] += late
        app_row["late_sum"] += late_sum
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


def catalog_for(over, base):
    """The blueprint files this policy runs: today's catalog, today's without app settings, or 2.24's."""
    folder = base / "catalog"
    folder.mkdir()
    if over.get("catalog") == "v224":
        names = subprocess.run(["git", "-C", str(ROOT), "ls-tree", "--name-only", V224,
                                "skills/anyapp-to-personalagents/catalog/"], capture_output=True, text=True,
                               check=True).stdout.split()
        for name in names:
            if Path(name).suffix == ".json" and not Path(name).name.startswith("_"):
                text = subprocess.run(["git", "-C", str(ROOT), "show", "{}:{}".format(V224, name)],
                                      capture_output=True, text=True, check=True).stdout
                (folder / Path(name).name).write_text(text, encoding="utf-8")
    else:
        for path in CATALOG.glob("[a-z0-9]*.json"):
            bp = json.loads(path.read_text(encoding="utf-8"))
            if over.get("native", True) is False:
                bp.pop("native", None)
            (folder / path.name).write_text(json.dumps(bp, ensure_ascii=False), encoding="utf-8")
    return sorted(folder.glob("[a-z0-9]*.json"))


SITUATIONS = {}


def situations_for(app_id):
    """The situations today's workflow has a `when` branch for; a workflow without the branch meets them too."""
    if app_id not in SITUATIONS:
        bp = json.loads((CATALOG / (app_id + ".json")).read_text(encoding="utf-8"))
        SITUATIONS[app_id] = [s["id"] for s in bp["stages"] if s.get("when")]
    return SITUATIONS[app_id]


def summary(rows, people=None):
    r = max(1, rows["rounds"])
    late = rows["late_sum"] / max(1, rows["late"])
    parts = {"run_ok": rows["run_ok"] / r, "long_term": late, "algo_fit": rows["algo_fit"] / r,
             "human_fit": rows["human_fit"] / r}
    return parts, sum(parts.values()) / 4


def simulate(name, total_rounds, per_person, seed, miss_scale=1.0, ask_scale=1.0):
    SCALE.update(miss=miss_scale, ask=ask_scale)
    over = policy_for(name)
    APP.GATE_POLICY = dict(DEFAULT_GATE, **over.get("gate", {}))
    APP.LESSON_POLICY = dict(DEFAULT_LESSON, **over.get("lesson", {}))
    rng = random.Random(seed)
    stats = dict.fromkeys(["rounds", "people", "asked", "skipped", "attention", "waiting", "misses", "flaws",
                           "backs", "stars", "left", "stamped", "run_ok", "algo_fit", "human_fit", "steps",
                           "blocked", "degraded", "late", "late_sum"], 0)
    stats["by_app"] = {}
    start = time.time()
    base = Path(tempfile.mkdtemp(prefix="anyapp-sim-"))
    real_fsync = os.fsync
    os.fsync = lambda fd: None          # the simulation's state is thrown away; skip disk flushes
    try:
        blueprints = catalog_for(over, base)
        k = 0
        while stats["rounds"] + stats["late"] * 0 < total_rounds and k < 10 ** 6:
            bp_path = blueprints[k % len(blueprints)]
            bp = json.loads(bp_path.read_text(encoding="utf-8"))
            home = base / "p{}".format(k)
            home.mkdir()
            before = stats["rounds"]
            run_person(bp_path, bp, home, random.Random(rng.random()), min(per_person, total_rounds - stats["rounds"]),
                       over, stats, situations_for(bp["id"]))
            shutil.rmtree(home, ignore_errors=True)
            k += 1
            if stats["rounds"] == before and k > 3 * len(blueprints) and stats["rounds"] == 0:
                break
    finally:
        os.fsync = real_fsync
        shutil.rmtree(base, ignore_errors=True)
        APP.GATE_POLICY, APP.LESSON_POLICY = dict(DEFAULT_GATE), dict(DEFAULT_LESSON)
    r = max(1, stats["rounds"])
    parts, reward = summary(stats)
    by_app = {}
    for app, v in sorted(stats["by_app"].items()):
        if not v["rounds"]:
            continue
        app_parts, app_reward = summary(v)
        by_app[app] = {"reward": round(app_reward, 3), **{k: round(x, 3) for k, x in app_parts.items()},
                       "questions": round(v["asked"] / v["rounds"], 2), "miss_rate": round(v["misses"] / v["rounds"], 3),
                       "sendbacks": round(v["backs"] / v["rounds"], 3), "cost": round(v["cost"] / v["rounds"], 2),
                       "steps": round(v["steps"] / v["rounds"], 2)}
    return {"policy": name, "rounds": stats["rounds"], "people": stats["people"],
            "reward": round(reward, 4), **{k: round(v, 4) for k, v in parts.items()},
            "questions_per_unit": round(stats["asked"] / r, 3),
            "skipped_per_unit": round(stats["skipped"] / r, 3),
            "miss_rate": round(stats["misses"] / r, 4),
            "stamped_rate": round(stats["stamped"] / r, 4),
            "sendbacks_per_unit": round(stats["backs"] / r, 3),
            "flaw_rate": round(stats["flaws"] / r, 4),
            "blocked_rate": round(stats["blocked"] / r, 4),
            "degraded_rate": round(stats["degraded"] / r, 4),
            "steps_per_unit": round(stats["steps"] / r, 3),
            "attention_per_unit": round(stats["attention"] / r, 3),
            "waiting_per_unit": round(stats["waiting"] / r, 3),
            "stars": round(stats["stars"] / r, 3),
            "left_share": round(stats["left"] / max(1, stats["people"]), 3),
            "cost_per_unit": round((stats["attention"] + stats["waiting"]) / r, 3),
            "seconds": round(time.time() - start, 1),
            "by_app": by_app}



INK, MUTE, FAINT, LINE, RULE, PAPER = "#1b1a17", "#625e56", "#6b675f", "#e3ddd1", "#cdc6b8", "#f4f1ea"
SANS = "Inter,-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif"
CHART_TEXT = {
    "en": {"title": "The four-part score, 30,000 simulated rounds per version", "rows": [
               ("current", "2.25: each app's own algorithm, real graphs"), ("no-native", "2.25 without the app's own algorithm"),
               ("gate-0.25", "2.25 asking as 2.24 did"), ("v224", "2.24"), ("always", "2.25, but always ask")],
           "total": "Score (mean of the four parts)", "minutes": "{:.2f} min of your time a unit",
           "panels": [("run_ok", "Runs normally: delivered, nothing broken"), ("long_term", "Keeps improving: stars late on, still using it"),
                      ("algo_fit", "The engine fits: picks as good as the best possible"),
                      ("human_fit", "Fits how people think: right size, small chunks")],
           "foot": "Higher is better everywhere. Each part runs from 0 to 1. People and apps are the same for every version."},
    "zh": {"title": "四项总分：每个版本模拟 3 万轮", "rows": [
               ("current", "2.25：各 App 自己的算法 + 真实的图"), ("no-native", "2.25 去掉 App 自己的算法"),
               ("gate-0.25", "2.25 按 2.24 的规则问"), ("v224", "2.24"), ("always", "2.25 但每次都问")],
           "total": "总分（四项平均）", "minutes": "每份花你 {:.2f} 分钟",
           "panels": [("run_ok", "正常运行：送到了，没出错"), ("long_term", "长期迭代：后期评分、还在用"),
                      ("algo_fit", "算法适配：选出的接近最好"), ("human_fit", "符合人的认知：长短合适、分块好懂")],
           "foot": "每一项都是越高越好，范围 0 到 1。每个版本用的是同一批人和 App。"},
}


def chart(results, lang):
    """The total and the four parts for the shipped version against the versions it replaced."""
    text = CHART_TEXT[lang]
    by = {r["policy"]: r for r in results}
    rows = [(p, n) for p, n in text["rows"] if p in by]
    w = 880
    rh = 24
    ph = 30 + rh * len(rows)
    h = 86 + ph + 20 + 2 * (ph + 18) + 56
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {} {}" width="{}" height="{}" role="img" '
           'aria-label="{}" font-family="{}">'.format(w, h, w, h, text["title"], SANS),
           '<rect width="{}" height="{}" fill="{}"/>'.format(w, h, PAPER),
           '<text x="40" y="48" font-size="20" font-weight="600" fill="{}">{}</text>'.format(INK, text["title"])]

    def panel(x0, y0, pw, key, label, names):
        out.append('<text x="{}" y="{}" font-size="13.5" font-weight="600" fill="{}">{}</text>'.format(x0, y0 + 14, INK, label))
        lab = 250 if names else 0
        lo = min(by[p][key] for p, _ in rows)
        base = max(0.0, round(lo - 0.08, 1))
        for j, (pol, name) in enumerate(rows):
            y = y0 + 28 + j * rh
            value = by[pol][key]
            shipped = pol == "current"
            span = pw - lab - 60
            bar = max(2.0, span * (value - base) / max(1e-9, 1 - base))
            if names:
                out.append('<text x="{}" y="{}" font-size="11.5" fill="{}">{}</text>'.format(
                    x0, y + 13, INK if shipped else MUTE, name))
            out.append('<rect x="{}" y="{}" width="{:.1f}" height="12" rx="2" fill="{}"/>'.format(
                x0 + lab, y + 3, bar, INK if shipped else RULE))
            out.append('<text x="{:.1f}" y="{}" font-size="11.5" fill="{}" font-weight="{}">{:.3f}</text>'.format(
                x0 + lab + bar + 8, y + 13, INK if shipped else MUTE, 600 if shipped else 400, value))
            if names and "attention_per_unit" in by[pol]:
                out.append('<text x="{:.1f}" y="{}" font-size="11" fill="{}">{}</text>'.format(
                    x0 + lab + bar + 52, y + 13, FAINT, text["minutes"].format(by[pol]["attention_per_unit"])))
        out.append('<text x="{}" y="{}" font-size="10" fill="{}">{}</text>'.format(
            x0 + lab, y0 + 28 + len(rows) * rh + 6, FAINT, "{:.1f}".format(base) + (" →" if base else "")))

    panel(40, 70, w - 80, "reward", text["total"], True)
    y = 70 + ph + 20
    for i, (key, label) in enumerate(text["panels"]):
        x0, y0 = 40 + (i % 2) * 420, y + (i // 2) * (ph + 18)
        panel(x0, y0, 380, key, label, False)
    out.append('<line x1="40" y1="{}" x2="{}" y2="{}" stroke="{}"/>'.format(h - 44, w - 40, h - 44, LINE))
    out.append('<text x="40" y="{}" font-size="12" fill="{}">{}</text>'.format(h - 20, FAINT, text["foot"]))
    out.append("</svg>\n")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rounds", type=int, default=30000, help="rounds per policy (default 30000)")
    ap.add_argument("--per-person", type=int, default=100, help="rounds per simulated person")
    ap.add_argument("--policies", default="current,v224,no-native,streak3,always", help="comma-separated: " + ", ".join(POLICIES))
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
