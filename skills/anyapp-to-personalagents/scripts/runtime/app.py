#!/usr/bin/env python3
"""AnyApp runtime engine: the memory and rhythm of one app rebuilt for one person.

Standard library only, Python 3.9+. Reads ``blueprint.json`` (next to the
``scripts`` folder, or --blueprint / $ANYAPP_BLUEPRINT) and keeps all state in
``$ANYAPP_HOME/<id>/`` (default ``~/.anyapp/<id>/``). Every command prints one
JSON object; errors print ``{"error": ...}`` on stderr and exit 2.
No network, no subprocess: the agent does the research and writing, this file
remembers, schedules and scores.

Every loop
  init [--set k=v] [--interest name=w]   create the profile (safe to repeat)
  profile [--set k=v] [--caps FILE]      show or change settings; store a capability probe
  interest NAME WEIGHT                   -1 never .. 1 love
  queue add TEXT [--tag T] | list | drop ID      explicit requests, served first
  plan [--n N] [--size S]                briefs for the next unit(s), stages with fallbacks resolved
  log UNIT_ID --title T [--file P] [--summary S] [--topic X] [--tag k=v]
  rate UNIT_ID|last STARS [--note TEXT]  1-5 stars; notes such as "too long" tune size and depth
  stats | today | streak | export | reset --yes
Coach loops (spaced review, Leitner boxes 1/2/4/7/15/30 days)
  card add --front F --back B [--tag T] [--source S] | card import FILE
  due [--n N] | grade CARD_ID again|hard|good|easy
Ledger loops
  add --kind K --value V [--unit U] [--at ISO] [--note TEXT]
  review [--period week|month] [--end DATE] [--no-mark]
Studio loops
  job new --input P... [--preset P] | job done JOB_ID --output P... | job list [--open]

Global flags (before or after the command): --blueprint PATH --home DIR
--lang en|zh --date YYYY-MM-DD --seed N (the last two make runs repeatable).
"""
import argparse
import copy
import hashlib
import json
import os
import random
import re
import shutil
import sys
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path

LOOPS = ("feed", "coach", "studio", "ledger", "guide")
BOXES = (1, 2, 4, 7, 15, 30)  # Leitner intervals in days
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
LANG_KEY = re.compile(r"[a-z]{2}(?:-[A-Za-z]{2,4})?")
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
ZH_DAYS = "一二三四五六日"
PERIOD_DAYS = {"week": 7, "month": 30}
NUDGES = (
    ("size", -1, ("too long", "太长", "shorter", "短一点")),
    ("size", +1, ("too short", "太短", "longer", "再长", "长一点")),
    ("depth", -1, ("too hard", "太难", "too difficult", "simpler", "简单一点")),
    ("depth", +1, ("too shallow", "太浅", "too easy", "太简单", "deeper", "再深", "深一点")),
)


class Fail(Exception):
    """A user-facing error: printed as JSON on stderr, exit code 2."""


# ---------------------------------------------------------------- storage

def read_json(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return copy.deepcopy(default)
    except json.JSONDecodeError as exc:
        raise Fail(f"{path} is not valid JSON: {exc}")


def write_json(path, data):
    """Atomic write: temp file in the same folder, then os.replace."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def read_jsonl(path):
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return []
    return [json.loads(line) for line in lines if line.strip()]


def append_jsonl(path, row):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_date(text):
    if text is None:
        return None
    try:
        return date.fromisoformat(str(text)[:10])
    except ValueError:
        raise Fail(f"bad date {text!r}: use YYYY-MM-DD")


def parse_value(text):
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return text


def parse_pairs(items, what):
    pairs = []
    for item in items or []:
        if "=" not in item:
            raise Fail(f"{what} expects key=value, got {item!r}")
        key, value = item.split("=", 1)
        pairs.append((key.strip(), value.strip()))
    return pairs


def set_path(target, dotted, value):
    keys = dotted.split(".")
    for key in keys[:-1]:
        target = target.setdefault(key, {})
        if not isinstance(target, dict):
            raise Fail(f"cannot set {dotted}: {key} is not an object")
    target[keys[-1]] = value


# ---------------------------------------------------------------- context

def load_blueprint(path):
    path = Path(path or os.environ.get("ANYAPP_BLUEPRINT")
                or Path(__file__).resolve().parent.parent / "blueprint.json")
    bp = read_json(path)
    if bp is None:
        raise Fail(f"blueprint not found at {path}")
    if not isinstance(bp, dict) or not SLUG.fullmatch(str(bp.get("id", ""))):
        raise Fail("blueprint needs a lowercase hyphenated id")
    if bp.get("loop") not in LOOPS:
        raise Fail("blueprint loop must be one of " + ", ".join(LOOPS))
    return bp


class Ctx:
    """Everything one command needs: blueprint, state folder, clock, dice."""

    def __init__(self, args):
        self.bp = load_blueprint(getattr(args, "blueprint", None))
        home = getattr(args, "home", None) or os.environ.get("ANYAPP_HOME") or Path.home() / ".anyapp"
        self.dir = Path(home).expanduser() / self.bp["id"]
        fixed = getattr(args, "date", None)
        self.fixed = fixed is not None
        self.today = parse_date(fixed) or date.today()
        seed = getattr(args, "seed", None)
        self.rng = random.Random(seed) if seed is not None else random.Random()
        self._lang = getattr(args, "lang", None)
        self._profile = None

    def path(self, name):
        return self.dir / name

    @property
    def loop(self):
        return self.bp["loop"]

    @property
    def lang(self):
        return self._lang or self.profile().get("language") or "en"

    def t(self, value):
        """Resolve a blueprint text field: a string, or {"en": .., "zh": ..}."""
        if isinstance(value, dict) and value and all(
                isinstance(v, str) and LANG_KEY.fullmatch(str(k)) for k, v in value.items()):
            return value.get(self.lang) or value.get("en") or next(iter(value.values()))
        if isinstance(value, list):
            return [self.t(item) for item in value]
        return value

    def say(self, en, zh):
        return zh if self.lang == "zh" else en

    def now(self):
        if self.fixed:
            return self.today.isoformat() + "T00:00:00"
        return datetime.now().isoformat(timespec="seconds")

    def profile(self):
        """Load the profile, creating it from blueprint defaults on first use."""
        if self._profile is None:
            stored = read_json(self.path("profile.json"))
            if stored is None:
                stored = self.default_profile()
                write_json(self.path("profile.json"), stored)
            self._profile = stored
        return self._profile

    def default_profile(self):
        size = (self.bp.get("unit") or {}).get("size") or {}
        prof = {"language": self._lang or "en", "interests": {}, "size": size.get("default"),
                "depth": 0, "per_day": 1, "new_per_day": 10, "goals": {},
                "review_period": "week", "created": self.today.isoformat()}
        prof.update(copy.deepcopy((self.bp.get("state") or {}).get("profile") or {}))
        return prof

    def save_profile(self):
        write_json(self.path("profile.json"), self.profile())

    def meta(self):
        return read_json(self.path("meta.json"), {})

    def history(self):
        return read_jsonl(self.path("history.jsonl"))

    def ratings(self):
        """Latest rating per unit, oldest first."""
        latest = {}
        for row in read_jsonl(self.path("ratings.jsonl")):
            latest[row["unit_id"]] = row
        return list(latest.values())

    def queue(self):
        return read_json(self.path("queue.json"), {"next": 1, "items": []})

    def cards(self):
        return read_json(self.path("cards.json"), {"next": 1, "cards": []})

    def entries(self):
        return read_jsonl(self.path("entries.jsonl"))

    def plan_file(self, day=None):
        day = day or self.today
        return self.path("plans") / f"{day.isoformat()}.json"

    def issued(self, day=None):
        return read_json(self.plan_file(day), {"date": (day or self.today).isoformat(), "briefs": []})

    def jobs(self):
        root = self.path("jobs")
        found = sorted(root.glob("*/manifest.json")) if root.is_dir() else []
        return [read_json(p) for p in found]


# ---------------------------------------------------------------- shared logic

def rhythm(ctx):
    """When this loop wants to run, read from the profile or the blueprint."""
    spec = ctx.bp.get("rhythm") or {}
    text = str(ctx.profile().get("rhythm") or ctx.t(spec.get("default")) or "").lower()
    trigger = spec.get("trigger") or ("schedule" if text else "on-demand")
    weekday, due = ctx.today.weekday(), False
    if trigger == "schedule":
        if "weekday" in text or "工作日" in text:
            due = weekday < 5
        elif "monthly" in text or "每月" in text:
            due = ctx.today.day == 1
        elif "week" in text or "每周" in text:
            named = [i for i, d in enumerate(DAYS) if re.search(rf"\b{d}", text)]
            named += [i for i, c in enumerate(ZH_DAYS) if "周" + c in text or "星期" + c in text]
            due = weekday in named if named else weekday == 0
        else:
            due = True
    clock = re.search(r"\b\d{1,2}:\d{2}\b", text)
    return {"trigger": trigger, "text": text, "due_today": due, "at": clock.group(0) if clock else None}


def resolve_stages(ctx):
    """Blueprint stages with text resolved and missing capabilities turned into fallbacks."""
    caps = read_json(ctx.path("caps.json"))
    have = (caps or {}).get("caps", caps or {})
    stages = []
    for stage in ctx.bp.get("stages") or []:
        needs = list(stage.get("needs") or [])
        out = {"id": stage.get("id"), "do": ctx.t(stage.get("do")), "needs": needs, "degraded": False}
        missing = [n for n in needs if caps is not None and not have.get(n)]
        if missing:
            fallbacks = stage.get("fallback") or {}
            out["degraded"] = True
            out["missing"] = missing
            out["fallback"] = {n: ctx.t(fallbacks[n]) for n in missing if n in fallbacks}
            out["blocked"] = [n for n in missing if n not in fallbacks]
        stages.append(out)
    return {"stages": stages, "caps_known": caps is not None,
            "degraded": any(s["degraded"] for s in stages)}


def arms(ctx):
    """Beta posterior per interest: prior from the stated weight, evidence from ratings."""
    table = {}
    for name, weight in (ctx.profile().get("interests") or {}).items():
        weight = max(-1.0, min(1.0, float(weight)))
        table[name] = {"weight": weight, "alpha": 1 + 3 * max(weight, 0),
                       "beta": 1 + 3 * max(-weight, 0), "n": 0, "stars": 0}
    for row in ctx.ratings():
        topic = row.get("topic")
        if not topic:
            continue
        arm = table.setdefault(topic, {"weight": 0.0, "alpha": 1.0, "beta": 1.0, "n": 0,
                                       "stars": 0, "learned": True})
        arm["n"] += 1
        arm["stars"] += row["stars"]
        if row["stars"] >= 4:
            arm["alpha"] += 1
        elif row["stars"] <= 2:
            arm["beta"] += 1
        else:
            arm["alpha"] += 0.5
            arm["beta"] += 0.5
    for arm in table.values():
        arm["mean"] = round(arm["alpha"] / (arm["alpha"] + arm["beta"]), 3)
    return table


def pick_topics(ctx, count):
    """Queue first, then Thompson sampling over interests with a diversity penalty."""
    picks, queue = [], ctx.queue()
    for item in queue["items"]:
        if len(picks) >= count:
            break
        if item.get("status", "queued") == "queued":
            picks.append({"topic": item.get("tag") or item["text"], "source": "queue",
                          "request": item["text"], "queue_id": item["id"]})
    table = arms(ctx)
    pool = {k: v for k, v in table.items() if v["weight"] > -1 and not v.get("learned")}
    history = ctx.history()
    last_topic = history[-1].get("topic") if history else None
    used = {}
    while len(picks) < count:
        if not pool:
            picks.append({"topic": None, "source": "open"})
            continue
        best, best_score = None, -1.0
        for name in sorted(pool):
            arm = pool[name]
            score = ctx.rng.betavariate(arm["alpha"], arm["beta"]) * 0.5 ** used.get(name, 0)
            if name == last_topic and not used.get(name):
                score *= 0.85
            if score > best_score:
                best, best_score = name, score
        used[best] = used.get(best, 0) + 1
        picks.append({"topic": best, "source": "interest", "arm": pool[best]})
    return picks, queue


def why(ctx, pick):
    if pick["source"] == "queue":
        return ctx.say(f"You asked for this: {pick['request']}", f"你点名要的：{pick['request']}")
    if pick["source"] == "open":
        return ctx.say("No interests are set yet. Ask what they want, or build on their latest request.",
                       "还没有设置兴趣。先问对方想要什么，或者接着最近一次的要求做。")
    arm, topic = pick["arm"], pick["topic"]
    if arm["n"]:
        avg = arm["stars"] / arm["n"]
        return ctx.say(f"You gave {topic} {avg:.1f} stars on average over {arm['n']} rating(s).",
                       f"你给「{topic}」打过 {arm['n']} 次分，平均 {avg:.1f} 星。")
    return ctx.say(f"{topic} is on your interest list and has no ratings yet, so this is a first try.",
                   f"「{topic}」在你的兴趣里，还没打过分，这次先试一期。")


def issue_ids(ctx, count):
    """Reserve the next unit ids for today: YYYYMMDD-NN."""
    issued = ctx.issued()
    start = len(issued["briefs"])
    return issued, [f"{ctx.today:%Y%m%d}-{start + i + 1:02d}" for i in range(count)]


def size_of(ctx, override=None):
    spec = (ctx.bp.get("unit") or {}).get("size") or {}
    value = override if override is not None else ctx.profile().get("size", spec.get("default"))
    return {"value": value, "unit": spec.get("unit")}


def nudge(ctx, note):
    """Move size and depth preferences from the words in a rating note."""
    prof, changes, text = ctx.profile(), {}, (note or "").lower()
    spec = (ctx.bp.get("unit") or {}).get("size") or {}
    for field, sign, words in NUDGES:
        if not any(word in text for word in words):
            continue
        if field == "depth":
            new = max(-2, min(2, int(prof.get("depth", 0)) + sign))
        else:
            old = prof.get("size", spec.get("default"))
            if not isinstance(old, (int, float)):
                continue
            new = old * (1 + 0.12 * sign)
            if isinstance(spec.get("default", old), int) and isinstance(old, int):
                new = round(new) if round(new) != old else old + sign
            else:
                new = round(new, 1)
            new = max(spec.get("min", new), min(spec.get("max", new), new))
        if new != prof.get(field):
            changes[field] = {"from": prof.get(field), "to": new}
            prof[field] = new
    if changes:
        ctx.save_profile()
    return changes


def activity_days(ctx):
    days = {row.get("date") for row in ctx.history()}
    days |= {row.get("date") for row in read_jsonl(ctx.path("reviews.jsonl"))}
    days |= {str(row.get("at", ""))[:10] for row in ctx.entries()}
    return {parse_date(d) for d in days if d}


def streak_info(ctx):
    days = activity_days(ctx)
    active_today = ctx.today in days
    cursor = ctx.today if active_today else ctx.today - timedelta(days=1)
    current = 0
    while cursor in days:
        current += 1
        cursor -= timedelta(days=1)
    longest = run = 0
    previous = None
    for day in sorted(days):
        run = run + 1 if previous and (day - previous).days == 1 else 1
        longest, previous = max(longest, run), day
    return {"current": current, "longest": longest, "active_today": active_today,
            "days_active": len(days)}


def due_cards(ctx, limit=None):
    """Reviewed cards that are due, then new cards up to today's allowance."""
    cards = ctx.cards()["cards"]
    today = ctx.today.isoformat()
    due = sorted((c for c in cards if c.get("seen") and c.get("due") and c["due"] <= today),
                 key=lambda c: (c["due"], c["box"], c["id"]))
    introduced = sum(1 for c in cards if c.get("first_seen") == today)
    allowance = max(0, int(ctx.profile().get("new_per_day", 10)) - introduced)
    new = [c for c in cards if not c.get("seen")][:allowance]
    if limit is not None:
        due = due[:limit]
        new = new[:max(0, limit - len(due))]
    return due, new


def review_window(ctx, period, end=None):
    if period not in PERIOD_DAYS:
        raise Fail("period must be week or month")
    days = PERIOD_DAYS[period]
    end = end or ctx.today
    start = end - timedelta(days=days - 1)
    return days, start, end


def review_due(ctx):
    """Is a ledger review due today? Returns (due, period, last_review, next_due)."""
    period = ctx.profile().get("review_period", "week")
    days = PERIOD_DAYS.get(period, 7)
    last = parse_date((ctx.meta().get("last_review") or {}).get(period))
    entries = ctx.entries()
    if last:
        next_due = last + timedelta(days=days)
    elif entries:
        first = min(parse_date(e["at"]) for e in entries)
        next_due = first + timedelta(days=days - 1)
    else:
        return False, period, None, None
    return ctx.today >= next_due, period, last, next_due


def open_jobs(ctx):
    return [j for j in ctx.jobs() if j.get("status") == "open"]


def job_brief(job):
    return {"job_id": job["id"], "status": job["status"], "preset": job.get("preset"),
            "inputs": [i["path"] for i in job["inputs"]], "workdir": job.get("workdir"),
            "created": job.get("created")}


# ---------------------------------------------------------------- commands: every loop

def cmd_init(ctx, args):
    created = not ctx.path("profile.json").exists()
    prof = ctx.profile()
    if getattr(args, "lang", None):
        prof["language"] = args.lang
    for key, value in parse_pairs(args.set, "--set"):
        set_path(prof, key, parse_value(value))
    for name, weight in parse_pairs(args.interest, "--interest"):
        prof.setdefault("interests", {})[name] = clamp_weight(weight)
    ctx.save_profile()
    return {"ok": True, "created": created, "id": ctx.bp["id"], "loop": ctx.loop,
            "home": str(ctx.dir), "profile": prof}


def clamp_weight(text):
    try:
        return max(-1.0, min(1.0, float(text)))
    except (TypeError, ValueError):
        raise Fail(f"weight must be a number from -1 to 1, got {text!r}")


def cmd_profile(ctx, args):
    prof = ctx.profile()
    for key, value in parse_pairs(args.set, "--set"):
        set_path(prof, key, parse_value(value))
    if args.set:
        ctx.save_profile()
    out = {"profile": prof, "home": str(ctx.dir)}
    if args.caps:
        caps = read_json(args.caps)
        if not isinstance(caps, dict):
            raise Fail(f"no capability JSON at {args.caps}")
        write_json(ctx.path("caps.json"), caps)
        out["caps_saved"] = True
    out["caps"] = read_json(ctx.path("caps.json"))
    return out


def cmd_interest(ctx, args):
    prof = ctx.profile()
    weight = clamp_weight(args.weight)
    prof.setdefault("interests", {})[args.name] = weight
    ctx.save_profile()
    return {"ok": True, "interest": args.name, "weight": weight, "never": weight <= -1,
            "interests": prof["interests"]}


def cmd_queue_add(ctx, args):
    queue = ctx.queue()
    item = {"id": f"q{queue['next']:03d}", "text": args.text, "tag": args.tag,
            "status": "queued", "added": ctx.now()}
    queue["items"].append(item)
    queue["next"] += 1
    write_json(ctx.path("queue.json"), queue)
    return {"ok": True, "item": item, "waiting": sum(i["status"] == "queued" for i in queue["items"])}


def cmd_queue_list(ctx, args):
    return {"items": ctx.queue()["items"]}


def cmd_queue_drop(ctx, args):
    queue = ctx.queue()
    kept = [i for i in queue["items"] if i["id"] != args.id]
    if len(kept) == len(queue["items"]):
        raise Fail(f"no queue item {args.id}")
    queue["items"] = kept
    write_json(ctx.path("queue.json"), queue)
    return {"ok": True, "dropped": args.id, "items": kept}


def cmd_plan(ctx, args):
    planner = {"coach": plan_coach, "ledger": plan_ledger, "studio": plan_studio}.get(ctx.loop, plan_feed)
    out = {"id": ctx.bp["id"], "loop": ctx.loop, "date": ctx.today.isoformat()}
    out.update(planner(ctx, args))
    out.update(resolve_stages(ctx))
    out["checks"] = ctx.t(ctx.bp.get("checks") or [])
    return out


def plan_feed(ctx, args):
    count = args.n if args.n is not None else int(ctx.profile().get("per_day", 1))
    if count < 1:
        raise Fail("--n must be at least 1")
    picks, queue = pick_topics(ctx, count)
    issued, ids = issue_ids(ctx, count)
    unit = ctx.bp.get("unit") or {}
    history = ctx.history()
    briefs = []
    for unit_id, pick in zip(ids, picks):
        recent = [h.get("title") for h in history if pick["topic"] and h.get("topic") == pick["topic"]][-5:]
        brief = {"unit_id": unit_id, "topic": pick["topic"], "source": pick["source"],
                 "why": why(ctx, pick), "unit": ctx.t(unit.get("name")), "format": unit.get("format"),
                 "size": size_of(ctx, args.size), "depth": ctx.profile().get("depth", 0),
                 "avoid_repeating": recent}
        if pick["source"] == "queue":
            brief["request"] = pick["request"]
            for item in queue["items"]:
                if item["id"] == pick["queue_id"]:
                    item.update(status="planned", unit_id=unit_id)
        briefs.append(brief)
    issued["briefs"].extend(briefs)
    write_json(ctx.plan_file(), issued)
    if any(p["source"] == "queue" for p in picks):
        write_json(ctx.path("queue.json"), queue)
    return {"briefs": briefs}


def plan_coach(ctx, args):
    due, new = due_cards(ctx, args.n)
    issued, ids = issue_ids(ctx, 1)
    brief = {"unit_id": ids[0], "unit": ctx.t((ctx.bp.get("unit") or {}).get("name")),
             "due": due, "new": new, "counts": {"due": len(due), "new": len(new)},
             "size": size_of(ctx, args.size), "depth": ctx.profile().get("depth", 0),
             "streak": streak_info(ctx),
             "why": ctx.say(f"{len(due)} card(s) are due for review and {len(new)} new one(s) fit today.",
                            f"今天有 {len(due)} 张卡到期复习，可以再学 {len(new)} 张新卡。")}
    issued["briefs"].append({"unit_id": ids[0], "due": [c["id"] for c in due],
                             "new": [c["id"] for c in new]})
    write_json(ctx.plan_file(), issued)
    return {"briefs": [brief]}


def plan_ledger(ctx, args):
    due, period, last, next_due = review_due(ctx)
    days, start, end = review_window(ctx, period)
    review = {"period": period, "due": due, "last_review": last.isoformat() if last else None,
              "next_due": next_due.isoformat() if next_due else None,
              "window": {"start": start.isoformat(), "end": end.isoformat()},
              "entries_in_window": sum(start <= parse_date(e["at"]) <= end for e in ctx.entries())}
    briefs = []
    if due:
        issued, ids = issue_ids(ctx, 1)
        briefs.append({"unit_id": ids[0], "unit": ctx.t((ctx.bp.get("unit") or {}).get("name")),
                       "period": period, "window": review["window"],
                       "why": ctx.say(f"A {period} of entries is ready to review.",
                                      "这一期的记录够了，可以做回顾。")})
        issued["briefs"].extend(briefs)
        write_json(ctx.plan_file(), issued)
    return {"briefs": briefs, "review": review}


def plan_studio(ctx, args):
    return {"briefs": [], "open_jobs": [job_brief(j) for j in open_jobs(ctx)]}


def find_brief(ctx, unit_id):
    day = parse_date(f"{unit_id[:4]}-{unit_id[4:6]}-{unit_id[6:8]}") if re.match(r"\d{8}-", unit_id) else None
    for brief in (ctx.issued(day)["briefs"] if day else []):
        if brief.get("unit_id") == unit_id:
            return brief
    return {}


def cmd_log(ctx, args):
    brief = find_brief(ctx, args.unit_id)
    row = {"unit_id": args.unit_id, "date": ctx.today.isoformat(), "title": args.title,
           "topic": args.topic or brief.get("topic"), "summary": args.summary,
           "files": [str(Path(f)) for f in args.file or []],
           "tags": dict(parse_pairs(args.tag, "--tag")), "logged_at": ctx.now()}
    append_jsonl(ctx.path("history.jsonl"), row)
    queue = ctx.queue()
    kept = [i for i in queue["items"] if i.get("unit_id") != args.unit_id]
    if len(kept) != len(queue["items"]):
        queue["items"] = kept
        write_json(ctx.path("queue.json"), queue)
    return {"ok": True, "logged": row, "delivered": len(ctx.history()),
            "missing_files": [f for f in row["files"] if not Path(f).exists()]}


def cmd_rate(ctx, args):
    if not 1 <= args.stars <= 5:
        raise Fail("stars must be 1 to 5")
    history = ctx.history()
    if args.unit_id == "last":
        if not history:
            raise Fail("nothing has been logged yet")
        entry = history[-1]
    else:
        entry = next((h for h in reversed(history) if h["unit_id"] == args.unit_id), None)
        entry = entry or {"unit_id": args.unit_id, "topic": find_brief(ctx, args.unit_id).get("topic")}
    row = {"unit_id": entry["unit_id"], "stars": args.stars, "note": args.note,
           "topic": entry.get("topic"), "tags": entry.get("tags") or {},
           "date": ctx.today.isoformat()}
    append_jsonl(ctx.path("ratings.jsonl"), row)
    changes = nudge(ctx, args.note)
    arm = arms(ctx).get(row["topic"]) if row["topic"] else None
    return {"ok": True, "rated": row, "arm": arm, "tuned": changes,
            "size": ctx.profile().get("size"), "depth": ctx.profile().get("depth")}


def cmd_stats(ctx, args):
    ratings, cards, jobs = ctx.ratings(), ctx.cards()["cards"], ctx.jobs()
    table = arms(ctx)
    dims = {}
    for dim in (ctx.bp.get("state") or {}).get("arms") or []:
        for row in ratings:
            value = (row.get("tags") or {}).get(dim)
            if value is None:
                continue
            cell = dims.setdefault(dim, {}).setdefault(str(value), {"n": 0, "stars": 0})
            cell["n"] += 1
            cell["stars"] += row["stars"]
    for cells in dims.values():
        for cell in cells.values():
            cell["mean_stars"] = round(cell.pop("stars") / cell["n"], 2)
    boxes = {}
    for card in cards:
        key = "new" if not card.get("seen") else f"box{card['box']}"
        boxes[key] = boxes.get(key, 0) + 1
    return {"id": ctx.bp["id"], "loop": ctx.loop, "delivered": len(ctx.history()),
            "ratings": len(ratings),
            "mean_stars": round(sum(r["stars"] for r in ratings) / len(ratings), 2) if ratings else None,
            "arms": [dict(topic=k, **{f: v[f] for f in ("weight", "n", "mean", "alpha", "beta")},
                          learned=bool(v.get("learned")))
                     for k, v in sorted(table.items(), key=lambda kv: -kv[1]["mean"])],
            "tags": dims, "size": ctx.profile().get("size"), "depth": ctx.profile().get("depth"),
            "streak": streak_info(ctx), "cards": {"total": len(cards), "by_box": boxes},
            "entries": len(ctx.entries()),
            "jobs": {"open": sum(j["status"] == "open" for j in jobs), "total": len(jobs)}}


def cmd_today(ctx, args):
    """One call for a scheduler: what is due now, and which commands to run next."""
    beat = rhythm(ctx)
    issued = [b["unit_id"] for b in ctx.issued()["briefs"]]
    history = ctx.history()
    logged = {h["unit_id"] for h in history}
    rated = {r["unit_id"] for r in ctx.ratings()}
    waiting = sum(i.get("status", "queued") == "queued" for i in ctx.queue()["items"])
    out = {"id": ctx.bp["id"], "loop": ctx.loop, "date": ctx.today.isoformat(), "rhythm": beat,
           "pending_units": [u for u in issued if u not in logged], "queue_waiting": waiting,
           "unrated": [h["unit_id"] for h in history if h["unit_id"] not in rated][-3:],
           "streak": streak_info(ctx), "briefs_needed": 0, "next": []}
    if ctx.loop in ("feed", "guide"):
        want = int(ctx.profile().get("per_day", 1)) if beat["due_today"] else 0
        out["briefs_needed"] = max(want - len(issued), waiting, 0)
        if out["briefs_needed"]:
            out["next"].append(f"plan --n {out['briefs_needed']}")
    elif ctx.loop == "coach":
        due, new = due_cards(ctx)
        out.update(cards_due=len(due), new_available=len(new))
        if (due or new) and not issued:
            out["briefs_needed"] = 1
            out["next"].append("plan")
    elif ctx.loop == "ledger":
        due, period, last, next_due = review_due(ctx)
        out["review"] = {"due": due, "period": period, "last_review": last.isoformat() if last else None,
                         "next_due": next_due.isoformat() if next_due else None}
        if due:
            out["briefs_needed"] = 0 if issued else 1
            out["next"].append(f"review --period {period}")
    else:
        out["open_jobs"] = [job_brief(j) for j in open_jobs(ctx)]
        out["next"] += [f"job done {j['job_id']} --output ..." for j in out["open_jobs"]]
    out["next"] += [f"log {u} --title ..." for u in out["pending_units"]]
    out["next"] += [f"rate {u} <1-5>" for u in out["unrated"]]
    out["nothing_due"] = not out["next"]
    return out


def cmd_streak(ctx, args):
    return streak_info(ctx)


def cmd_export(ctx, args):
    plans = {}
    if ctx.path("plans").is_dir():
        plans = {p.stem: read_json(p) for p in sorted(ctx.path("plans").glob("*.json"))}
    return {"blueprint_id": ctx.bp["id"], "exported_at": ctx.now(), "profile": ctx.profile(),
            "caps": read_json(ctx.path("caps.json")), "meta": ctx.meta(), "queue": ctx.queue(),
            "plans": plans, "history": ctx.history(),
            "ratings": read_jsonl(ctx.path("ratings.jsonl")), "cards": ctx.cards(),
            "reviews": read_jsonl(ctx.path("reviews.jsonl")), "entries": ctx.entries(),
            "jobs": ctx.jobs()}


def cmd_reset(ctx, args):
    if not args.yes:
        raise Fail("reset deletes all state for this app; repeat with --yes")
    existed = ctx.dir.is_dir()
    if existed and ctx.dir.name == ctx.bp["id"]:
        shutil.rmtree(ctx.dir)
    return {"ok": True, "removed": str(ctx.dir) if existed else None}


# ---------------------------------------------------------------- commands: coach

def new_card(store, front, back, tag, source, today):
    card = {"id": f"c{store['next']:04d}", "front": front, "back": back, "tag": tag,
            "source": source, "box": 0, "due": None, "seen": False, "reps": 0, "lapses": 0,
            "added": today.isoformat()}
    store["cards"].append(card)
    store["next"] += 1
    return card


def cmd_card_add(ctx, args):
    store = ctx.cards()
    if any(c["front"] == args.front for c in store["cards"]):
        raise Fail("a card with this front already exists")
    card = new_card(store, args.front, args.back, args.tag, args.source, ctx.today)
    write_json(ctx.path("cards.json"), store)
    return {"ok": True, "card": card, "total": len(store["cards"])}


def read_card_rows(path):
    path = Path(path)
    if not path.exists():
        raise Fail(f"no file at {path}")
    if path.suffix.lower() == ".json":
        data = read_json(path)
        rows = data.get("cards", []) if isinstance(data, dict) else data
        return [r for r in rows if isinstance(r, dict)]
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        cells = line.split("\t")
        if len(cells) >= 2:
            rows.append({"front": cells[0].strip(), "back": cells[1].strip(),
                         "tag": cells[2].strip() if len(cells) > 2 else None})
    return rows


def cmd_card_import(ctx, args):
    store = ctx.cards()
    seen = {c["front"] for c in store["cards"]}
    added = skipped = 0
    for row in read_card_rows(args.file):
        front, back = row.get("front"), row.get("back")
        if not front or not back or front in seen:
            skipped += 1
            continue
        new_card(store, front, back, row.get("tag"), row.get("source") or Path(args.file).name, ctx.today)
        seen.add(front)
        added += 1
    write_json(ctx.path("cards.json"), store)
    return {"ok": True, "added": added, "skipped": skipped, "total": len(store["cards"])}


def cmd_due(ctx, args):
    due, new = due_cards(ctx, args.n)
    return {"date": ctx.today.isoformat(), "due": due, "new": new,
            "counts": {"due": len(due), "new": len(new)}}


def cmd_grade(ctx, args):
    store = ctx.cards()
    card = next((c for c in store["cards"] if c["id"] == args.card_id), None)
    if card is None:
        raise Fail(f"no card {args.card_id}")
    first = not card.get("seen")
    box = card["box"]
    if args.grade == "again":
        box, card["lapses"] = 0, card["lapses"] + (0 if first else 1)
    elif args.grade == "good" and not first:
        box = min(box + 1, len(BOXES) - 1)
    elif args.grade == "easy":
        box = min(box + (1 if first else 2), len(BOXES) - 1)
    card.update(box=box, seen=True, reps=card["reps"] + 1, last=ctx.today.isoformat(),
                due=(ctx.today + timedelta(days=BOXES[box])).isoformat())
    if first:
        card["first_seen"] = ctx.today.isoformat()
    write_json(ctx.path("cards.json"), store)
    append_jsonl(ctx.path("reviews.jsonl"), {"card": card["id"], "grade": args.grade,
                                             "box": box, "date": ctx.today.isoformat()})
    due, new = due_cards(ctx)
    return {"ok": True, "card": card, "interval_days": BOXES[box],
            "remaining": {"due": len(due), "new": len(new)}, "streak": streak_info(ctx)}


# ---------------------------------------------------------------- commands: ledger

def cmd_add(ctx, args):
    at = args.at or ctx.now()
    parse_date(at)
    row = {"id": f"e{len(ctx.entries()) + 1:04d}", "kind": args.kind, "value": args.value,
           "unit": args.unit, "at": at, "note": args.note}
    append_jsonl(ctx.path("entries.jsonl"), row)
    return {"ok": True, "entry": row, "entries": len(ctx.entries())}


def summarise(entries, start, end):
    kinds = {}
    for entry in entries:
        if not start <= parse_date(entry["at"]) <= end:
            continue
        cell = kinds.setdefault(entry["kind"], {"count": 0, "sum": 0.0, "values": [], "unit": None})
        cell["count"] += 1
        cell["sum"] += entry["value"]
        cell["values"].append(entry["value"])
        cell["unit"] = entry.get("unit") or cell["unit"]
    for cell in kinds.values():
        values = cell.pop("values")
        cell.update(sum=round(cell["sum"], 4), mean=round(cell["sum"] / len(values), 4),
                    min=min(values), max=max(values))
    return kinds


def goal_check(goal, cell, days):
    """A goal is a number (daily target, at least) or {target, per, direction}."""
    if isinstance(goal, (int, float)):
        goal = {"target": goal}
    per, target = goal.get("per", "day"), float(goal["target"])
    total = cell["sum"] if cell else 0.0
    actual = {"day": total / days, "week": total * 7 / days, "total": total,
              "entry": cell["mean"] if cell else 0.0}.get(per, total / days)
    at_most = goal.get("direction") == "at_most"
    return {"target": target, "per": per, "direction": "at_most" if at_most else "at_least",
            "actual": round(actual, 4), "met": actual <= target if at_most else actual >= target}


def cmd_review(ctx, args):
    period = args.period or ctx.profile().get("review_period", "week")
    days, start, end = review_window(ctx, period, parse_date(args.end))
    prev_end = start - timedelta(days=1)
    prev_start = prev_end - timedelta(days=days - 1)
    entries = ctx.entries()
    current, previous = summarise(entries, start, end), summarise(entries, prev_start, prev_end)
    goals = ctx.profile().get("goals") or {}
    kinds = {}
    for kind in sorted(set(current) | set(previous) | set(goals)):
        cell = dict(current.get(kind) or {"count": 0, "sum": 0.0, "mean": None, "min": None,
                                           "max": None, "unit": (previous.get(kind) or {}).get("unit")})
        cell["daily_mean"] = round(cell["sum"] / days, 4)
        before = previous.get(kind)
        cell["previous"] = {k: before[k] for k in ("count", "sum", "mean")} if before else None
        if before:
            delta = round(cell["sum"] - before["sum"], 4)
            cell["change"] = {"sum": delta,
                              "pct": round(100 * delta / before["sum"], 1) if before["sum"] else None}
        if kind in goals:
            cell["goal"] = goal_check(goals[kind], current.get(kind), days)
        kinds[kind] = cell
    if not args.no_mark:
        meta = ctx.meta()
        meta.setdefault("last_review", {})[period] = end.isoformat()
        write_json(ctx.path("meta.json"), meta)
    return {"period": period, "days": days,
            "window": {"start": start.isoformat(), "end": end.isoformat()},
            "previous_window": {"start": prev_start.isoformat(), "end": prev_end.isoformat()},
            "entries": sum(c["count"] for c in current.values()), "kinds": kinds,
            "marked": not args.no_mark}


# ---------------------------------------------------------------- commands: studio

def file_record(path):
    path = Path(path).expanduser().resolve()
    if not path.is_file():
        raise Fail(f"no file at {path}")
    return {"path": str(path), "sha256": sha256(path), "bytes": path.stat().st_size}


def cmd_job_new(ctx, args):
    inputs = [file_record(p) for p in args.input]
    stamp = f"{ctx.today:%Y%m%d}"
    taken = [j["id"] for j in ctx.jobs() if j["id"].startswith(stamp)]
    job_id = f"{stamp}-j{len(taken) + 1:02d}"
    folder = ctx.path("jobs") / job_id
    (folder / "work").mkdir(parents=True, exist_ok=True)
    job = {"id": job_id, "status": "open", "preset": args.preset, "inputs": inputs, "outputs": [],
           "workdir": str(folder / "work"), "created": ctx.now(),
           "rule": "Originals are never modified. Write results to new paths."}
    write_json(folder / "manifest.json", job)
    return {"ok": True, "job": job}


def cmd_job_done(ctx, args):
    manifest = ctx.path("jobs") / args.job_id / "manifest.json"
    job = read_json(manifest)
    if job is None:
        raise Fail(f"no job {args.job_id}")
    outputs = [file_record(p) for p in args.output]
    originals = {i["path"] for i in job["inputs"]}
    clash = [o["path"] for o in outputs if o["path"] in originals]
    if clash:
        raise Fail("outputs must not overwrite inputs: " + ", ".join(clash))
    changed = [i["path"] for i in job["inputs"]
               if not Path(i["path"]).is_file() or sha256(i["path"]) != i["sha256"]]
    job.update(status="done", outputs=outputs, finished=ctx.now(), originals_changed=changed)
    write_json(manifest, job)
    return {"ok": True, "job": job, "originals_intact": not changed}


def cmd_job_list(ctx, args):
    jobs = open_jobs(ctx) if args.open else ctx.jobs()
    return {"jobs": jobs, "open": sum(j["status"] == "open" for j in jobs)}


# ---------------------------------------------------------------- CLI

class JsonParser(argparse.ArgumentParser):
    def error(self, message):
        sys.stderr.write(json.dumps({"error": message, "usage": self.format_usage().strip()}) + "\n")
        sys.exit(2)


def build_parser():
    common = argparse.ArgumentParser(add_help=False)
    skip = argparse.SUPPRESS
    common.add_argument("--blueprint", default=skip, metavar="PATH", help="blueprint.json to use")
    common.add_argument("--home", default=skip, metavar="DIR", help="state root (default ~/.anyapp)")
    common.add_argument("--lang", default=skip, choices=("en", "zh"), help="language of engine text")
    common.add_argument("--date", default=skip, metavar="YYYY-MM-DD", help="pretend today is this date")
    common.add_argument("--seed", default=skip, type=int, help="seed for repeatable picks")

    parser = JsonParser(prog="app.py", parents=[common], description=__doc__,
                        formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")

    def add(parent, name, fn, text):
        sp = parent.add_parser(name, parents=[common], help=text, description=text)
        sp.set_defaults(fn=fn)
        return sp

    def group(name, text):
        sp = sub.add_parser(name, help=text, description=text)
        return sp.add_subparsers(dest=name + "_command", metavar="ACTION", required=True)

    sp = add(sub, "init", cmd_init, "create the profile from blueprint defaults (safe to repeat)")
    sp.add_argument("--set", action="append", metavar="KEY=VALUE", help="profile value, dotted keys allowed")
    sp.add_argument("--interest", action="append", metavar="NAME=WEIGHT", help="interest from -1 to 1")
    sp = add(sub, "profile", cmd_profile, "show or change the profile; store a capability probe")
    sp.add_argument("--set", action="append", metavar="KEY=VALUE")
    sp.add_argument("--caps", metavar="FILE", help="capability JSON from `kit.py caps`")
    sp = add(sub, "interest", cmd_interest, "set how much the person wants a topic (-1 = never)")
    sp.add_argument("name")
    sp.add_argument("weight")

    queue = group("queue", "explicit requests, served before anything else")
    sp = add(queue, "add", cmd_queue_add, "queue one request")
    sp.add_argument("text")
    sp.add_argument("--tag", help="topic this request counts toward")
    add(queue, "list", cmd_queue_list, "show the queue")
    add(queue, "drop", cmd_queue_drop, "remove a request").add_argument("id")

    sp = add(sub, "plan", cmd_plan, "briefs for the next unit(s) with stages and checks")
    sp.add_argument("--n", type=int, help="how many units (coach: card limit)")
    sp.add_argument("--size", type=float, help="override the unit size for this plan")
    sp = add(sub, "log", cmd_log, "record a delivered unit")
    sp.add_argument("unit_id")
    sp.add_argument("--title", required=True)
    sp.add_argument("--file", action="append", metavar="PATH")
    sp.add_argument("--summary")
    sp.add_argument("--topic")
    sp.add_argument("--tag", action="append", metavar="KEY=VALUE", help="extra dimension, e.g. length=long")
    sp = add(sub, "rate", cmd_rate, "rate a unit 1-5; notes tune size and depth")
    sp.add_argument("unit_id", help="a unit id, or `last`")
    sp.add_argument("stars", type=int)
    sp.add_argument("--note")
    add(sub, "stats", cmd_stats, "what has been learned so far")
    add(sub, "today", cmd_today, "what is due now, for a scheduler")
    add(sub, "streak", cmd_streak, "days in a row with activity")
    add(sub, "export", cmd_export, "all state as one JSON object")
    add(sub, "reset", cmd_reset, "delete all state for this app").add_argument("--yes", action="store_true")

    card = group("card", "coach: add material to practise")
    sp = add(card, "add", cmd_card_add, "add one card")
    sp.add_argument("--front", required=True)
    sp.add_argument("--back", required=True)
    sp.add_argument("--tag")
    sp.add_argument("--source")
    add(card, "import", cmd_card_import, "import cards from TSV or JSON").add_argument("file")
    add(sub, "due", cmd_due, "coach: cards to review now").add_argument("--n", type=int)
    sp = add(sub, "grade", cmd_grade, "coach: record how a card went")
    sp.add_argument("card_id")
    sp.add_argument("grade", choices=("again", "hard", "good", "easy"))

    sp = add(sub, "add", cmd_add, "ledger: record one entry")
    sp.add_argument("--kind", required=True)
    sp.add_argument("--value", required=True, type=float)
    sp.add_argument("--unit")
    sp.add_argument("--at", metavar="ISO", help="date or date-time (default now)")
    sp.add_argument("--note")
    sp = add(sub, "review", cmd_review, "ledger: totals for a period against the one before and goals")
    sp.add_argument("--period", choices=tuple(PERIOD_DAYS))
    sp.add_argument("--end", metavar="YYYY-MM-DD")
    sp.add_argument("--no-mark", action="store_true", help="peek without recording the review")

    job = group("job", "studio: one piece of work on the person's files")
    sp = add(job, "new", cmd_job_new, "open a job and fingerprint its inputs")
    sp.add_argument("--input", nargs="+", required=True, metavar="PATH")
    sp.add_argument("--preset")
    sp = add(job, "done", cmd_job_done, "close a job and check originals are intact")
    sp.add_argument("job_id")
    sp.add_argument("--output", nargs="+", required=True, metavar="PATH")
    add(job, "list", cmd_job_list, "show jobs").add_argument("--open", action="store_true")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "fn", None):
        parser.error("choose a command (see --help)")
    try:
        result = args.fn(Ctx(args), args)
    except Fail as exc:
        sys.stderr.write(json.dumps({"error": str(exc)}, ensure_ascii=False) + "\n")
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
