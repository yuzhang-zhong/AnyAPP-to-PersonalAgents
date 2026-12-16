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
  keys                                   every profile key this skill reads, with examples
  profile [--set k=v] [--caps FILE]      show or change settings; store a capability probe
  interest NAME WEIGHT                   -1 never, 0..1 how large a share
  queue add TEXT [--tag T] | list | drop ID      explicit requests, served first
  series set TOPIC --title T --episode E... [--from N] | list | drop TOPIC
                                         an outline for a topic: each brief then says which
                                         episode it is, what came before and what comes next
  plan [--n N] [--more N] [--ask TEXT] [--size S] [--show] [--dry-run]
                                         briefs for the next unit(s). Safe to repeat: units that are
                                         planned and not yet logged come back with the same ids
  drop UNIT_ID                           remove a planned unit that will not be made
  log UNIT_ID --title T [--file P]... [--summary S] [--topic X] [--tag k=v]
  rate UNIT_ID|last STARS [--note TEXT]  1-5 stars; "too long" and the like tune size and depth,
                                         every other note is shown in the next briefs
  stats | today | streak | export | reset --yes
Engine (every loop has one; see `engine`)
  rank [FILE.json] [--n N] [--since DATE]   feed: recommender; coach: recall by half-life regression;
                                         studio: style bandit; ledger: anomalies and trends;
                                         guide: options on weighted criteria
  pick ITEM_ID                           the person chose this from the last rank; the engine learns
  engine                                 the algorithm, its lineage and what it has learned
  graph [--format json|mermaid|dot]      the loop as a graph with its feedback cycle
Coach loops (spaced review, Leitner boxes 1/2/4/7/15/30 days)
  card add --front F --back B [--example E] [--tag T] [--source S] [--unverified] | card import FILE [--max-words N]
  due [--n N] | grade CARD_ID again|hard|good|easy
Ledger loops
  add --kind K --value V [--unit U] [--also UNIT=VALUE]... [--at ISO] [--note TEXT]
  import FILE.csv [--at-column C] [--value-column C | --value V] [--kind-column C | --kind K]
         [--note-column C] [--unit U] [--also-column UNIT=C]... [--where C=TEXT]... [--skip REGEX]...
         [--negate] [--date-order mdy|dmy] [--dry-run]
                                         every row of an export at once; rows already in the
                                         ledger are left out, and the sums show nothing was lost
  review [--period week|month|year] [--end DATE] [--no-mark]
  recurring [--kind K]... [--since DATE] [--min 3] [--tolerance 0.15] [--out FILE.csv]
                                         charges from one merchant at a steady interval: amount,
                                         interval, next expected date and cost per year
  progress NEXT.json [--kind K]... [--cap 10] [--hard 8] [--end DATE]
           [--last MIN] [--effort N] [--missed N] [--dry-run]
                                         checks a training plan against the week before: at most
                                         10 percent more minutes, and no more at all after a hard
                                         week or a missed session
Studio loops
  job new --input P... [--preset P] | job done JOB_ID --output P... [--index FILE.csv] | job list [--open]

Global flags (before or after the command): --blueprint PATH --home DIR
--lang en|zh --date YYYY-MM-DD --seed N (the last two make runs repeatable).
"""
import argparse
import bisect
import copy
import hashlib
import json
import math
import os
import random
import re
import shutil
import statistics
import sys
import tempfile
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

LOOPS = ("feed", "coach", "studio", "ledger", "guide")
BOXES = (1, 2, 4, 7, 15, 30)  # Leitner intervals in days
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
LANG_KEY = re.compile(r"[a-z]{2}(?:-[A-Za-z]{2,4})?")
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
ZH_DAYS = "一二三四五六日"
PERIODS = ("week", "month", "year")
DAY_NAMES = ("mon(?:day)?", "tue(?:s|sday)?", "wed(?:nesday)?", "thu(?:r|rs|rsday)?", "fri(?:day)?",
             "sat(?:urday)?", "sun(?:day)?")
# Profile keys the engine itself reads: key -> (loops, meaning en, meaning zh, example)
KEYS = (
    ("language", LOOPS, "Language of the engine's own sentences and of what gets made.",
     "引擎自己的句子和成品用的语言。", "language=zh"),
    ("rhythm", LOOPS, "When the loop runs: daily HH:MM, weekdays HH:MM, weekly sun HH:MM, monthly 1 HH:MM.",
     "什么时候跑：每天 07:30、工作日 07:30、每周日 20:00、每月1号 09:00。", "rhythm=\"weekly sun 20:00\""),
    ("size", LOOPS, "Size of one unit, in the unit the blueprint names (see `plan`).",
     "一份成品的大小，单位由蓝图决定（见 `plan` 的输出）。", "size=12"),
    ("depth", LOOPS, "-2 easiest .. 2 hardest; moved by rating notes such as \"too hard\".",
     "-2 最浅 .. 2 最深；评价里写「太难」「太浅」会自动调整。", "depth=1"),
    ("style", LOOPS, "Free text on how it should sound or look; copied into every brief.",
     "风格要求，随便写；每份任务单都会带上。", "style=\"two hosts, plain words, no jargon\""),
    ("hosts", ("feed", "guide"), "Voices or presenters, a number or a list; copied into every brief.",
     "主持人或声音，写数量或名单；每份任务单都会带上。", "hosts=2"),
    ("topic_depth", ("feed", "guide"),
     "Topic -> depth (-2..2) for that topic alone. A note such as \"too hard\" on a rating moves the depth of "
     "that unit's topic only; topics with no entry use `depth`.",
     "主题 -> 只对这个主题生效的深浅（-2..2）。评价里写「太难」「太浅」只调整那一份成品所属主题的深浅；"
     "没有单独设置的主题用 `depth`。", "topic_depth.physics=-1"),
    ("per_day", ("feed", "guide"), "Units per day the loop is due.", "到期当天做几份。", "per_day=1"),
    ("interests", ("feed", "guide"), "Topic -> weight. -1 never, 0..1 how large a share. Use `interest`.",
     "主题 -> 权重。-1 永不出现，0..1 表示占比。用 `interest` 命令改。", "interests.history=0.8"),
    ("new_per_day", ("coach",), "New cards introduced per day; the rest wait.", "每天新学几张卡，多的排到后面。",
     "new_per_day=8"),
    ("review_period", ("ledger",), "week, month or year.", "week、month 或 year。", "review_period=month"),
    ("rank", LOOPS, "Engine settings: half_life_days (feed: how fast a candidate goes stale, default 3), "
     "diversity (feed: 0..1, how hard re-ranking spreads topics, default 0.3), z (ledger: alert threshold, default 3.5).",
     "引擎设置：half_life_days（feed：候选多快变旧，默认 3）、diversity（feed：0..1，重排时多分散主题，默认 0.3）、"
     "z（ledger：异常提醒的阈值，默认 3.5）。", "rank.half_life_days=7"),
    ("criteria", ("guide",), "Criterion -> {weight, better: higher|lower, min, max}; min and max are hard limits. "
     "`rank OPTIONS.json` scores options on them and `pick` learns the weights.",
     "标准 -> {weight, better: higher|lower, min, max}；min、max 是硬性限制。`rank OPTIONS.json` 按它们给选项打分，"
     "`pick` 会学习权重。", "criteria.price={\"weight\": 0.4, \"better\": \"lower\", \"max\": 300}"),
    ("goals", ("ledger",), "Kind -> number (daily target) or {target, per: day|week|total|entry, direction}.",
     "类别 -> 数字（每日目标）或 {target, per: day|week|total|entry, direction}。",
     "goals.run={\"target\": 20, \"per\": \"week\"}"),
)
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
        lang = self._lang or (self.bp.get("lang") if self.bp.get("lang") in ("en", "zh") else None) or "en"
        prof = {"language": lang, "interests": {}, "size": size.get("default"),
                "depth": 0, "per_day": 1, "new_per_day": 10, "goals": {},
                "review_period": "week", "created": self.today.isoformat()}
        prof.update(copy.deepcopy((self.bp.get("state") or {}).get("profile") or {}))
        beat = (self.bp.get("rhythm") or {}).get("default")
        if isinstance(beat, dict) and beat.get(lang):
            prof["rhythm"] = beat[lang]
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

def parse_rhythm(text):
    """Read "weekly sun 20:00", "every Sunday", "工作日 07:30" or "每月1号 09:00" into its parts."""
    text = str(text or "").lower().strip()
    clock = re.search(r"(?<![\d:])\d{1,2}:\d{2}(?![\d:])", text)
    rest = text.replace(clock.group(0), " ") if clock else text
    named = [i for i, name in enumerate(DAY_NAMES) if re.search(rf"\b{name}s?\b", rest)]
    named += [i for i, c in enumerate(ZH_DAYS) if any(w + c in rest for w in ("周", "星期", "礼拜"))]
    if any(w in rest for w in ("周天", "星期天", "礼拜天")):
        named.append(6)
    kind, month_day = None, None
    if "weekday" in rest or "工作日" in rest:
        kind = "weekdays"
    elif "month" in rest or "每月" in rest:
        number = re.search(r"\d{1,2}", rest)
        kind, month_day = "monthly", min(28, max(1, int(number.group(0)))) if number else 1
    elif named or "week" in rest or "每周" in rest:
        kind, named = "weekly", sorted(set(named)) or [0]
    elif any(w in rest for w in ("daily", "every day", "everyday", "each day", "每天", "每日", "天天")) \
            or (clock and not rest.strip(" ,，at@")):
        kind = "daily"
    return {"kind": kind, "days": named if kind == "weekly" else [], "month_day": month_day,
            "at": clock.group(0) if clock else None}


def rhythm(ctx):
    """When this loop wants to run, read from the profile or the blueprint."""
    spec = ctx.bp.get("rhythm") or {}
    text = str(ctx.profile().get("rhythm") or ctx.t(spec.get("default")) or "")
    trigger = spec.get("trigger") or ("schedule" if text else "on-demand")
    beat = parse_rhythm(text)
    weekday, due = ctx.today.weekday(), False
    if trigger == "schedule":
        if beat["kind"] == "weekdays":
            due = weekday < 5
        elif beat["kind"] == "monthly":
            due = ctx.today.day == beat["month_day"]
        elif beat["kind"] == "weekly":
            due = weekday in beat["days"]
        else:
            due = True
    return {"trigger": trigger, "text": text.lower(), "kind": beat["kind"], "due_today": due,
            "at": beat["at"], "weekday": beat["days"][0] if beat["kind"] == "weekly" else None}


def rhythm_note(ctx, beat=None):
    """One sentence to pass on when the loop wants a schedule and this host has none."""
    beat = beat or rhythm(ctx)
    caps = read_json(ctx.path("caps.json"))
    have = (caps or {}).get("caps", caps or {})
    if beat["trigger"] != "schedule" or caps is None or have.get("schedule"):
        return None
    return ctx.say("This host has no scheduler, so nothing runs by itself: it runs when you ask. "
                   "Say so once, and offer a calendar reminder instead.",
                   "这个环境没有定时器，不会自己按时运行，你叫它的时候才跑。跟对方说明一次，"
                   "可以改成给一个日历提醒。")


def stage_after(stages, i):
    """The stages that must finish before stage i starts: its `after` list, or else the stage before it."""
    if "after" in stages[i]:
        return list(stages[i]["after"] or [])
    return [stages[i - 1].get("id")] if i > 0 else []


def stage_backs(stage):
    back = stage.get("back")
    return [] if back is None else (back if isinstance(back, list) else [back])


def stage_ancestors(stages):
    """For each stage id, every stage that leads to it."""
    up = {}
    for i, stage in enumerate(stages):
        found = set()
        for a in stage_after(stages, i):
            found |= {a} | up.get(a, set())
        up[stage.get("id")] = found
    return up


def stage_waves(stages):
    """Stages grouped into waves: everything in a wave can run at the same time once the waves before are done."""
    level = {}
    for i, stage in enumerate(stages):
        level[stage["id"]] = 1 + max((level.get(a, 0) for a in stage_after(stages, i)), default=0)
    waves = {}
    for stage in stages:
        waves.setdefault(level[stage["id"]], []).append(stage["id"])
    return [waves[k] for k in sorted(waves)]


def resolve_stages(ctx):
    """Blueprint stages with text resolved and missing capabilities turned into fallbacks."""
    caps = read_json(ctx.path("caps.json"))
    have = (caps or {}).get("caps", caps or {})
    stages, all_stages = [], ctx.bp.get("stages") or []
    for stage in all_stages:
        needs = list(stage.get("needs") or [])
        out = {"id": stage.get("id"), "do": ctx.t(stage.get("do")), "needs": needs, "degraded": False}
        i = len(stages)
        if "after" in stage or (i and stage_after(all_stages, i) != [all_stages[i - 1]["id"]]):
            out["after"] = stage_after(all_stages, i)
        if stage.get("when"):
            out["only_when"] = ctx.t(stage["when"])
        if stage.get("repeat"):
            out["repeat"] = {"until": ctx.t(stage["repeat"].get("until")), "max": stage["repeat"].get("max")}
        if stage.get("gate"):
            out["gate"] = gate_brief(ctx, stage)
        backs = [{"to": b.get("to"), "when": ctx.t(b.get("when"))} for b in stage_backs(stage)]
        if len(backs) == 1:
            out["back"] = backs[0]
        elif backs:
            out["back"] = backs
        missing = [n for n in needs if caps is not None and not have.get(n)]
        if missing:
            fallbacks = stage.get("fallback") or {}
            out["degraded"] = True
            out["missing"] = missing
            out["fallback"] = {n: ctx.t(fallbacks[n]) for n in missing if n in fallbacks}
            out["blocked"] = [n for n in missing if n not in fallbacks]
        stages.append(out)
    out = {"stages": stages, "caps_known": caps is not None,
           "degraded": any(s["degraded"] for s in stages)}
    waves = stage_waves(all_stages)
    if any(len(w) > 1 for w in waves):
        out["waves"] = waves
    gates = [dict(stage=s["id"], **s["gate"]) for s in stages if s.get("gate")]
    if gates:
        out["gates"] = gates
    learned = lessons(ctx)
    if learned:
        out["lessons"] = learned
    return out


TRUST_AFTER = 3          # streak policy only: approvals in a row before a taste gate stops asking
BACK_WINDOW_DAYS = 30

# When a taste gate may stop asking. The defaults come from tools/simulate.py (30,000 simulated rounds):
# a gate is skipped only while the recency-weighted chance that the person would change something is low,
# a skipped gate is still shown (the agent states what it assumed), and every few runs it asks anyway so a
# change of taste is caught. "streak" is the 2.23 rule, kept for comparison.
GATE_POLICY = {"mode": "adaptive", "decay": 0.85, "prior": 1.0, "max_off": 0.15, "min_answers": 3, "spot_every": 10,
               "trust_after": TRUST_AFTER}
# When repeated send-backs become a lesson, and how long a lesson lasts. Counted in runs, not days, so a skill
# used once a week learns as well as one used daily; a lesson stays while it keeps working.
LESSON_POLICY = {"window": "runs", "runs": 30, "keep_runs": 60, "days": BACK_WINDOW_DAYS, "min": 2}
ANSWERS = ("ok", "edit", "no", "missed")


def gate_rows(ctx, stage_id=None):
    rows = read_jsonl(ctx.path("gates.jsonl"))
    return [r for r in rows if stage_id is None or r.get("stage") == stage_id]


def off_chance(rows, decay, prior=1.0, prior_off=0.5):
    """Recency-weighted chance that the person changes what the agent proposes here (Beta prior)."""
    off = seen = 0.0
    weight = 1.0
    for row in reversed([r for r in rows if r.get("answer") in ANSWERS]):
        answer = row.get("answer")
        hit = {"ok": 0.0, "edit": 1.0, "no": 1.0, "missed": 2.0}[answer]
        off += weight * hit
        seen += weight * (2.0 if answer == "missed" else 1.0)
        weight *= decay
    return (off + prior * prior_off) / (seen + prior), seen


def runs_since_asked(ctx, rows):
    """Units delivered since the person last answered at this gate."""
    last = str(rows[-1].get("at", "")) if rows else ""
    return sum(1 for h in ctx.history() if str(h.get("logged_at") or h.get("date") or "") > last)


def gate_brief(ctx, stage):
    """What the person is asked at this stage, and whether they still need to be asked."""
    gate = stage["gate"]
    kind = gate.get("kind", "taste")
    rows = gate_rows(ctx, stage.get("id"))
    policy = GATE_POLICY
    streak = 0
    for row in reversed(rows):
        if row.get("answer") != "ok":
            break
        streak += 1
    out = {"kind": kind, "ask_text": ctx.t(gate.get("ask")), "ok_in_a_row": streak}
    if kind == "consent":
        out["ask"] = True
    elif policy.get("mode") == "streak":
        out["ask"] = streak < policy.get("trust_after", TRUST_AFTER)
        if not out["ask"]:
            out["why_not"] = ctx.say(f"approved {streak} times in a row; ask again after any change",
                                     f"已经连续 {streak} 次直接通过；有改动时再问")
    else:
        chance, seen = off_chance(rows, policy["decay"], policy.get("prior", 1.0))
        answered = len(rows)
        out["change_chance"] = round(chance, 3)
        trusted = answered >= policy["min_answers"] and chance <= policy["max_off"]
        spot = trusted and runs_since_asked(ctx, rows) + 1 >= policy["spot_every"]
        out["ask"] = not trusted or spot
        if spot:
            out["why"] = ctx.say("trusted, but this is the regular spot check",
                                 "已经信任，但这次是定期抽查")
        elif not out["ask"]:
            out["show"] = True
            out["why_not"] = ctx.say(
                f"they change this about {round(chance * 100)}% of the time; go on without asking, say in the "
                f"delivery what you assumed here, and if they correct it run `gate {stage.get('id')} missed`",
                f"对方改动的概率约 {round(chance * 100)}%；这次不用停下来问，但交付时要说明这里你按什么做的；"
                f"对方事后纠正就运行 `gate {stage.get('id')} missed`")
    changed = [r["note"] for r in rows if r.get("answer") in ("edit", "no", "missed") and r.get("note")][-3:]
    if changed:
        out["they_changed"] = changed
    return out


def lessons(ctx):
    """Backtracks that keep happening, turned into advice for the stage they went back to."""
    rows = read_jsonl(ctx.path("backs.jsonl"))
    if not rows:
        return []
    policy = LESSON_POLICY
    if policy.get("window") == "days":
        since = ctx.today - timedelta(days=policy["days"])
        recent = [r for r in rows if (parse_date(str(r.get("at", ""))[:10]) or date.min) >= since]
        span = ctx.say(f"in {policy['days']} days", f"最近 {policy['days']} 天里")
        runs = max(1, sum(1 for h in ctx.history()
                          if (parse_date(str(h.get("date") or h.get("logged_at") or "")[:10]) or ctx.today) >= since))
    else:
        # Counted in runs, so a weekly skill learns as fast as a daily one. A lesson forms after `min`
        # send-backs in the last `runs` runs and then stays while the same edge sent anything back in the last
        # `keep_runs`: a lesson that works makes its send-backs rare, and dropping it then brings them back.
        history = ctx.history()
        order = [str(h.get("logged_at") or h.get("date") or "") for h in history]
        units = {h.get("unit_id"): i for i, h in enumerate(history)}
        short_from = len(history) - policy["runs"]
        long_from = len(history) - policy.get("keep_runs", policy["runs"])
        recent, short = [], {}
        for r in rows:
            # a back belongs to its unit's run, else to the first run logged after it (or the run under way)
            pos = units.get(r.get("unit_id"))
            if pos is None:
                pos = bisect.bisect_left(order, str(r.get("at", "")))
            if pos >= long_from:
                recent.append(r)
            if pos >= short_from:
                key = (r.get("from"), r.get("to"))
                short[key] = short.get(key, 0) + 1
        runs = max(1, min(len(history) + 1, policy.get("keep_runs", policy["runs"])))
        span = ctx.say(f"in the last {runs} runs" if runs > 1 else "in this run",
                       f"最近 {runs} 次里" if runs > 1 else "这一次里")
    edges = {}
    for row in recent:
        cell = edges.setdefault((row.get("from"), row.get("to")), {"n": 0, "reasons": [], "topics": {}})
        cell["n"] += 1
        if row.get("reason") and row["reason"] not in cell["reasons"]:
            cell["reasons"].append(row["reason"])
        if row.get("topic"):
            cell["topics"][row["topic"]] = cell["topics"].get(row["topic"], 0) + 1
    if policy.get("window") != "days":
        edges = {k: v for k, v in edges.items() if short.get(k, 0) >= policy["min"]
                 or (v["n"] >= policy["min"] and short.get(k, 0) >= 1)}
    out = []
    for (frm, to), cell in sorted(edges.items(), key=lambda kv: -kv[1]["n"]):
        if cell["n"] < policy["min"]:
            continue
        reasons = cell["reasons"][-3:]
        out.append({"from": frm, "to": to, "times": cell["n"], "per_run": round(cell["n"] / runs, 2),
                    "reasons": reasons, "topics": cell["topics"],
                    "do": ctx.say(f"`{frm}` sent work back to `{to}` {cell['n']} times {span} "
                                  f"({'; '.join(reasons)}). Do more at `{to}` the first time.",
                                  f"{span} `{frm}` 把活退回 `{to}` {cell['n']} 次"
                                  f"（{'；'.join(reasons)}）。在 `{to}` 这一步一次做足。")})
    return out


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
    for topic, count in (read_json(ctx.path("engine.json"), {}).get("clicks") or {}).items():
        # A pick from `rank` is a softer signal than a rating: half a success each.
        arm = table.setdefault(topic, {"weight": 0.0, "alpha": 1.0, "beta": 1.0, "n": 0,
                                       "stars": 0, "learned": True})
        arm["alpha"] += 0.5 * count
    for arm in table.values():
        arm["mean"] = round(arm["alpha"] / (arm["alpha"] + arm["beta"]), 3)
    return table


def pick_topics(ctx, count, first=None):
    """Queue first, then Thompson sampling over interests with a diversity penalty.

    `first` names a queue item that goes ahead of the rest: the question asked in this very call.
    """
    picks, queue = [], ctx.queue()
    for item in sorted(queue["items"], key=lambda i: i["id"] != first):
        if len(picks) >= count:
            break
        if item.get("status", "queued") == "queued":
            # A question (`plan --ask`) is not a topic to learn a taste for; a request ("one on X") is.
            topic = item.get("tag") or (None if item.get("ask") else item["text"])
            picks.append({"topic": topic, "source": "queue", "request": item["text"], "queue_id": item["id"]})
    table = arms(ctx)
    pool = {k: v for k, v in table.items() if v["weight"] > -1 and not v.get("learned")}
    history = ctx.history()
    last_topic = history[-1].get("topic") if history else None
    turns = {}
    for row in history + pending_briefs(ctx):
        if row.get("topic"):
            turns[row["topic"]] = turns.get(row["topic"], 0) + 1
    used = {}
    while len(picks) < count:
        if not pool:
            picks.append({"topic": None, "source": "open"})
            continue
        # A side interest (weight under 0.5) waits until every main one has had a first turn.
        fresh = [n for n in pool if pool[n]["weight"] >= 0.5 and not turns.get(n) and not used.get(n)]
        best, best_score = None, -1.0
        for name in sorted(fresh or pool):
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
    if pick["source"] == "open" and ctx.loop == "guide":
        return ctx.say('No question is on record. Pass it with `plan --ask "THE QUESTION"` so the brief carries it.',
                       "没有记下问题。用 `plan --ask \"问题\"` 把问题带进任务单。")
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
    """Reserve the next unit ids for today: YYYYMMDD-NN. Numbers are never reused after a drop."""
    issued = ctx.issued()
    numbers = [int(b["unit_id"].rsplit("-", 1)[-1]) for b in issued["briefs"]
               if re.fullmatch(r"\d{8}-\d+", str(b.get("unit_id", "")))]
    start = max([int(issued.get("next") or 1)] + [n + 1 for n in numbers])
    issued["next"] = start + count
    return issued, [f"{ctx.today:%Y%m%d}-{start + i:02d}" for i in range(count)]


def outlines(ctx):
    return read_json(ctx.path("series.json"), {})


def with_series(ctx, briefs):
    """Give each brief its place in its topic's series: `so_far` from history, `series` from the outline.

    Worked out when the briefs are shown, not when they are issued, so an outline stored after
    `plan` (the usual order on a first run) shows up on the next `plan` or `plan --show`.
    """
    history, stored, ahead = ctx.history(), outlines(ctx), {}
    logged = {h["unit_id"] for h in history}
    for brief in briefs:
        topic = brief.get("topic")
        if not topic or brief.get("unit_id") in logged:
            continue
        past = [h for h in history if h.get("topic") == topic]
        if past:
            brief["so_far"] = [{"title": h.get("title"), "summary": h.get("summary"), "date": h.get("date")}
                               for h in past[-5:]]
        place = len(past) + ahead.get(topic, 0)
        ahead[topic] = ahead.get(topic, 0) + 1
        outline = stored.get(topic)
        if not outline:
            continue
        episodes, at = outline["episodes"], max(0, place - outline.get("start", 0))
        if at < len(episodes):
            brief["series"] = {"title": outline["title"], "episode": at + 1, "of": len(episodes),
                               "this": episodes[at], "next": episodes[at + 1] if at + 1 < len(episodes) else None}
        else:
            brief["series"] = {"title": outline["title"], "of": len(episodes), "finished": True,
                               "hint": ctx.say("This series is complete. Write the outline of the next one and "
                                               "store it with `series set`, or carry on without an outline.",
                                               "这个系列已经讲完。写出下一个系列的提纲，用 `series set` 存起来；"
                                               "不想要提纲也可以直接接着做。")}
    return briefs


def pending_briefs(ctx, day=None):
    """Units planned for the day that have not been logged yet."""
    logged = {h["unit_id"] for h in ctx.history()}
    return [b for b in ctx.issued(day)["briefs"] if b.get("unit_id") not in logged]


def recent_notes(ctx, topic=None):
    """What the person said about earlier units: the last 3 notes, plus the last 2 on this topic."""
    noted = [r for r in ctx.ratings() if (r.get("note") or "").strip()]
    chosen = noted[-3:]
    if topic:
        chosen += [r for r in noted if r.get("topic") == topic and r not in chosen][-2:]
    chosen.sort(key=lambda r: (r.get("date") or "", noted.index(r)), reverse=True)
    return [{"note": r["note"], "stars": r["stars"], "topic": r.get("topic"), "date": r.get("date"),
             "unit_id": r["unit_id"]} for r in chosen]


def voice_of(ctx):
    """Profile settings every writer needs, whatever the loop."""
    prof = ctx.profile()
    out = {"language": prof.get("language") or ctx.lang}
    for key in ("hosts", "style"):
        if prof.get(key) not in (None, "", []):
            out[key] = prof[key]
    return out


def size_of(ctx, override=None):
    spec = (ctx.bp.get("unit") or {}).get("size") or {}
    value = override if override is not None else ctx.profile().get("size", spec.get("default"))
    return {"value": value, "unit": spec.get("unit")}


def depth_for(ctx, topic=None):
    """The depth for one topic: its own entry in topic_depth, else the general depth."""
    prof = ctx.profile()
    own = prof.get("topic_depth") or {}
    return own.get(topic, prof.get("depth", 0)) if topic and isinstance(own, dict) else prof.get("depth", 0)


def nudge(ctx, note, topic=None):
    """Move size and depth preferences from the words in a rating note.

    In feed and guide loops a depth note on a unit with a topic moves that topic's depth only:
    "too hard" about physics says nothing about history."""
    prof, changes, text = ctx.profile(), {}, (note or "").lower()
    spec = (ctx.bp.get("unit") or {}).get("size") or {}
    for field, sign, words in NUDGES:
        if not any(word in text for word in words):
            continue
        if field == "depth" and topic and ctx.loop in ("feed", "guide"):
            old = int(depth_for(ctx, topic))
            new = max(-2, min(2, old + sign))
            if new != old:
                if not isinstance(prof.get("topic_depth"), dict):
                    prof["topic_depth"] = {}
                prof["topic_depth"][topic] = new
                changes["depth"] = {"topic": topic, "from": old, "to": new}
            continue
        if field == "depth":
            new = max(-2, min(2, int(prof.get("depth", 0)) + sign))
        else:
            old = prof.get("size", spec.get("default"))
            if not isinstance(old, (int, float)) or isinstance(old, bool):
                continue
            whole = isinstance(old, int) and isinstance(spec.get("default", old), int)
            new = old * (1 + 0.12 * sign)
            new = (round(new) if round(new) != old else old + sign) if whole else round(new, 1)
            # Stay inside the blueprint's range, but never push against what the person asked:
            # "too long" only ever shortens, "too short" only ever lengthens.
            low, high = spec.get("min"), spec.get("max")
            if sign < 0:
                floor = low if isinstance(low, (int, float)) and old >= low else (1 if whole else 0.5)
                new = min(old, max(floor, new))
            else:
                ceiling = high if isinstance(high, (int, float)) and old <= high else new
                new = max(old, min(ceiling, new))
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


def held_back(ctx, new):
    """New cards that exist but wait for another day."""
    return max(0, sum(1 for c in ctx.cards()["cards"] if not c.get("seen")) - len(new))


def month_start(day):
    return day.replace(day=1)


def next_month(day, months=1):
    for _ in range(months):
        day = (day.replace(day=28) + timedelta(days=4)).replace(day=1)
    return day


def review_window(ctx, period, end=None):
    """(start, end, previous_start, previous_end).

    week   the 7 days ending on the rhythm's day (weekly sun: Monday to Sunday). Run on another
           day, it reviews the last complete week. Without a weekly rhythm, the 7 days ending today.
           Nothing is reviewed twice and nothing recent is dropped: the first review ends
           today when entries are newer than the last complete week, and a later review starts
           the day after the last one ended.
    month  the calendar month to date, or the whole previous month during the first 7 days.
    year   the calendar year to date.
    --end moves the last day of the window and turns the adjustments off.
    """
    if period not in PERIODS:
        raise Fail("period must be week, month or year")
    today = ctx.today
    if period == "week":
        if end is not None:
            start = end - timedelta(days=6)
            return start, end, start - timedelta(days=7), start - timedelta(days=1)
        meta = ctx.meta()
        last = parse_date((meta.get("last_review") or {}).get("week"))
        kept = (meta.get("last_window") or {}).get("week") or {}
        if last == today and kept.get("end") == today.isoformat():      # asked again the same day
            start, end = parse_date(kept["start"]), today
            return start, end, start - timedelta(days=7), start - timedelta(days=1)
        day = rhythm(ctx)["weekday"]
        end = today if day is None else today - timedelta(days=(today.weekday() - day) % 7)
        dates = [parse_date(e["at"]) for e in ctx.entries()]
        if last is None:
            if any(end < d <= today for d in dates):
                end = today
            start = end - timedelta(days=6)
        elif last >= end:                    # the complete week is done: the week so far
            start, end = last + timedelta(days=1), today
            start = min(start, end)
        else:
            start = max(end - timedelta(days=6), last + timedelta(days=1))
        return start, end, start - timedelta(days=7), start - timedelta(days=1)
    if period == "month":
        if end is None:
            end = month_start(today) - timedelta(days=1) if today.day <= 7 else today
        start = month_start(end)
        return start, end, month_start(start - timedelta(days=1)), start - timedelta(days=1)
    end = end or today
    start = date(end.year, 1, 1)
    try:
        before = end.replace(year=end.year - 1)
    except ValueError:
        before = end.replace(year=end.year - 1, day=28)
    return start, end, date(end.year - 1, 1, 1), before


def review_due(ctx):
    """Is a ledger review due today? Returns (due, period, last_review, next_due).

    next_due is the next rhythm day after the window already reviewed, so a late review
    does not push every later one back.
    """
    period = ctx.profile().get("review_period", "week")
    if period not in PERIODS:
        period = "week"
    last = parse_date((ctx.meta().get("last_review") or {}).get(period))
    entries = ctx.entries()
    empty = not last and not entries          # nothing recorded yet: say when the first one falls
    first = min(parse_date(e["at"]) for e in entries) if entries else (last or ctx.today)
    if period == "week":
        day = rhythm(ctx)["weekday"]
        if last:
            next_due = last + timedelta(days=7 if day is None else (day - last.weekday() - 1) % 7 + 1)
        else:
            next_due = first + timedelta(days=6 if day is None else (day - first.weekday()) % 7)
    elif period == "month":
        if last:
            whole = last == next_month(last) - timedelta(days=1)
            next_due = next_month(last, 2 if whole else 1)
        else:
            next_due = next_month(first)
    else:
        base = last or first
        whole = bool(last) and (last.month, last.day) == (12, 31)
        next_due = date(base.year + (2 if whole else 1), 1, 1)
    return (not empty) and ctx.today >= next_due, period, last, next_due


def open_jobs(ctx):
    return [j for j in ctx.jobs() if j.get("status") == "open"]


def job_brief(job):
    return {"job_id": job["id"], "status": job["status"], "preset": job.get("preset"),
            "inputs": [i["path"] for i in job["inputs"]], "workdir": job.get("workdir"),
            "created": job.get("created")}


# ---------------------------------------------------------------- commands: every loop

def known_keys(ctx):
    own = set((ctx.bp.get("state") or {}).get("profile") or {})
    return {k[0] for k in KEYS} | own | {"created"}


def apply_settings(ctx, prof, pairs):
    """Write --set pairs into the profile; return what the caller should know about them."""
    warnings, notes = [], []
    defaults = ctx.default_profile()
    spec = (ctx.bp.get("unit") or {}).get("size") or {}
    for key, raw in pairs:
        value, top = parse_value(raw), key.split(".", 1)[0]
        if top == "caps":
            raise Fail(ctx.say("capabilities are not a profile setting: use `profile --caps FILE`",
                               "能力探测结果不是设置项：请用 `profile --caps 文件`"))
        if top not in known_keys(ctx):
            warnings.append(ctx.say(f"{key}: saved, but nothing reads this key. `app.py keys` lists the ones that count.",
                                    f"{key}：已保存，但没有任何地方会读这个键。运行 `app.py keys` 看哪些键有用。"))
        if isinstance(defaults.get(key), list) and isinstance(value, str):
            value = [part.strip() for part in re.split(r"[,，、]", value) if part.strip()]
        if key == "rhythm" and parse_rhythm(value)["kind"] is None:
            warnings.append(ctx.say(
                f"rhythm {value!r} was not understood and will run as daily. Write it like "
                "\"daily 07:30\", \"weekdays 07:30\", \"weekly sun 20:00\" or \"monthly 1 09:00\".",
                f"没看懂 rhythm {value!r}，会按每天处理。请写成「每天 07:30」「工作日 07:30」"
                "「每周日 20:00」或「每月1号 09:00」。"))
        if key == "review_period" and value not in PERIODS:
            raise Fail("review_period must be week, month or year")
        if key == "size" and isinstance(value, (int, float)) and not isinstance(value, bool):
            low, high = spec.get("min"), spec.get("max")
            if isinstance(low, (int, float)) and value < low:
                notes.append(ctx.say(f"size {value} is below the usual minimum of {low}; kept because you asked.",
                                     f"size {value} 低于通常的下限 {low}；按你的要求保留。"))
            if isinstance(high, (int, float)) and value > high:
                notes.append(ctx.say(f"size {value} is above the usual maximum of {high}; kept because you asked.",
                                     f"size {value} 高于通常的上限 {high}；按你的要求保留。"))
        set_path(prof, key, value)
    out = {}
    if warnings:
        out["warnings"] = warnings
    if notes:
        out["notes"] = notes
    return out


def cmd_init(ctx, args):
    created = not ctx.path("profile.json").exists()
    prof = ctx.profile()
    if getattr(args, "lang", None):
        prof["language"] = args.lang
    extra = apply_settings(ctx, prof, parse_pairs(args.set, "--set"))
    for name, weight in parse_pairs(args.interest, "--interest"):
        prof.setdefault("interests", {})[name] = clamp_weight(weight)
    ctx.save_profile()
    out = {"ok": True, "created": created, "id": ctx.bp["id"], "loop": ctx.loop,
           "home": str(ctx.dir), "profile": prof}
    out.update(extra)
    return out


def clamp_weight(text):
    try:
        return max(-1.0, min(1.0, float(text)))
    except (TypeError, ValueError):
        raise Fail(f"weight must be a number from -1 to 1, got {text!r}")


def cmd_profile(ctx, args):
    prof = ctx.profile()
    extra = apply_settings(ctx, prof, parse_pairs(args.set, "--set"))
    if args.set:
        ctx.save_profile()
    out = {"profile": prof, "home": str(ctx.dir)}
    out.update(extra)
    if args.caps:
        caps = read_json(args.caps)
        if not isinstance(caps, dict):
            raise Fail(f"no capability JSON at {args.caps}")
        write_json(ctx.path("caps.json"), caps)
        out["caps_saved"] = True
    caps = read_json(ctx.path("caps.json"))
    out["caps"] = caps.get("caps", caps) if isinstance(caps, dict) else None
    return out


def cmd_keys(ctx, args):
    """Every profile key that changes what this skill does."""
    prof, own = ctx.profile(), (ctx.bp.get("state") or {}).get("profile") or {}
    rows = [{"key": key, "meaning": ctx.say(en, zh), "example": f"profile --set {example}",
             "now": prof.get(key)} for key, loops, en, zh, example in KEYS if ctx.loop in loops]
    engine = {row["key"] for row in rows}
    for key in own:
        if key not in engine:
            rows.append({"key": key, "now": prof.get(key), "example": f"profile --set {key}=...",
                         "meaning": ctx.say("Set by this app's blueprint; the stages read it.",
                                            "这个 App 的蓝图自带的设置，各步骤会用到。")})
    size = (ctx.bp.get("unit") or {}).get("size") or {}
    return {"id": ctx.bp["id"], "loop": ctx.loop, "keys": rows,
            "size": {k: size.get(k) for k in ("default", "min", "max", "unit")},
            "rhythm_examples": ["daily 07:30", "weekdays 07:30", "weekly sun 20:00", "monthly 1 09:00",
                                "每天 07:30", "工作日 07:30", "每周日 20:00", "每月1号 09:00"],
            "other_commands": {"interest NAME WEIGHT": ctx.say("-1 never, 0..1 share of units",
                                                               "-1 永不出现，0..1 占比"),
                               "queue add TEXT": ctx.say("one request, served first", "点播一条，优先安排")}}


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


def series_rows(ctx):
    history, rows = ctx.history(), []
    for topic, outline in outlines(ctx).items():
        done = max(0, sum(1 for h in history if h.get("topic") == topic) - outline.get("start", 0))
        episodes = outline["episodes"]
        rows.append({"topic": topic, "title": outline["title"], "episodes": episodes,
                     "delivered": min(done, len(episodes)), "of": len(episodes),
                     "next": episodes[done] if done < len(episodes) else None, "set": outline.get("set")})
    return rows


def cmd_series_set(ctx, args):
    topic = args.topic.strip()
    episodes = [e.strip() for e in args.episode or [] if e.strip()]
    if not topic or len(episodes) < 2:
        raise Fail(ctx.say("a series needs a topic and at least two --episode titles",
                           "一个系列要有主题，并且至少两个 --episode 标题"))
    if len(set(episodes)) != len(episodes):
        raise Fail(ctx.say("two episodes have the same title", "有两集的标题一样"))
    first = args.start or 1
    if not 1 <= first <= len(episodes):
        raise Fail(ctx.say(f"--from must be between 1 and {len(episodes)}", f"--from 要在 1 和 {len(episodes)} 之间"))
    stored = outlines(ctx)
    delivered = sum(1 for h in ctx.history() if h.get("topic") == topic)
    stored[topic] = {"title": (args.title or topic).strip(), "episodes": episodes,
                     "start": delivered - (first - 1), "set": ctx.now()}
    write_json(ctx.path("series.json"), stored)
    result = {"ok": True, "series": next(r for r in series_rows(ctx) if r["topic"] == topic)}
    if topic not in (ctx.profile().get("interests") or {}):
        result["note"] = ctx.say(f"\"{topic}\" is not among the interests, so the engine will not pick it by itself: "
                                 f"add it with `interest \"{topic}\" 1`, or ask for it with `plan --ask ... --topic`.",
                                 f"「{topic}」不在兴趣里，引擎不会自己选到它：用 `interest \"{topic}\" 1` 加进去，"
                                 f"或者用 `plan --ask ... --topic` 点名要。")
    return result


def cmd_series_list(ctx, args):
    return {"series": series_rows(ctx)}


def cmd_series_drop(ctx, args):
    stored = outlines(ctx)
    if args.topic not in stored:
        raise Fail(ctx.say(f"no series for {args.topic}", f"「{args.topic}」没有系列提纲"))
    del stored[args.topic]
    write_json(ctx.path("series.json"), stored)
    return {"ok": True, "dropped": args.topic, "series": series_rows(ctx)}


def cmd_queue_list(ctx, args):
    return {"items": ctx.queue()["items"]}


def cmd_queue_drop(ctx, args):
    queue = ctx.queue()
    kept = [i for i in queue["items"] if i["id"] != args.id]
    if len(kept) == len(queue["items"]):
        raise Fail(ctx.say(f"no queue item {args.id}", f"队列里没有 {args.id}"))
    queue["items"] = kept
    write_json(ctx.path("queue.json"), queue)
    return {"ok": True, "dropped": args.id, "items": kept}


def cmd_plan(ctx, args):
    out = {"id": ctx.bp["id"], "loop": ctx.loop, "date": ctx.today.isoformat()}
    if getattr(args, "show", False):
        logged = {h["unit_id"] for h in ctx.history()}
        out["briefs"] = [dict(b, logged=b.get("unit_id") in logged) for b in ctx.issued()["briefs"]]
        if ctx.loop not in ("coach", "ledger", "studio"):
            with_series(ctx, out["briefs"])
        out["shown"] = True
        return out
    args.dry = bool(getattr(args, "dry_run", False))
    planner = {"coach": plan_coach, "ledger": plan_ledger, "studio": plan_studio}.get(ctx.loop, plan_feed)
    if getattr(args, "ask", None) is not None and planner is not plan_feed:
        raise Fail(ctx.say("--ask is for feed and guide skills", "--ask 只用于 feed 和 guide 类的技能"))
    out.update(planner(ctx, args))
    out.update(resolve_stages(ctx))
    out["checks"] = ctx.t(ctx.bp.get("checks") or [])
    note = rhythm_note(ctx)
    if note:
        out["rhythm_note"] = note
    if args.dry:
        out["dry_run"] = True
    return out


def plan_feed(ctx, args):
    want = args.n if args.n is not None else int(ctx.profile().get("per_day", 1))
    more = getattr(args, "more", None)
    if want < 1 or (more is not None and more < 1):
        raise Fail(ctx.say("--n and --more must be at least 1", "--n 和 --more 至少是 1"))
    waiting = pending_briefs(ctx)
    count = more if more is not None else max(0, want - len(waiting))
    ask, first, asked = (getattr(args, "ask", None) or "").strip(), None, None
    if getattr(args, "ask", None) is not None:
        # The question or request made just now: it gets a brief in this call, ahead of anything waiting.
        if not ask:
            raise Fail(ctx.say("--ask needs the question", "--ask 后面要写问题"))
        if args.dry:
            raise Fail(ctx.say("--ask saves the question; leave --dry-run out", "--ask 会保存问题，不要和 --dry-run 一起用"))
        queue = ctx.queue()
        open_ids = {b["unit_id"] for b in waiting}
        same = [i for i in queue["items"] if i["text"] == ask
                and (i.get("status", "queued") == "queued" or i.get("unit_id") in open_ids)]
        if same and same[0].get("status") == "planned":
            count, asked = 0, same[0]["unit_id"]             # asked twice: the brief it already has comes back
        else:
            if same:
                first = same[0]["id"]
            else:
                first = f"q{queue['next']:03d}"
                queue["items"].append({"id": first, "text": ask, "tag": getattr(args, "topic", None),
                                       "status": "queued", "added": ctx.now(), "ask": True})
                queue["next"] += 1
                write_json(ctx.path("queue.json"), queue)
            count = 1
    picks, queue = pick_topics(ctx, count, first=first)
    issued, ids = issue_ids(ctx, count)
    unit = ctx.bp.get("unit") or {}
    history = ctx.history()
    episodes = {}
    for row in history + waiting:
        if row.get("topic"):
            episodes[row["topic"]] = episodes.get(row["topic"], 0) + 1
    briefs = []
    for unit_id, pick in zip(ids, picks):
        topic = pick["topic"]
        recent = [h.get("title") for h in history if topic and h.get("topic") == topic][-5:]
        episodes[topic] = episodes.get(topic, 0) + 1
        brief = {"unit_id": unit_id, "topic": topic, "source": pick["source"],
                 "why": why(ctx, pick), "unit": ctx.t(unit.get("name")), "format": unit.get("format"),
                 "size": size_of(ctx, args.size), "depth": depth_for(ctx, topic),
                 "series_episode": episodes[topic] if topic else len(history) + len(waiting) + len(briefs) + 1,
                 "avoid_repeating": recent}
        brief.update(voice_of(ctx))
        if pick["source"] == "queue":
            brief["request"] = pick["request"]
            for item in queue["items"]:
                if item["id"] == pick["queue_id"]:
                    item.update(status="planned", unit_id=unit_id)
        briefs.append(brief)
    if briefs and not args.dry:
        issued["briefs"].extend(briefs)
        write_json(ctx.plan_file(), issued)
        if any(p["source"] == "queue" for p in picks):
            write_json(ctx.path("queue.json"), queue)
    out = [dict(b, reused=True) for b in waiting] + briefs
    for brief in out:
        brief["recent_notes"] = recent_notes(ctx, brief.get("topic"))
    with_series(ctx, out)
    result = {"briefs": out, "reused": len(waiting), "added": len(briefs)}
    if getattr(args, "ask", None) is not None:
        result["asked"] = asked or briefs[0]["unit_id"]        # the brief that answers this question
        saved = [{"id": i["id"], "text": i["text"]} for i in ctx.queue()["items"]
                 if i.get("status", "queued") == "queued"]
        if saved:
            result["saved"] = saved                            # requests saved earlier and not yet served
    return result


def plan_coach(ctx, args):
    due, new = due_cards(ctx, args.n)
    waiting = pending_briefs(ctx)
    if waiting:
        issued, unit_id = None, waiting[0]["unit_id"]
    else:
        issued, ids = issue_ids(ctx, 1)
        unit_id = ids[0]
    held = held_back(ctx, new)
    brief = {"unit_id": unit_id, "unit": ctx.t((ctx.bp.get("unit") or {}).get("name")),
             "due": due, "new": new, "counts": {"due": len(due), "new": len(new)}, "held_back": held,
             "size": size_of(ctx, args.size), "depth": ctx.profile().get("depth", 0),
             "streak": streak_info(ctx), "recent_notes": recent_notes(ctx),
             "why": ctx.say(f"{len(due)} card(s) are due for review and {len(new)} new one(s) fit today.",
                            f"今天有 {len(due)} 张卡到期复习，可以再学 {len(new)} 张新卡。")}
    if held:
        brief["why"] += ctx.say(f" {held} more new card(s) wait for another day (new_per_day).",
                                f"另有 {held} 张新卡排到之后几天（new_per_day）。")
    brief.update(voice_of(ctx))
    if waiting:
        brief["reused"] = True
    elif not args.dry:
        issued["briefs"].append({"unit_id": unit_id, "due": [c["id"] for c in due],
                                 "new": [c["id"] for c in new]})
        write_json(ctx.plan_file(), issued)
    return {"briefs": [brief], "reused": len(waiting[:1]), "added": 0 if waiting else 1}


def plan_ledger(ctx, args):
    due, period, last, next_due = review_due(ctx)
    start, end, _, _ = review_window(ctx, period)
    review = {"period": period, "due": due, "last_review": last.isoformat() if last else None,
              "next_due": next_due.isoformat() if next_due else None,
              "window": {"start": start.isoformat(), "end": end.isoformat()},
              "entries_in_window": sum(start <= parse_date(e["at"]) <= end for e in ctx.entries()),
              "any_time": ctx.say("A review can be run whenever the person asks: `review` needs no plan.",
                                  "对方随时要回顾都可以直接运行 `review`，不需要先 plan。")}
    briefs, waiting = [], pending_briefs(ctx)
    if waiting:
        briefs = [dict(b, reused=True) for b in waiting]
    elif due:
        issued, ids = issue_ids(ctx, 1)
        briefs.append({"unit_id": ids[0], "unit": ctx.t((ctx.bp.get("unit") or {}).get("name")),
                       "period": period, "window": review["window"],
                       "why": ctx.say(f"A {period} of entries is ready to review.",
                                      "这一期的记录够了，可以做回顾。")})
        briefs[0].update(voice_of(ctx))
        if not args.dry:
            issued["briefs"].extend(briefs)
            write_json(ctx.plan_file(), issued)
    for brief in briefs:
        brief["recent_notes"] = recent_notes(ctx)
    return {"briefs": briefs, "review": review, "reused": len(waiting),
            "added": 0 if waiting else len(briefs)}


def plan_studio(ctx, args):
    return {"briefs": [], "open_jobs": [job_brief(j) for j in open_jobs(ctx)]}


def unit_day(unit_id):
    if not re.match(r"\d{8}-", unit_id):
        return None
    try:
        return date(int(unit_id[:4]), int(unit_id[4:6]), int(unit_id[6:8]))
    except ValueError:
        return None


def find_brief(ctx, unit_id):
    day = unit_day(unit_id)
    for brief in (ctx.issued(day)["briefs"] if day else []):
        if brief.get("unit_id") == unit_id:
            return brief
    return {}


def cmd_drop(ctx, args):
    """Remove a planned unit that will not be made. A queued request goes back in the queue."""
    day = unit_day(args.unit_id)
    issued = ctx.issued(day) if day else {"briefs": []}
    if not any(b.get("unit_id") == args.unit_id for b in issued["briefs"]):
        raise Fail(ctx.say(f"no planned unit {args.unit_id}", f"没有计划中的 {args.unit_id}"))
    if any(h["unit_id"] == args.unit_id for h in ctx.history()):
        raise Fail(ctx.say(f"{args.unit_id} is already logged as delivered; it cannot be dropped",
                           f"{args.unit_id} 已经记为交付，不能再撤掉"))
    issued["next"] = max(int(issued.get("next") or 1), len(issued["briefs"]) + 1)
    issued["briefs"] = [b for b in issued["briefs"] if b.get("unit_id") != args.unit_id]
    write_json(ctx.plan_file(day), issued)
    queue, requeued = ctx.queue(), 0
    for item in queue["items"]:
        if item.get("unit_id") == args.unit_id:
            item.pop("unit_id", None)
            item["status"] = "queued"
            requeued += 1
    if requeued:
        write_json(ctx.path("queue.json"), queue)
    return {"ok": True, "dropped": args.unit_id, "requeued": requeued,
            "still_planned": [b["unit_id"] for b in pending_briefs(ctx, day)]}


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
        raise Fail(ctx.say("stars must be 1 to 5", "星级只能是 1 到 5"))
    history = ctx.history()
    if args.unit_id == "last":
        if not history:
            raise Fail(ctx.say("nothing has been logged yet", "还没有记录过任何成品"))
        entry = history[-1]
    else:
        entry = next((h for h in reversed(history) if h["unit_id"] == args.unit_id), None)
        entry = entry or {"unit_id": args.unit_id, "topic": find_brief(ctx, args.unit_id).get("topic")}
    row = {"unit_id": entry["unit_id"], "stars": args.stars, "note": args.note,
           "topic": entry.get("topic"), "tags": entry.get("tags") or {},
           "date": ctx.today.isoformat()}
    append_jsonl(ctx.path("ratings.jsonl"), row)
    changes = nudge(ctx, args.note, row["topic"])
    arm = arms(ctx).get(row["topic"]) if row["topic"] else None
    out = {"ok": True, "rated": row, "arm": arm, "tuned": changes,
           "size": ctx.profile().get("size"), "depth": depth_for(ctx, row["topic"])}
    if (args.note or "").strip():
        out["carried_forward"] = True
        if not changes:
            out["not_tuned"] = True
            out["hint"] = ctx.say(
                "The note changed no setting. It is kept and comes back as `recent_notes` in the next "
                "briefs, so whoever writes the next unit must read and follow it.",
                "这条评价没有改动任何设置，但已经保存，会出现在之后任务单的 `recent_notes` 里；"
                "写下一份的时候必须读它、照着改。")
    return out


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
            "topic_depth": ctx.profile().get("topic_depth") or {},
            "streak": streak_info(ctx), "cards": {"total": len(cards), "by_box": boxes},
            "entries": len(ctx.entries()),
            "jobs": {"open": sum(j["status"] == "open" for j in jobs), "total": len(jobs)},
            "gates": gate_summary(ctx), "backs": back_summary(ctx)}


def gate_summary(ctx):
    out = {}
    for row in gate_rows(ctx):
        cell = out.setdefault(row.get("stage"), {"ok": 0, "edit": 0, "no": 0})
        cell[row.get("answer", "ok")] = cell.get(row.get("answer", "ok"), 0) + 1
    return out


def back_summary(ctx):
    out = {}
    for row in read_jsonl(ctx.path("backs.jsonl")):
        key = f"{row.get('from')}->{row.get('to')}"
        out[key] = out.get(key, 0) + 1
    return out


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
            flag = "--more" if out["pending_units"] else "--n"      # --n: that many briefs; --more: on top of open ones
            out["next"].append(f"plan {flag} {out['briefs_needed']}")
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
    # A unit handed over today has not been used yet: ask for its rating from tomorrow on.
    fresh = {h["unit_id"] for h in history if h.get("date") == ctx.today.isoformat()}
    out["next"] += [f"rate {u} <1-5>" for u in out["unrated"] if u not in fresh]
    if fresh & set(out["unrated"]):
        out["rate_later"] = sorted(fresh & set(out["unrated"]))
    out["nothing_due"] = not out["next"]
    note = rhythm_note(ctx, beat)
    if note:
        out["rhythm_note"] = note
    return out


def stage_ids(ctx):
    return [s.get("id") for s in ctx.bp.get("stages") or []]


def unit_topic(ctx, unit_id):
    if not unit_id:
        return None
    brief = find_brief(ctx, unit_id)
    return (brief or {}).get("topic")


def cmd_gate(ctx, args):
    stage = next((s for s in ctx.bp.get("stages") or [] if s.get("id") == args.stage), None)
    if stage is None or not stage.get("gate"):
        gated = [s["id"] for s in ctx.bp.get("stages") or [] if s.get("gate")]
        raise Fail(ctx.say(f"{args.stage} has no gate; gates here: {', '.join(gated) or 'none'}",
                           f"{args.stage} 没有确认点；这里的确认点：{'、'.join(gated) or '无'}"))
    row = {"stage": args.stage, "answer": args.answer, "at": ctx.now()}
    if args.note:
        row["note"] = args.note
    if args.unit:
        row["unit_id"] = args.unit
    append_jsonl(ctx.path("gates.jsonl"), row)
    brief = gate_brief(ctx, stage)
    out = {"ok": True, "logged": row, "ok_in_a_row": brief["ok_in_a_row"], "ask_next_time": brief["ask"]}
    if args.answer == "no":
        out["next"] = ctx.say("stop here and redo the stage with what they said",
                              "停在这里，按用户说的重做这一步")
    elif args.answer == "missed":
        out["next"] = ctx.say("fix this unit with what they said, without a long apology; this gate asks again "
                              "until they stop changing it", "按对方说的把这一份改好，不用长篇道歉；这个确认点会重新开始问，"
                              "直到对方不再改")
    return out


def cmd_back(ctx, args):
    ids = stage_ids(ctx)
    for name in (args.from_stage, args.to_stage):
        if name not in ids:
            raise Fail(ctx.say(f"unknown stage {name}; stages: {', '.join(ids)}",
                               f"没有 {name} 这一步；步骤有：{'、'.join(ids)}"))
    if args.to_stage not in stage_ancestors(ctx.bp.get("stages") or [])[args.from_stage]:
        raise Fail(ctx.say(f"back goes to a stage that leads to {args.from_stage}",
                           f"只能退回到通向 {args.from_stage} 的步骤"))
    row = {"from": args.from_stage, "to": args.to_stage, "reason": args.reason, "at": ctx.now()}
    topic = args.topic or unit_topic(ctx, args.unit)
    if args.unit:
        row["unit_id"] = args.unit
    if topic:
        row["topic"] = topic
    append_jsonl(ctx.path("backs.jsonl"), row)
    lesson = next((l for l in lessons(ctx) if l["from"] == args.from_stage and l["to"] == args.to_stage), None)
    out = {"ok": True, "logged": row, "redo_from": args.to_stage}
    if lesson:
        out["lesson"] = lesson
    return out


def cmd_streak(ctx, args):
    return streak_info(ctx)


def cmd_export(ctx, args):
    plans = {}
    if ctx.path("plans").is_dir():
        plans = {p.stem: read_json(p) for p in sorted(ctx.path("plans").glob("*.json"))}
    return {"blueprint_id": ctx.bp["id"], "exported_at": ctx.now(), "profile": ctx.profile(),
            "caps": read_json(ctx.path("caps.json")), "meta": ctx.meta(), "queue": ctx.queue(),
            "series": outlines(ctx), "plans": plans, "history": ctx.history(),
            "ratings": read_jsonl(ctx.path("ratings.jsonl")), "cards": ctx.cards(),
            "reviews": read_jsonl(ctx.path("reviews.jsonl")), "entries": ctx.entries(),
            "jobs": ctx.jobs(), "engine": engine_state(ctx), "picks": read_jsonl(ctx.path("picks.jsonl")),
            "rank_last": read_json(ctx.path("rank_last.json")), "gates": gate_rows(ctx),
            "backs": read_jsonl(ctx.path("backs.jsonl"))}


def cmd_reset(ctx, args):
    if not args.yes:
        raise Fail(ctx.say("reset deletes all state for this app; repeat with --yes",
                           "reset 会删掉这个 App 的全部记录；确定的话加上 --yes 再运行"))
    existed = ctx.dir.is_dir()
    if existed and ctx.dir.name == ctx.bp["id"]:
        shutil.rmtree(ctx.dir)
    return {"ok": True, "removed": str(ctx.dir) if existed else None}


# ---------------------------------------------------------------- commands: coach

def new_card(store, front, back, tag, source, today, example=None, verified=True):
    card = {"id": f"c{store['next']:04d}", "front": front, "back": back, "tag": tag,
            "source": source, "box": 0, "due": None, "seen": False, "reps": 0, "lapses": 0,
            "added": today.isoformat()}
    if example:
        card["example"] = example
    if not verified:
        card["verified"] = False
    store["cards"].append(card)
    store["next"] += 1
    return card


def cmd_card_add(ctx, args):
    store = ctx.cards()
    if any(c["front"] == args.front for c in store["cards"]):
        raise Fail(ctx.say("a card with this front already exists", "已经有一张正面相同的卡"))
    card = new_card(store, args.front, args.back, args.tag, args.source, ctx.today,
                    example=args.example, verified=not args.unverified)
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
                         "tag": cells[2].strip() if len(cells) > 2 and cells[2].strip() else None,
                         "example": cells[3].strip() if len(cells) > 3 else None})
    return rows


CJK_CHAR = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")


def answer_length(text):
    """Words in a card's back: Latin words, plus Chinese characters at 1.6 to a word (25 words ~ 40 characters)."""
    text = str(text or "")
    cjk = len(CJK_CHAR.findall(text))
    words = len(re.findall(r"[^\W\d_]+|\d+(?:[.,]\d+)*", CJK_CHAR.sub(" ", text)))
    return words + -(-cjk * 10 // 16)


def cmd_card_import(ctx, args):
    store = ctx.cards()
    seen = {c["front"].strip().lower(): c["front"] for c in store["cards"]}
    added, duplicates, incomplete, long_backs = 0, [], [], []
    for number, row in enumerate(read_card_rows(args.file), 1):
        front, back = str(row.get("front") or "").strip(), str(row.get("back") or "").strip()
        if not front or not back:
            incomplete.append({"row": number, "missing": "front" if not front else "back"})
            continue
        if front.lower() in seen:
            duplicates.append(front)
            continue
        if args.max_words and answer_length(back) > args.max_words:
            long_backs.append({"row": number, "front": front, "words": answer_length(back)})
            continue
        new_card(store, front, back, row.get("tag"), row.get("source") or Path(args.file).name, ctx.today,
                 example=row.get("example"), verified=row.get("verified", True) is not False)
        seen[front.lower()] = front
        added += 1
    write_json(ctx.path("cards.json"), store)
    out = {"ok": not incomplete and not long_backs, "added": added,
           "skipped": len(duplicates) + len(incomplete) + len(long_backs), "total": len(store["cards"])}
    if duplicates:
        out["duplicates"] = duplicates
    if incomplete:
        out["incomplete"] = incomplete
    if long_backs:
        out["long_backs"] = long_backs
        out["note"] = ctx.say(
            f"{len(long_backs)} card(s) have a back longer than {args.max_words} words and were not added. "
            "Shorten or split them and import the file again; cards already added are left as they are.",
            f"有 {len(long_backs)} 张卡的背面超过 {args.max_words} 个词（约 {args.max_words * 16 // 10} 个汉字），"
            "没有加进去。缩短或拆开后再导入一次这个文件，已经加进去的卡不会重复。")
    return out


def cmd_due(ctx, args):
    due, new = due_cards(ctx, args.n)
    return {"date": ctx.today.isoformat(), "due": due, "new": new,
            "counts": {"due": len(due), "new": len(new)}, "held_back": held_back(ctx, new)}


def cmd_grade(ctx, args):
    store = ctx.cards()
    card = next((c for c in store["cards"] if c["id"] == args.card_id), None)
    if card is None:
        raise Fail(ctx.say(f"no card {args.card_id}", f"没有卡片 {args.card_id}"))
    first = not card.get("seen")
    learned = None if first else hlr_update(ctx, card["id"], args.grade != "again")
    box = card["box"]
    # again: back to box 1 (tomorrow). hard: same box. good: one box up. easy: two boxes up.
    # A new card answered well the first time therefore comes back in 2 days, not tomorrow.
    if args.grade == "again":
        box, card["lapses"] = 0, card["lapses"] + (0 if first else 1)
    elif args.grade == "good":
        box = min(box + 1, len(BOXES) - 1)
    elif args.grade == "easy":
        box = min(box + 2, len(BOXES) - 1)
    card.update(box=box, seen=True, reps=card["reps"] + 1, last=ctx.today.isoformat(),
                due=(ctx.today + timedelta(days=BOXES[box])).isoformat())
    if first:
        card["first_seen"] = ctx.today.isoformat()
    write_json(ctx.path("cards.json"), store)
    append_jsonl(ctx.path("reviews.jsonl"), {"card": card["id"], "grade": args.grade,
                                             "box": box, "date": ctx.today.isoformat()})
    due, new = due_cards(ctx)
    out = {"ok": True, "card": card, "interval_days": BOXES[box],
           "remaining": {"due": len(due), "new": len(new)}, "streak": streak_info(ctx)}
    if learned:
        out["recall_model"] = learned
    return out


# ---------------------------------------------------------------- commands: ledger

def cmd_add(ctx, args):
    at = args.at or ctx.now()
    parse_date(at)
    also = {}
    for unit, value in parse_pairs(args.also, "--also"):
        try:
            also[unit] = float(value)
        except ValueError:
            raise Fail(f"--also expects UNIT=NUMBER, got {unit}={value}")
    if args.value2 is not None:
        if not args.unit2:
            raise Fail("--value2 needs --unit2")
        also[args.unit2] = args.value2
    if args.unit and args.unit in also:
        raise Fail(f"{args.unit} is given twice: as --unit and as a second measure")
    row = {"id": f"e{len(ctx.entries()) + 1:04d}", "kind": args.kind, "value": args.value,
           "unit": args.unit, "at": at, "note": args.note}
    if also:
        row["also"] = also
    append_jsonl(ctx.path("entries.jsonl"), row)
    return {"ok": True, "entry": row, "entries": len(ctx.entries())}


IMPORT_COLUMNS = {
    "at": ("date", "日期", "交易时间", "交易日期", "time", "posted date", "transaction date", "date read"),
    "value": ("amount", "金额", "金额(元)", "value", "数值", "price", "debit"),
    "kind": ("category", "分类", "类别", "kind", "type"),
    "note": ("merchant", "商户", "交易对方", "name", "description", "payee", "备注", "note", "title", "商品"),
}


def money_number(text):
    """'$1,234.50', '(12.00)', '-¥35', '1 234,5' -> float; None when no number."""
    raw = str(text or "").strip()
    negative = raw.startswith("(") and raw.endswith(")") or raw.startswith("-") or raw.startswith("−")
    digits = re.sub(r"[^\d.,]", "", raw)
    if not re.search(r"\d", digits):
        return None
    if "," in digits and "." in digits:
        digits = digits.replace(",", "") if digits.rfind(".") > digits.rfind(",") else digits.replace(".", "").replace(",", ".")
    elif "," in digits:
        head, _, tail = digits.rpartition(",")
        digits = head.replace(",", "") + ("." + tail if len(tail) in (1, 2) else tail)
    try:
        value = float(digits)
    except ValueError:
        return None
    return -value if negative else value


def import_date(text, order):
    """A CSV date as YYYY-MM-DD. Year-first forms are read as they are; day-month forms need --date-order."""
    raw = str(text or "").strip()
    found = re.match(r"^(\d{4})\s*[-/.年]\s*(\d{1,2})\s*[-/.月]\s*(\d{1,2})", raw)
    if found:
        year, month, day = (int(g) for g in found.groups())
    else:
        found = re.match(r"^(\d{1,2})[-/.](\d{1,2})[-/.](\d{2,4})", raw)
        if not found:
            return None
        first, second, year = (int(g) for g in found.groups())
        if year < 100:
            year += 2000
        if order is None:
            if first > 12 or second > 12:
                order = "dmy" if first > 12 else "mdy"
            else:
                raise Fail(f"{raw!r} could be month/day or day/month: run again with --date-order mdy or dmy")
        month, day = (first, second) if order == "mdy" else (second, first)
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None


def cmd_import(ctx, args):
    """Many ledger entries from one CSV export, with sums that show nothing was lost."""
    import csv
    with open(str(args.file), newline="", encoding="utf-8-sig") as handle:
        table = [row for row in csv.reader(handle) if any(cell.strip() for cell in row)]
    if len(table) < 2:
        raise Fail(f"{args.file} has no rows under its header")
    header = [cell.strip() for cell in table[0]]
    lower = [cell.lower() for cell in header]

    def column(given, role, required):
        if given:
            if given.strip().lower() not in lower:
                raise Fail(f"no column {given!r}; the header is: {', '.join(header)}")
            return lower.index(given.strip().lower())
        found = next((lower.index(name) for name in IMPORT_COLUMNS[role] if name in lower), None)
        if found is None and required:
            raise Fail(f"cannot tell which column holds the {role}; name it with --{role}-column. "
                       f"The header is: {', '.join(header)}")
        return found

    at_col = column(args.at_column, "at", True)
    value_col = None if args.value is not None else column(args.value_column, "value", True)
    kind_col = None if args.kind else column(args.kind_column, "kind", False)
    note_col = column(args.note_column, "note", False)
    also_cols = [(unit, column(name, "note", True)) for unit, name in parse_pairs(args.also_column, "--also-column")]
    where = [(column(name, "note", True), wanted.strip().lower()) for name, wanted in parse_pairs(args.where, "--where")]
    skip = [re.compile(pattern, re.I) for pattern in args.skip or []]

    def cell(row, position):
        return row[position].strip() if position is not None and position < len(row) else ""

    existing = Counter((e["at"][:10], round(e["value"], 2), (e.get("note") or "").strip().lower())
                       for e in ctx.entries())
    order = args.date_order
    added, duplicates, skipped, filtered, unreadable = [], [], [], 0, []
    read_total = added_total = duplicate_total = skipped_total = 0.0
    count = len(ctx.entries())
    for number, row in enumerate(table[1:], 2):
        if any(cell(row, position).lower() != wanted for position, wanted in where):
            filtered += 1
            continue
        at = import_date(cell(row, at_col), order)
        value = args.value if args.value is not None else money_number(cell(row, value_col))
        if at is None or value is None:
            unreadable.append({"row": number, "why": "no date" if at is None else "no amount",
                               "cells": row[:6]})
            continue
        if args.negate:
            value = -value
        note = cell(row, note_col) or None
        read_total += value
        if any(p.search(note or "") for p in skip):
            skipped.append({"row": number, "note": note, "value": value})
            skipped_total += value
            continue
        key = (at, round(value, 2), (note or "").lower())
        if existing[key] > 0:
            existing[key] -= 1
            duplicates.append(number)
            duplicate_total += value
            continue
        also = {}
        for unit, position in also_cols:
            measure = money_number(cell(row, position))
            if measure is not None:
                also[unit] = measure
        count += 1
        entry = {"id": f"e{count:04d}", "kind": args.kind or cell(row, kind_col) or "uncategorised",
                 "value": value, "unit": args.unit, "at": at, "note": note}
        if also:
            entry["also"] = also
        added.append(entry)
        added_total += value
    if not args.dry_run:
        for entry in added:
            append_jsonl(ctx.path("entries.jsonl"), entry)
    kinds = Counter(e["kind"] for e in added)
    out = {"ok": not unreadable, "rows": len(table) - 1, "added": len(added), "already_in_ledger": len(duplicates),
           "skipped": skipped, "filtered_out": filtered, "unreadable": unreadable,
           "sums": {"read": round(read_total, 2), "added": round(added_total, 2),
                    "already_in_ledger": round(duplicate_total, 2), "skipped": round(skipped_total, 2)},
           "balanced": abs(read_total - added_total - duplicate_total - skipped_total) < 0.005,
           "kinds": dict(kinds.most_common()), "entries": count if not args.dry_run else len(ctx.entries())}
    if kinds.get("uncategorised"):
        out["note"] = ctx.say(f"{kinds['uncategorised']} row(s) had no category and were added as `uncategorised`.",
                              f"有 {kinds['uncategorised']} 行没有分类，记为 `uncategorised`。")
    if args.dry_run:
        out["dry_run"] = True
    return out


def summarise(entries, start, end):
    kinds = {}
    for entry in entries:
        if not start <= parse_date(entry["at"]) <= end:
            continue
        cell = kinds.setdefault(entry["kind"], {"count": 0, "sum": 0.0, "values": [], "unit": None,
                                                "by_unit": {}})
        cell["count"] += 1
        cell["sum"] += entry["value"]
        cell["values"].append(entry["value"])
        cell["unit"] = entry.get("unit") or cell["unit"]
        measures = dict(entry.get("also") or {})
        if entry.get("unit"):
            measures[entry["unit"]] = entry["value"]
        for unit, value in measures.items():
            cell["by_unit"][unit] = round(cell["by_unit"].get(unit, 0.0) + value, 4)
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
    at_most = goal.get("direction") == "at_most"
    out = {"target": target, "per": per, "direction": "at_most" if at_most else "at_least"}
    if not cell or not cell.get("count"):
        out.update(actual=None, met=False, no_data=True)   # nothing recorded is not a goal met
        return out
    total = cell["sum"]
    actual = {"day": total / days, "week": total * 7 / days, "total": total,
              "entry": cell["mean"]}.get(per, total / days)
    out.update(actual=round(actual, 4), met=actual <= target if at_most else actual >= target)
    return out


def cmd_review(ctx, args):
    period = args.period or ctx.profile().get("review_period", "week")
    start, end, prev_start, prev_end = review_window(ctx, period, parse_date(args.end))
    days, prev_days = (end - start).days + 1, (prev_end - prev_start).days + 1
    entries = ctx.entries()
    current, previous = summarise(entries, start, end), summarise(entries, prev_start, prev_end)
    goals = ctx.profile().get("goals") or {}
    kinds, totals = {}, {}
    for kind in sorted(set(current) | set(previous) | set(goals)):
        cell = dict(current.get(kind) or {"count": 0, "sum": 0.0, "mean": None, "min": None,
                                           "max": None, "unit": (previous.get(kind) or {}).get("unit"),
                                           "by_unit": {}})
        cell["daily_mean"] = round(cell["sum"] / days, 4)
        before = previous.get(kind)
        cell["previous"] = {k: before[k] for k in ("count", "sum", "mean", "by_unit")} if before else None
        if before:
            delta = round(cell["sum"] - before["sum"], 4)
            cell["change"] = {"sum": delta,
                              "pct": round(100 * delta / before["sum"], 1) if before["sum"] else None}
        if kind in goals:
            cell["goal"] = goal_check(goals[kind], current.get(kind), days)
        for unit, value in cell["by_unit"].items():
            totals[unit] = round(totals.get(unit, 0.0) + value, 4)
        kinds[kind] = cell
    inside = [e for e in entries if start <= parse_date(e["at"]) <= end]
    waiting = pending_briefs(ctx)
    if waiting:
        unit_id = waiting[0]["unit_id"]
    else:
        issued, ids = issue_ids(ctx, 1)
        unit_id = ids[0]
        if not args.no_mark:
            issued["briefs"].append({"unit_id": unit_id, "period": period, "source": "review",
                                     "window": {"start": start.isoformat(), "end": end.isoformat()}})
            write_json(ctx.plan_file(), issued)
    if not args.no_mark:
        meta = ctx.meta()
        meta.setdefault("last_review", {})[period] = end.isoformat()
        meta.setdefault("last_window", {})[period] = {"start": start.isoformat(), "end": end.isoformat()}
        write_json(ctx.path("meta.json"), meta)
    out = {"period": period, "unit_id": unit_id, "days": days,
           "window": {"start": start.isoformat(), "end": end.isoformat()},
           "previous_window": {"start": prev_start.isoformat(), "end": prev_end.isoformat(),
                               "days": prev_days},
           "entries": sum(c["count"] for c in current.values()), "kinds": kinds,
           "totals_by_unit": totals, "marked": not args.no_mark,
           "list": [{k: e.get(k) for k in ("at", "kind", "value", "unit", "note", "also") if e.get(k) is not None}
                    for e in inside[-200:]]}
    if len(inside) > 200:
        out["list_note"] = ctx.say(f"The list holds the last 200 of {len(inside)} entries.",
                                   f"列表只放了 {len(inside)} 条里最近的 200 条。")
    if period == "week" and not args.end and days != 7:
        out["window_note"] = ctx.say(
            f"This window is {days} days, not 7: it starts the day after the last review ended, so "
            "nothing is reviewed twice or left out. Say so, and compare "
            "daily means, not totals. `--end YYYY-MM-DD` reviews a fixed 7 days.",
            f"这次的范围是 {days} 天，不是 7 天：从上次回顾结束的后一天算起，这样不会重复"
            "也不会漏掉。告诉对方这一点，对比时用日均，不要用总数。要固定 7 天就加 `--end YYYY-MM-DD`。")
    if not args.no_mark:
        out["next_due"] = (review_due(ctx)[3] or end).isoformat()
    if not out["entries"]:
        out["empty"] = ctx.say("No entries fall inside this window. Check the dates, or pass --end.",
                               "这段时间里没有记录。核对一下日期，或者用 --end 指定结束日。")
    return out



# ---------------------------------------------------------------- commands: recurring

CADENCES = (("weekly", 7, 5, 9), ("every two weeks", 14, 12, 17), ("monthly", 30.44, 26, 35),
            ("every two months", 61, 55, 67), ("quarterly", 91.3, 82, 100), ("every six months", 182.6, 170, 195),
            ("yearly", 365.25, 350, 380))
CADENCES_ZH = {"weekly": "每周", "every two weeks": "每两周", "monthly": "每月", "every two months": "每两个月",
               "quarterly": "每季度", "every six months": "每半年", "yearly": "每年"}


def merchant_key(note):
    """A merchant name without card numbers, order numbers, dates and punctuation."""
    text = str(note or "").lower()
    text = re.sub(r"(?:#|no\.?|ref|id)\s*[\w-]*\d[\w-]*", " ", text)
    text = re.sub(r"\d+", " ", text)
    text = re.sub(r"[^\w㐀-鿿]+", " ", text)
    return " ".join(w for w in text.split() if len(w) > 1 or re.match(r"[㐀-鿿]", w))


CADENCE_MONTHS = {"monthly": 1, "every two months": 2, "quarterly": 3, "every six months": 6, "yearly": 12}


def add_months(day, months):
    month = day.month - 1 + months
    year, month = day.year + month // 12, month % 12 + 1
    for last in (31, 30, 29, 28):
        try:
            return date(year, month, min(day.day, last))
        except ValueError:
            continue


def cadence_for(gaps):
    middle = sorted(gaps)[len(gaps) // 2]
    for name, days, low, high in CADENCES:
        if low <= middle <= high and all(low <= g <= high for g in gaps):
            return name, days
    return None, middle


def cmd_recurring(ctx, args):
    since = parse_date(args.since) if args.since else None
    kinds = set(args.kind or [])
    groups = {}
    for entry in ctx.entries():
        if kinds and entry["kind"] not in kinds:
            continue
        day = parse_date(entry["at"])
        if since and day < since:
            continue
        key = merchant_key(entry.get("note"))
        if key:
            groups.setdefault(key, []).append((day, abs(float(entry["value"])), entry))
    found, irregular = [], []
    for key, rows in groups.items():
        rows.sort(key=lambda r: r[0])
        days = sorted({r[0] for r in rows})
        if len(days) < args.min:
            continue
        gaps = [(b - a).days for a, b in zip(days, days[1:])]
        cadence, every = cadence_for(gaps)
        amounts = [r[1] for r in rows]
        jumps = [i for i in range(1, len(amounts))
                 if abs(amounts[i] - amounts[i - 1]) > args.tolerance * max(amounts[i - 1], 0.01)]
        if cadence is None or len(jumps) > 1:
            irregular.append({"merchant": rows[-1][2].get("note"), "count": len(rows),
                              "gaps_days": gaps[-6:]})
            continue
        last_day, last_amount, last_entry = rows[-1]
        if len(rows) != len(days):
            last_amount = round(sum(r[1] for r in rows if r[0] == last_day), 2)
        expected = (add_months(last_day, CADENCE_MONTHS[cadence]) if cadence in CADENCE_MONTHS
                    else last_day + timedelta(days=round(every)))
        _, _, low, high = next(c for c in CADENCES if c[0] == cadence)
        item = {"merchant": last_entry.get("note"), "kind": last_entry["kind"], "amount": round(last_amount, 2),
                "unit": last_entry.get("unit"), "interval": ctx.say(cadence, CADENCES_ZH[cadence]),
                "every_days": round(every, 1), "count": len(rows), "first": days[0].isoformat(),
                "last": last_day.isoformat(), "next_expected": expected.isoformat(),
                "per_year": round(last_amount * 365.25 / every, 2)}
        moves = [i for i in range(1, len(amounts)) if abs(amounts[i] - amounts[i - 1]) > 0.005 * max(amounts[i - 1], 1)]
        if moves:
            i = moves[-1]
            item["price_change"] = {"from": round(amounts[i - 1], 2), "to": round(amounts[i], 2),
                                    "since": rows[i][0].isoformat()}
        if (ctx.today - last_day).days > high:
            item["overdue"] = True
        found.append(item)
    found.sort(key=lambda x: -x["per_year"])
    units = {x["unit"] for x in found}
    out = {"ok": True, "recurring": found, "count": len(found),
           "per_year_total": (round(sum(x["per_year"] for x in found if not x.get("overdue")), 2)
                              if len(units) <= 1 else None),
           "irregular": irregular,
           "note": ctx.say(
               f"Only merchants with {args.min} or more charges are checked, so a new subscription or a yearly one "
               "charged once is not here: look for those in the entries. `overdue` means no charge came when one "
               "was due, which can mean it was cancelled; the yearly total leaves those out. `price_change` gives the latest change of amount and the day it started; a series with more than one large jump is listed as irregular.",
               f"只看扣款 {args.min} 次及以上的商家，新开的订阅和只扣过一次的年费不会出现在这里，要到记录里找。"
               "`overdue` 表示该扣的时候没有扣，可能已经取消，一年合计里不算这些。`price_change` 是最近一次金额变化及开始的日期；金额大幅跳动不止一次的，列为不规律。")}
    if len(units) > 1:
        out["per_year_by_unit"] = {}
        for x in (x for x in found if not x.get("overdue")):
            out["per_year_by_unit"][x["unit"] or ""] = round(out["per_year_by_unit"].get(x["unit"] or "", 0)
                                                              + x["per_year"], 2)
    if args.out:
        import csv
        path = Path(args.out).expanduser()
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as fh:
            writer = csv.writer(fh)
            writer.writerow(["merchant", "amount", "unit", "interval", "next_expected", "per_year", "count",
                             "last", "price_change", "overdue"])
            for x in found:
                change = x.get("price_change")
                writer.writerow([x["merchant"], x["amount"], x["unit"] or "", x["interval"], x["next_expected"],
                                 x["per_year"], x["count"], x["last"],
                                 f"{change['from']} -> {change['to']} ({change['since']})" if change else "",
                                 "yes" if x.get("overdue") else ""])
        out["out"] = str(path.resolve())
    return out


# ---------------------------------------------------------------- commands: progress

MINUTE_UNITS = {"min": 1.0, "mins": 1.0, "minute": 1.0, "minutes": 1.0, "分钟": 1.0, "分": 1.0,
                "h": 60.0, "hr": 60.0, "hour": 60.0, "hours": 60.0, "小时": 60.0}


def entry_minutes(entry):
    """Minutes in a ledger entry, from its unit or one of its --also measures; None if it has none."""
    measures = dict(entry.get("also") or {})
    if entry.get("unit"):
        measures[entry["unit"]] = entry["value"]
    for unit, value in measures.items():
        factor = MINUTE_UNITS.get(str(unit).strip().lower())
        if factor is not None:
            return float(value) * factor
    return None


def plan_sessions(path):
    data = read_json(path)
    if data is None:
        raise Fail(f"no file at {path}")
    rows = data
    if isinstance(data, dict):
        rows = data.get("sessions") or data.get("events") or []
    if not isinstance(rows, list) or not rows:
        raise Fail("the plan needs a list of sessions, each with a start and minutes (or an end)")
    sessions, problems = [], []
    for index, row in enumerate(rows, 1):
        if not isinstance(row, dict) or not row.get("start"):
            problems.append({"session": index, "problem": "no start"})
            continue
        day = parse_date(row["start"])
        minutes = row.get("minutes")
        if minutes is None and row.get("end") and len(str(row["start"])) > 10:
            try:
                start = datetime.fromisoformat(str(row["start"]).replace("Z", "+00:00"))
                end = datetime.fromisoformat(str(row["end"]).replace("Z", "+00:00"))
                minutes = (end - start).total_seconds() / 60
            except ValueError:
                minutes = None
        try:
            minutes = float(minutes)
        except (TypeError, ValueError):
            problems.append({"session": index, "day": day.isoformat(),
                             "problem": "no length: give minutes, or a start and end time"})
            continue
        if minutes <= 0:
            problems.append({"session": index, "day": day.isoformat(), "problem": "length is not above zero"})
            continue
        sessions.append({"session": index, "day": day.isoformat(), "minutes": round(minutes, 1),
                         "title": row.get("title") or row.get("summary") or "", "kind": row.get("kind")})
    return sessions, problems


def cmd_progress(ctx, args):
    sessions, problems = plan_sessions(args.file)
    if not sessions:
        raise Fail("no session in the plan has a start and a length")
    first = min(parse_date(x["day"]) for x in sessions)
    end = parse_date(args.end) if args.end else min(ctx.today, first - timedelta(days=1))
    start = end - timedelta(days=6)
    kinds = set(args.kind or [])
    worked, efforts, days_trained = [], [], set()
    for entry in ctx.entries():
        day = parse_date(entry["at"])
        if not start <= day <= end:
            continue
        if entry["kind"] == args.effort_kind:
            efforts.append(float(entry["value"]))
            continue
        if kinds and entry["kind"] not in kinds:
            continue
        minutes = entry_minutes(entry)
        if minutes is not None:
            worked.append(minutes)
            days_trained.add(day.isoformat())
    last = round(sum(worked), 1) if args.last is None else float(args.last)
    effort = (round(sum(efforts) / len(efforts), 1) if efforts else None) if args.effort is None else args.effort
    kept = (ctx.meta().get("progress") or {}).get("sessions") or []
    missed_days = sorted({x["day"] for x in kept
                          if start.isoformat() <= x["day"] <= end.isoformat() and x["day"] not in days_trained})
    missed = len(missed_days) if args.missed is None else args.missed
    planned = round(sum(x["minutes"] for x in sessions), 1)
    hard = effort is not None and effort > args.hard
    hold = hard or missed > 0
    out = {"window": {"start": start.isoformat(), "end": end.isoformat()},
           "last_week": {"minutes": last, "sessions": len(worked) if args.last is None else None,
                         "mean_effort": effort, "missed": missed,
                         "missed_days": missed_days if args.missed is None else None,
                         "from_ledger": args.last is None},
           "next": {"minutes": planned, "sessions": len(sessions),
                    "first": first.isoformat(), "last": max(x["day"] for x in sessions),
                    "by_day": {}},
           "rule": {"cap_pct": args.cap, "hard_effort_above": args.hard}}
    for x in sessions:
        out["next"]["by_day"][x["day"]] = round(out["next"]["by_day"].get(x["day"], 0) + x["minutes"], 1)
    if last <= 0:
        out["rule"].update(limit_minutes=None, reason="no_history")
        out["note"] = ctx.say(
            "Nothing with minutes was recorded in the week before, so there is no number to raise by 10 "
            "percent. Start with short, easy sessions, and say so in the plan.",
            "前一周没有记下带分钟数的训练，没有基数可以加 10%。先排短而轻松的课，并在计划里写明这一点。")
    else:
        limit = round(last if hold else last * (1 + args.cap / 100.0), 1)
        reason = "hold_after_hard_week" if hard else "hold_after_missed" if missed else "raise"
        out["rule"].update(limit_minutes=limit, reason=reason)
        if planned > limit + 0.5:
            problems.append({"problem": "over_limit", "planned": planned, "limit": limit,
                             "over_by": round(planned - limit, 1)})
            out["note"] = ctx.say(
                f"The plan has {planned:g} minutes and the limit is {limit:g} minutes "
                + ("(no rise after a hard or missed week). " if hold else f"({args.cap:g} percent over last week). ")
                + "Shorten or drop sessions and check again.",
                f"计划共 {planned:g} 分钟，上限是 {limit:g} 分钟"
                + ("（上周太累或有课没练，这周不加量）。" if hold else f"（比上周最多多 {args.cap:g}%）。")
                + "缩短或删掉几节课后再查一次。")
    out["problems"] = problems
    out["ok"] = not problems
    if out["ok"] and not args.dry_run:
        meta = ctx.meta()
        meta["progress"] = {"checked": ctx.now(), "minutes": planned,
                            "sessions": [{"day": x["day"], "minutes": x["minutes"]} for x in sessions]}
        write_json(ctx.path("meta.json"), meta)
        out["kept"] = True
    return out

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
    result = {"ok": True, "job": job, "originals_intact": not changed}
    if args.index:
        job["index"] = result["index"] = index_check(job, args.index, args.column)
        result["ok"] = not result["index"]["problems"]
    write_json(manifest, job)
    return result


INDEX_ORIGINAL = ("original", "original file", "original_file", "source", "input", "原文件", "原件", "源文件")
INDEX_NAME = ("new name", "new_name", "name", "file", "filename", "新文件名", "文件名", "名称")


def index_check(job, index, column=None):
    """Every input once in the index's original-file column, and no two rows with the same new name."""
    import csv
    with open(str(index), newline="", encoding="utf-8-sig") as handle:
        table = [row for row in csv.reader(handle) if any(cell.strip() for cell in row)]
    if not table:
        raise Fail(f"{index} is empty")
    header = [cell.strip().lower() for cell in table[0]]
    wanted = [column.strip().lower()] if column else INDEX_ORIGINAL
    found = next((header.index(name) for name in wanted if name in header), None)
    if found is None:
        raise Fail(f"{index} has no column for the original file (one of: {', '.join(wanted)}); "
                   "name it with --column")
    named = next((header.index(name) for name in INDEX_NAME if name in header and header.index(name) != found), None)
    rows = table[1:]
    def key(text):
        return Path(text.strip()).name.lower()
    listed = [key(row[found]) if found < len(row) else "" for row in rows]
    inputs = [Path(i["path"]).name.lower() for i in job["inputs"]]
    missing = [Path(i["path"]).name for i in job["inputs"] if key(i["path"]) not in listed]
    repeated = sorted({name for name in inputs if listed.count(name) > 1})
    unknown = sorted({name for name in listed if name and name not in inputs})
    blank = [number for number, name in enumerate(listed, 2) if not name]
    names = [row[named].strip().lower() for row in rows if named is not None and named < len(row) and row[named].strip()]
    clashes = sorted({name for name in names if names.count(name) > 1})
    problems = []
    if missing:
        problems.append(f"{len(missing)} input(s) are not in the index: " + ", ".join(missing[:10]))
    if repeated:
        problems.append("listed more than once: " + ", ".join(repeated[:10]))
    if unknown:
        problems.append("in the index but not an input of this job: " + ", ".join(unknown[:10]))
    if blank:
        problems.append("rows with no original file: " + ", ".join(str(n) for n in blank[:10]))
    if clashes:
        problems.append("two rows share a new name: " + ", ".join(clashes[:10]))
    return {"rows": len(rows), "inputs": len(inputs), "problems": problems,
            "name_column": table[0][named].strip() if named is not None else None}


def cmd_job_list(ctx, args):
    jobs = open_jobs(ctx) if args.open else ctx.jobs()
    return {"jobs": jobs, "open": sum(j["status"] == "open" for j in jobs)}


# ---------------------------------------------------------------- engine: each loop's ranking and how it adapts
#
# Every loop is a graph with one cycle: the engine writes a brief, the stages make a unit, the person
# reacts, the reaction updates memory, memory steers the engine. The engine is an algorithm borrowed from
# the large platforms that run the same kind of loop for millions of people, cut down to one person.

def _pair(en, zh):
    return {"en": en, "zh": zh}


ENGINES = {
    "feed": {
        "name": _pair("Recommender", "推荐系统"),
        "from": _pair("the recall, ranking and re-ranking pipeline behind the YouTube, TikTok and Toutiao feeds",
                      "YouTube、抖音、今日头条信息流背后的「召回 → 排序 → 重排」流水线"),
        "steps": [
            ("recall", _pair("Recall: queued requests, series in progress, interests and any candidates passed in",
                             "召回：点名的要求、在讲的系列、兴趣，以及传进来的候选")),
            ("score", _pair("Score: affinity × freshness × length fit × series boost",
                            "排序：兴趣匹配 × 新鲜度 × 长度匹配 × 系列加成")),
            ("explore", _pair("Explore: Thompson sampling on each topic's Beta posterior, so untried topics still get turns",
                              "探索：对每个主题的 Beta 后验做汤普森采样，没试过的主题也有机会")),
            ("rerank", _pair("Re-rank: maximal marginal relevance, so one topic does not fill the whole day",
                             "重排：最大边际相关（MMR），不让一个主题占满一天")),
        ],
        "learns": _pair("Stars per unit, notes such as \"too long\", and every `pick`.",
                        "每份的星级、「太长」这类评价，以及每次 `pick`。"),
    },
    "coach": {
        "name": _pair("Knowledge tracing", "掌握度追踪"),
        "from": _pair("Duolingo's half-life regression (Settles and Meeder, 2016) on top of Anki-style spaced review",
                      "多邻国的半衰期回归（Settles 和 Meeder，2016），叠在 Anki 式间隔复习之上"),
        "steps": [
            ("features", _pair("Features per card: how often it was right and how often it was missed",
                               "每张卡的特征：答对几次、答错几次")),
            ("half-life", _pair("Half-life h = 2^(θ·x) days", "半衰期 h = 2^(θ·x) 天")),
            ("recall", _pair("Recall now p = 2^(−days since last review / h)", "当前记得的概率 p = 2^(−距上次复习天数 / h)")),
            ("order", _pair("Order: weakest first; mastery per tag is the mean of p", "排序：最容易忘的先练；每个标签的掌握度是 p 的平均")),
        ],
        "learns": _pair("Every `grade` moves θ one gradient step toward what really happened.",
                        "每次 `grade` 都让 θ 朝实际结果走一步梯度。"),
    },
    "studio": {
        "name": _pair("Creative bandit", "创意多臂老虎机"),
        "from": _pair("the template and creative testing of CapCut and ad platforms, where each style choice is an arm",
                      "剪映模板和广告平台的创意测试：每种风格选择都是一只「臂」"),
        "steps": [
            ("arms", _pair("Arms: every value of every style dimension the blueprint tracks",
                           "臂：蓝图记录的每个风格维度上的每个取值")),
            ("sample", _pair("Sample: Thompson sampling on stars for that value", "采样：按这个取值得到的星级做汤普森采样")),
            ("recommend", _pair("Recommend: the best value per dimension, or the best of the presets passed in",
                                "推荐：每个维度取最好的值，或在传进来的预设里排出最好的")),
        ],
        "learns": _pair("Stars on units logged with those tags, and every `pick`.",
                        "带这些标签记录的成品得到的星级，以及每次 `pick`。"),
    },
    "ledger": {
        "name": _pair("Anomaly and trend detection", "异常和趋势检测"),
        "from": _pair("the unusual-charge alerts and spending insights of banking and budgeting apps",
                      "银行和记账 App 的异常扣款提醒与消费洞察"),
        "steps": [
            ("baseline", _pair("Baseline: median and MAD per kind and per merchant", "基线：每个类别、每个商户的中位数和 MAD")),
            ("score", _pair("Score: robust z = 0.6745 (x − median) / MAD; a fixed amount that changes is a price change",
                            "打分：稳健 z = 0.6745 (x − 中位数) / MAD；固定金额变了算价格变动")),
            ("flag", _pair("Flag: |z| ≥ 3.5 (Iglewicz and Hoaglin)", "标记：|z| ≥ 3.5（Iglewicz 和 Hoaglin 的阈值）")),
            ("trend", _pair("Trend: this week against the exponentially weighted weeks before",
                            "趋势：本周和此前各周的指数加权平均相比")),
        ],
        "learns": _pair("Every entry moves the baseline.", "每记一笔，基线都会跟着变。"),
    },
    "guide": {
        "name": _pair("Learning to rank", "排序学习"),
        "from": _pair("the pairwise learning to rank behind Airbnb and Booking search results",
                      "Airbnb、Booking 搜索结果背后的成对排序学习"),
        "steps": [
            ("filter", _pair("Filter: an option that breaks a hard limit is left out, with the reason",
                             "过滤：超出硬性限制的选项去掉，并写明原因")),
            ("normalise", _pair("Normalise: each criterion to 0–1, in the direction that is better",
                                "归一：每个标准换算到 0–1，按「越高越好」或「越低越好」")),
            ("score", _pair("Score: weighted sum, with what each criterion contributed",
                            "打分：加权求和，并列出每个标准各贡献多少")),
        ],
        "learns": _pair("Every `pick` moves weight toward the criteria on which the chosen option beat the ones ranked above it.",
                        "每次 `pick`，权重会移向「被选中的那个胜过排在它前面的」那些标准。"),
    },
}

# Engine settings. A blueprint's `native.settings` adapt them to the app's own algorithm (a news feed ages in hours,
# a serial never does); the person's `rank` settings in the profile win over both.
RANK_DEFAULTS = {"half_life_days": 3.0, "diversity": 0.3, "z": 3.5, "explore": 1.0, "series_boost": 1.15,
                 "target_recall": 0.7, "learn_rate": 0.1}
RANK_BOUNDS = {"half_life_days": (0.05, 3650.0), "diversity": (0.0, 1.0), "z": (1.5, 8.0), "explore": (0.0, 1.0),
               "series_boost": (1.0, 3.0), "target_recall": (0.5, 0.99), "learn_rate": (0.005, 0.5)}
HLR_THETA = [0.0, 2.0, -1.5]   # bias, sqrt(1 + right), sqrt(1 + wrong): a new card has a half-life of about 1.4 days
HLR_RATE = 0.05


def text_in(value, lang):
    if isinstance(value, dict) and ("en" in value or "zh" in value):
        return value.get(lang) or value.get("en") or ""
    return value


def describe_engine(loop, lang="en"):
    spec = ENGINES[loop]
    return {"loop": loop, "name": text_in(spec["name"], lang), "from": text_in(spec["from"], lang),
            "steps": [{"id": sid, "text": text_in(text, lang)} for sid, text in spec["steps"]],
            "learns": text_in(spec["learns"], lang)}


def _short(text, limit=60):
    text = re.split(r"[:：;；。]|, |，", str(text or ""), maxsplit=1)[0].strip()
    if len(text) <= limit:
        return text
    cut = text[:limit - 1]
    return (cut.rsplit(" ", 1)[0] if " " in cut else cut).rstrip() + "…"


def loop_graph(bp, lang="en"):
    """The blueprint as a graph: inputs, engine, stages, unit, person, signal, memory, with one feedback cycle."""
    lang = lang if lang in ("en", "zh") else "en"
    zh = lang == "zh"
    loop = bp["loop"]
    stages = bp.get("stages") or []
    rhythm = bp.get("rhythm") or {}
    caps = bp.get("caps") or {}
    preferred = set(caps.get("preferred") or [])
    engine = describe_engine(loop, lang)
    nodes = [{"id": "rhythm", "kind": "trigger",
              "label": text_in(rhythm.get("default"), lang) or ("随叫随到" if zh else "on demand")}]
    edges = []
    for i, source in enumerate(bp.get("sources") or [], 1):
        nodes.append({"id": f"source-{i}", "kind": "source", "label": _short(text_in(source, lang)),
                      "detail": text_in(source, lang)})
        edges.append({"from": f"source-{i}", "to": "engine", "kind": "input"})
    nodes.append({"id": "engine", "kind": "algorithm", "label": engine["name"], "detail": engine})
    edges.append({"from": "rhythm", "to": "engine", "kind": "trigger"})
    successors = set()
    for i, stage in enumerate(stages):
        sid = "stage:" + stage["id"]
        needs = list(stage.get("needs") or [])
        node = {"id": sid, "kind": "stage", "label": stage["id"], "needs": needs,
                "fallback": sorted((stage.get("fallback") or {}).keys()),
                "detail": text_in(stage.get("do"), lang)}
        after = stage_after(stages, i)
        for a in after or ["engine"]:
            edges.append({"from": "stage:" + a if a != "engine" else "engine", "to": sid,
                          "kind": "brief" if a == "engine" else "flow"})
            successors.add(a)
        if stage.get("when"):
            node["when"] = text_in(stage["when"], lang)
        if stage.get("repeat"):
            node["repeat"] = {"until": text_in(stage["repeat"].get("until"), lang), "max": stage["repeat"].get("max")}
            edges.append({"from": sid, "to": sid, "kind": "repeat", "label": node["repeat"]["until"]})
        gate = stage.get("gate")
        if gate:
            node["gate"] = {"kind": gate.get("kind"), "ask": text_in(gate.get("ask"), lang)}
            edges.append({"from": sid, "to": "person", "kind": "confirm", "gate": gate.get("kind"),
                          "label": text_in(gate.get("ask"), lang)})
        for back in stage_backs(stage):
            edges.append({"from": sid, "to": "stage:" + back["to"], "kind": "back",
                          "label": text_in(back.get("when"), lang)})
        nodes.append(node)
    ends = [s["id"] for s in stages if s["id"] not in successors]
    native = bp.get("native") or {}
    if native:
        nodes[[n["id"] for n in nodes].index("engine")]["native"] = {
            "name": text_in(native.get("name"), lang), "does": text_in(native.get("does"), lang),
            "here": text_in(native.get("here"), lang), "settings": native.get("settings") or {}}
    unit = bp.get("unit") or {}
    feedback = bp.get("feedback") or {}
    state = bp.get("state") or {}
    tunes = [text_in(x, lang) for x in feedback.get("tunes") or []]
    nodes += [
        {"id": "unit", "kind": "output", "label": text_in(unit.get("name"), lang), "format": unit.get("format")},
        {"id": "person", "kind": "person", "label": "你" if zh else "you"},
        {"id": "signal", "kind": "signal", "label": "评价" if zh else "rating",
         "detail": text_in(feedback.get("signal"), lang)},
        {"id": "memory", "kind": "state", "label": "记忆" if zh else "memory",
         "arms": list(state.get("arms") or []), "keys": sorted((state.get("profile") or {}).keys())},
    ]
    for end in ends:
        side = next(s for s in stages if s["id"] == end).get("when")
        edges.append({"from": "stage:" + end, "to": "person" if side else "unit",
                      "kind": "instead" if side else "makes"})
    edges += [{"from": "unit", "to": "person", "kind": "delivers"},
              {"from": "person", "to": "signal", "kind": "reacts"},
              {"from": "signal", "to": "memory", "kind": "updates", "tunes": tunes},
              {"from": "memory", "to": "engine", "kind": "steers"}]
    # the main path round the loop: back from the last stage that makes the unit, through the longest branch
    by_id = {s["id"]: (i, s) for i, s in enumerate(stages)}
    makers = [e for e in ends if not by_id[e][1].get("when")] or ends
    path, here = [], makers[-1] if makers else None
    depth = {}
    for i, stage in enumerate(stages):
        depth[stage["id"]] = 1 + max((depth[a] for a in stage_after(stages, i)), default=0)
    while here:
        path.append(here)
        options = stage_after(stages, by_id[here][0])
        here = max(options, key=lambda a: (not by_id[a][1].get("when"), depth[a], -by_id[a][0])) if options else None
    cycle = ["engine"] + ["stage:" + sid for sid in reversed(path)] + ["unit", "person", "signal", "memory", "engine"]
    blast = {}
    for stage in stages:
        for cap in stage.get("needs") or []:
            blast.setdefault(cap, []).append(stage["id"])
    unguarded = [{"stage": s["id"], "cap": c} for s in stages for c in s.get("needs") or []
                 if c in preferred and c not in (s.get("fallback") or {})]
    ids = [s["id"] for s in stages]
    gated = [i for i, s in enumerate(stages) if s.get("gate")]
    inner = [{"from": s["id"], "to": b["to"], "span": ids.index(s["id"]) - ids.index(b["to"]),
              "when": text_in(b.get("when"), lang)} for s in stages for b in stage_backs(s)]
    waves = stage_waves(stages)
    level = {sid: k for k, wave in enumerate(waves, 1) for sid in wave}
    return {"id": bp.get("id"), "loop": loop, "nodes": nodes, "edges": edges,
            "cycle": cycle, "analysis": {
                "steps_to_feedback": len(waves) + 2,
                "waves": waves,
                "parallel": [w for w in waves if len(w) > 1],
                "conditional": [{"stage": s["id"], "when": text_in(s["when"], lang)} for s in stages if s.get("when")],
                "repeats": [{"stage": s["id"], "until": text_in(s["repeat"].get("until"), lang),
                             "max": s["repeat"].get("max")} for s in stages if s.get("repeat")],
                "ends": ends,
                "stages_by_capability": blast,
                "unguarded": unguarded,
                "gates": [{"stage": stages[i]["id"], "kind": stages[i]["gate"].get("kind")} for i in gated],
                "steps_before_you_see_it": min(level[stages[i]["id"]] for i in gated) if gated else len(waves) + 1,
                "inner_loops": inner,
                "tunes": tunes,
                "engine": engine["name"],
                "tuned_after": text_in(native.get("name"), lang) if native else None}}


def graph_mermaid(graph):
    def q(text):
        return '"' + str(text).replace('"', "'") + '"'
    out = ["flowchart LR"]
    for node in graph["nodes"]:
        key = node["id"].replace(":", "_").replace("-", "_")
        label = node["label"]
        shape = {"algorithm": "{{%s}}", "state": "[(%s)]", "person": "((%s))", "output": "[/%s/]",
                 "source": "[%s]", "trigger": "([%s])", "signal": ">%s]"}.get(node["kind"], "[%s]")
        out.append("  " + key + shape % q(label))
    for edge in graph["edges"]:
        a, b = (edge[k].replace(":", "_").replace("-", "_") for k in ("from", "to"))
        arrow = "-.->" if edge["kind"] in ("reacts", "updates", "steers", "back", "confirm", "repeat", "instead") else "-->"
        label = edge.get("label") if edge["kind"] in ("back", "confirm", "repeat") else edge["kind"]
        out.append(f"  {a} {arrow}|{q(label)}| {b}")
    return "\n".join(out) + "\n"


def graph_dot(graph):
    def q(text):
        return '"' + str(text).replace("\\", "/").replace('"', "'") + '"'
    shapes = {"algorithm": "hexagon", "state": "cylinder", "person": "circle", "output": "note",
              "source": "box", "trigger": "oval", "signal": "cds", "stage": "box"}
    out = ["digraph " + q(graph.get("id") or "loop") + " {", "  rankdir=LR;", '  node [fontname="Helvetica"];']
    for node in graph["nodes"]:
        out.append(f"  {q(node['id'])} [label={q(node['label'])}, shape={shapes.get(node['kind'], 'box')}];")
    for edge in graph["edges"]:
        style = ", style=dashed" if edge["kind"] in ("reacts", "updates", "steers", "back", "confirm", "repeat", "instead") else ""
        label = edge.get("label") if edge["kind"] in ("back", "confirm", "repeat") else edge["kind"]
        out.append(f"  {q(edge['from'])} -> {q(edge['to'])} [label={q(label)}{style}];")
    out.append("}")
    return "\n".join(out) + "\n"


def engine_state(ctx):
    return read_json(ctx.path("engine.json"), {})


def save_engine(ctx, state):
    write_json(ctx.path("engine.json"), state)


def rank_settings(ctx):
    out = dict(RANK_DEFAULTS)
    native = (ctx.bp.get("native") or {}).get("settings")
    for source in (native, ctx.profile().get("rank")):
        if isinstance(source, dict):
            for key, value in source.items():
                if key in out and isinstance(value, (int, float)) and not isinstance(value, bool):
                    out[key] = float(value)
    for key, (lo, hi) in RANK_BOUNDS.items():
        out[key] = min(hi, max(lo, out[key]))
    return out


def native_name(ctx):
    native = ctx.bp.get("native") or {}
    return ctx.t(native.get("name")) if native.get("name") else None


def read_items(ctx, path, key):
    if not path:
        return None, {}
    data = read_json(Path(path).expanduser())
    if data is None:
        raise Fail(ctx.say(f"cannot read {path}", f"读不到 {path}"))
    extra = {}
    if isinstance(data, dict):
        extra = {k: v for k, v in data.items() if k != key}
        data = data.get(key)
    if not isinstance(data, list) or not all(isinstance(i, dict) for i in data):
        raise Fail(ctx.say(f"{path} must be a list of objects, or {{\"{key}\": [...]}}",
                           f"{path} 要是对象列表，或 {{\"{key}\": [...]}}"))
    for n, item in enumerate(data, 1):
        item.setdefault("id", str(n))
        item["id"] = str(item["id"])
    return data, extra


def words_of(text):
    text = str(text or "").lower()
    return set(re.findall(r"[a-z0-9]+", text)) | set(re.findall(r"[一-鿿]", text))


def similarity(a, b):
    if a.get("topic") and a.get("topic") == b.get("topic"):
        return 1.0
    wa, wb = words_of(a.get("title")), words_of(b.get("title"))
    return 0.8 * len(wa & wb) / len(wa | wb) if wa and wb else 0.0


def mmr(scored, diversity, n):
    """Greedy maximal marginal relevance: relevance minus the closest match already chosen."""
    chosen, rest = [], list(scored)
    top = max((s["score"] for s in rest), default=0) or 1.0
    while rest and len(chosen) < n:
        best, best_value = None, None
        for item in rest:
            near = max((similarity(item, c) for c in chosen), default=0.0)
            value = (1 - diversity) * item["score"] / top - diversity * near
            if best_value is None or value > best_value:
                best, best_value = item, value
        best["parts"]["diversity_penalty"] = round(
            diversity * max((similarity(best, c) for c in chosen), default=0.0), 3)
        best["final"] = round(best_value, 4)
        chosen.append(best)
        rest.remove(best)
    return chosen


def age_days(ctx, stamp):
    day = parse_date(str(stamp)[:10]) if stamp else None
    return None if day is None else max(0, (ctx.today - day).days)


def rank_feed(ctx, items, n):
    table = arms(ctx)
    params = rank_settings(ctx)
    rows = {r["topic"]: r for r in series_rows(ctx)}
    size = ctx.profile().get("size")
    if items is None:
        items = [{"id": i["id"], "title": i["text"], "topic": i.get("tag"), "request": True}
                 for i in ctx.queue()["items"] if i.get("status", "queued") == "queued"]
        items += [{"id": name, "title": name, "topic": name} for name, arm in sorted(table.items())
                  if arm["weight"] > -1 and not arm.get("learned")]
    scored, left_out = [], []
    for item in items:
        topic = item.get("topic")
        arm = table.get(topic) if topic else None
        if arm and arm["weight"] <= -1:
            left_out.append({"id": item["id"], "reason": ctx.say(f"{topic} is set to never", f"「{topic}」设成了永不出现")})
            continue
        # A topic the person never named starts below their interests, as a new creator does on a platform:
        # it can still win a turn through sampling, and every rating or pick moves it from there.
        alpha, beta = (arm["alpha"], arm["beta"]) if arm else (1.0, 2.0)
        mean = alpha / (alpha + beta)
        sample = mean + params["explore"] * (ctx.rng.betavariate(alpha, beta) - mean)
        age = age_days(ctx, item.get("published"))
        fresh = 0.5 ** (age / params["half_life_days"]) if age is not None else 1.0
        fit = 1.0
        if isinstance(item.get("size"), (int, float)) and isinstance(size, (int, float)) and size > 0:
            fit = math.exp(-((item["size"] - size) / size) ** 2)
        row = rows.get(topic)
        boost = params["series_boost"] if row and row["delivered"] < row["of"] else 1.0
        if item.get("request"):
            boost *= 2.0
        parts = {"affinity": round(sample, 3), "affinity_mean": round(mean, 3),
                 "freshness": round(fresh, 3), "fit": round(fit, 3), "boost": round(boost, 2)}
        scored.append(dict(item, score=round(sample * fresh * fit * boost, 4), parts=parts))
    ranked = mmr(scored, params["diversity"], n or len(scored))
    shown = {k: params[k] for k in ("half_life_days", "diversity", "explore", "series_boost")}
    return {"ranked": ranked, "left_out": left_out, "settings": shown}


def review_counts(ctx):
    counts = {}
    for row in read_jsonl(ctx.path("reviews.jsonl")):
        cell = counts.setdefault(row["card"], {"right": 0.0, "wrong": 0.0, "last": None})
        if row["grade"] == "again":
            cell["wrong"] += 1
        else:
            cell["right"] += 0.5 if row["grade"] == "hard" else 1.0
        cell["last"] = row["date"]
    return counts


def hlr_theta(ctx):
    theta = (engine_state(ctx).get("hlr") or {}).get("theta")
    return list(theta) if isinstance(theta, list) and len(theta) == 3 else list(HLR_THETA)


def hlr_x(cell):
    return [1.0, math.sqrt(1 + cell["right"]), math.sqrt(1 + cell["wrong"])]


def hlr_half_life(theta, x):
    return 2 ** max(-4.0, min(9.0, sum(a * b for a, b in zip(theta, x))))


def hlr_recall(theta, x, days):
    return 2 ** (-max(0.0, days) / hlr_half_life(theta, x))


def hlr_update(ctx, card_id, recalled):
    """One gradient step of the log loss on this review, before the review is stored."""
    cell = review_counts(ctx).get(card_id)
    if not cell or not cell["last"]:
        return None
    days = (ctx.today - parse_date(cell["last"])).days
    if days < 1:
        return None
    state = engine_state(ctx)
    theta, x = hlr_theta(ctx), hlr_x(cell)
    h = hlr_half_life(theta, x)
    p = min(0.99, max(0.01, 2 ** (-days / h)))
    y = 1.0 if recalled else 0.0
    scale = (p - y) / (1 - p) * math.log(2) ** 2 * days / h
    scale = max(-2.0, min(2.0, scale))
    theta = [round(t - HLR_RATE * scale * xi, 5) for t, xi in zip(theta, x)]
    hlr = state.setdefault("hlr", {})
    hlr.update(theta=theta, updates=int(hlr.get("updates", 0)) + 1,
               log_loss=round(-(y * math.log(p) + (1 - y) * math.log(1 - p)), 4))
    save_engine(ctx, state)
    return {"predicted": round(p, 3), "recalled": recalled, "theta": theta}


def rank_coach(ctx, n):
    theta, counts = hlr_theta(ctx), review_counts(ctx)
    target = rank_settings(ctx)["target_recall"]
    rows, tags = [], {}
    for card in ctx.cards()["cards"]:
        if not card.get("seen"):
            continue
        cell = counts.get(card["id"]) or {"right": 0.0, "wrong": 0.0, "last": card.get("last")}
        last = parse_date(cell.get("last") or card.get("last") or ctx.today.isoformat())
        days = max(0, (ctx.today - last).days)
        x = hlr_x(cell)
        p = hlr_recall(theta, x, days)
        rows.append({"id": card["id"], "front": card["front"], "tag": card.get("tag"),
                     "p_recall": round(p, 3), "half_life_days": round(hlr_half_life(theta, x), 2),
                     "days_since": days, "due": card.get("due")})
        tags.setdefault(card.get("tag") or "-", []).append(p)
    every = rows
    # due by its box, or because the model says recall has fallen below the target
    rows = [r for r in rows if (parse_date(r["due"]) if r.get("due") else ctx.today) <= ctx.today
            or r["p_recall"] < target]
    rows.sort(key=lambda r: (r["p_recall"], r["id"]))
    mastery = {k: {"cards": len(v), "mastery": round(sum(v) / len(v), 3)} for k, v in sorted(tags.items())}
    return {"ranked": rows[:n] if n else rows, "not_due": len(every) - len(rows), "mastery": mastery,
            "expected_recall": round(sum(r["p_recall"] for r in every) / len(every), 3) if every else None,
            "at_risk": sum(r["p_recall"] < target for r in every), "target_recall": target, "theta": theta,
            "new_waiting": sum(1 for c in ctx.cards()["cards"] if not c.get("seen"))}


def tag_posteriors(ctx):
    dims = (ctx.bp.get("state") or {}).get("arms") or []
    table = {d: {} for d in dims}
    for row in ctx.ratings():
        for dim in dims:
            value = (row.get("tags") or {}).get(dim)
            if value is None:
                continue
            cell = table[dim].setdefault(str(value), {"alpha": 1.0, "beta": 1.0, "n": 0})
            cell["n"] += 1
            if row["stars"] >= 4:
                cell["alpha"] += 1
            elif row["stars"] <= 2:
                cell["beta"] += 1
            else:
                cell["alpha"] += 0.5
                cell["beta"] += 0.5
    for dim, values in (engine_state(ctx).get("tag_clicks") or {}).items():
        for value, count in values.items():
            if dim in table:
                table[dim].setdefault(value, {"alpha": 1.0, "beta": 1.0, "n": 0})["alpha"] += 0.5 * count
    for values in table.values():
        for cell in values.values():
            cell["mean"] = round(cell["alpha"] / (cell["alpha"] + cell["beta"]), 3)
    return table


def rank_studio(ctx, items, n):
    table = tag_posteriors(ctx)
    explore = rank_settings(ctx)["explore"]

    def draw(cell):
        mean = cell["alpha"] / (cell["alpha"] + cell["beta"])
        return mean + explore * (ctx.rng.betavariate(cell["alpha"], cell["beta"]) - mean)
    if items is None:
        best = {}
        for dim, values in table.items():
            draws = {v: draw(c) for v, c in sorted(values.items())}
            best[dim] = max(draws, key=draws.get) if draws else None
        return {"recommend": best, "posteriors": table, "settings": {"explore": explore},
                "hint": ctx.say("Log units with --tag DIMENSION=VALUE and rate them; the best values rise.",
                                "记录成品时加 --tag 维度=取值，再打分；好的取值会排到前面。")}
    scored = []
    for item in items:
        tags = item.get("tags") or {}
        parts = {}
        for dim in table:
            if dim in tags:
                cell = table[dim].get(str(tags[dim])) or {"alpha": 1.0, "beta": 1.0}
                parts[dim] = round(draw(cell), 3)
        score = sum(parts.values()) / len(parts) if parts else ctx.rng.betavariate(1, 1)
        scored.append(dict(item, score=round(score, 4), parts=parts))
    scored.sort(key=lambda s: -s["score"])
    return {"ranked": scored[:n] if n else scored, "posteriors": table, "settings": {"explore": explore}}


def robust_z(value, others):
    """Distance from the median in robust standard deviations. None when the history is one repeated value."""
    med = statistics.median(others)
    deviations = [abs(o - med) for o in others]
    mad = statistics.median(deviations)
    if mad == 0:
        if not any(deviations):
            return med, None if value == med else float("inf")
        # mostly identical, a few different: fall back to the mean absolute deviation (scaled to match a normal)
        return med, (value - med) / (1.2533 * sum(deviations) / len(deviations))
    return med, 0.6745 * (value - med) / mad


def rank_ledger(ctx, args):
    params = rank_settings(ctx)
    limit = params["z"]
    entries = ctx.entries()
    since = parse_date(args.since) if getattr(args, "since", None) else ctx.today - timedelta(days=30)
    groups = {}
    for e in entries:
        unit = e.get("unit") or ""
        groups.setdefault(("kind", e["kind"], unit), []).append(e)
        merchant = merchant_key(e.get("note"))
        if merchant:
            groups.setdefault(("merchant", e["kind"], unit, merchant), []).append(e)
    alerts = []
    for key, rows in groups.items():
        dated = sorted(((parse_date(str(o["at"])[:10]), o) for o in rows), key=lambda p: (p[0] or date.min, p[1]["id"]))
        for i, (day, e) in enumerate(dated):
            if day is None or day < since or day > ctx.today:
                continue
            earlier = [(d, o) for d, o in dated[:i] if d is not None and d <= day]   # baseline: before this entry only
            if len(earlier) < (5 if key[0] == "kind" else 3):
                continue
            others = [o["value"] for _, o in earlier]
            med, z = robust_z(e["value"], others)
            if z is None:
                continue
            constant = len(set(others)) == 1
            steady = False
            if constant and key[0] == "merchant":
                days = [d for d, _ in earlier] + [day]
                gaps = [(b - a).days for a, b in zip(days, days[1:])]
                steady = bool(gaps) and cadence_for(gaps)[0] is not None
            if steady:
                reason = ctx.say("price change: the amount was always {:g}".format(med),
                                 "价格变动：以前一直是 {:g}".format(med))
            elif abs(z) >= limit:
                reason = ctx.say("far from the usual amount", "和平时的金额差得很远")
            else:
                continue
            alerts.append({"entry": e["id"], "at": e["at"], "kind": e["kind"], "unit": e.get("unit"),
                           "note": e.get("note"), "value": e["value"], "usual": med,
                           "z": None if z == float("inf") else round(z, 2),
                           "scope": key[0], "reason": reason})
    seen, unique = set(), []
    for alert in sorted(alerts, key=lambda a: (a["scope"] != "merchant", -(abs(a["z"]) if a["z"] is not None else 99))):
        if alert["entry"] not in seen:
            seen.add(alert["entry"])
            unique.append(alert)
    trends = []
    week_end = ctx.today
    for kind, unit in sorted({(e["kind"], e.get("unit") or "") for e in entries}):
        weeks = []
        for k in range(9):
            end = week_end - timedelta(days=7 * k)
            start = end - timedelta(days=6)
            total = 0.0
            for e in entries:
                day = parse_date(str(e["at"])[:10])
                if e["kind"] == kind and (e.get("unit") or "") == unit and day is not None and start <= day <= end:
                    total += e["value"]
            weeks.append(total)
        this, before = weeks[0], list(reversed(weeks[1:]))
        if sum(1 for w in before if w) < 4:
            continue                    # not a weekly habit: a monthly bill would swing from 0 to all
        typical = before[0]
        for value in before[1:]:
            typical = 0.5 * value + 0.5 * typical
        change = (this - typical) / abs(typical) if typical else None
        trends.append({"kind": kind, "unit": unit or None, "this_week": round(this, 2), "typical_week": round(typical, 2),
                       "change": None if change is None else round(change, 3)})
    trends.sort(key=lambda t: -abs(t["change"] or 0))
    return {"alerts": unique, "trends": trends, "since": since.isoformat(), "settings": {"z": limit}}


def guide_criteria(ctx, extra):
    criteria = {}
    for source in (ctx.profile().get("criteria"), extra.get("criteria")):
        if isinstance(source, dict):
            for name, spec in source.items():
                spec = spec if isinstance(spec, dict) else {"weight": spec}
                criteria.setdefault(name, {}).update(spec)
    for name, spec in criteria.items():
        spec["better"] = "lower" if str(spec.get("better", "higher")).lower() in ("lower", "less", "低", "越低越好") else "higher"
        # a saved ranking carries the weight it used and the weight the person stated: start from the stated one
        weight = spec.pop("stated_weight", spec.get("weight", 1.0))
        spec["weight"] = max(0.0, float(weight)) if isinstance(weight, (int, float)) and not isinstance(weight, bool) else 1.0
    total = sum(s["weight"] for s in criteria.values()) or 1.0
    stated = {name: round(spec["weight"] / total, 4) for name, spec in criteria.items()}
    state = engine_state(ctx)
    learned, base = state.get("weights") or {}, state.get("weights_base") or {}
    # learned weights hold only while the stated weights they were learned from are unchanged
    use = learned if learned and base == stated and set(learned) == set(stated) else stated
    for name, spec in criteria.items():
        spec["weight"] = use[name]
        spec["stated_weight"] = stated[name]
    return criteria


def stated_weights(criteria):
    return {name: spec.get("stated_weight", spec["weight"]) for name, spec in criteria.items()}


def feature(item, name):
    value = (item.get("features") or {}).get(name, item.get(name))
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def rank_guide(ctx, items, extra, n):
    if items is None:
        raise Fail(ctx.say("guide: pass the options, e.g. `rank OPTIONS.json`", "guide：要传入选项，比如 `rank OPTIONS.json`"))
    criteria = guide_criteria(ctx, extra)
    if not criteria:
        raise Fail(ctx.say(
            "no criteria: set them with `profile --set criteria.price='{\"weight\": 0.5, \"better\": \"lower\"}'` "
            "or put \"criteria\" in the file",
            "没有标准：用 `profile --set criteria.price='{\"weight\": 0.5, \"better\": \"lower\"}'` 设置，或在文件里写 \"criteria\""))
    kept, left_out = [], []
    for item in items:
        broken = []
        for name, spec in criteria.items():
            value = feature(item, name)
            limited = isinstance(spec.get("max"), (int, float)) or isinstance(spec.get("min"), (int, float))
            if value is None:
                if limited:
                    broken.append(ctx.say(f"{name} unknown", f"{name} 未知"))
                continue
            if isinstance(spec.get("max"), (int, float)) and value > spec["max"]:
                broken.append(f"{name} {value:g} > {spec['max']:g}")
            if isinstance(spec.get("min"), (int, float)) and value < spec["min"]:
                broken.append(f"{name} {value:g} < {spec['min']:g}")
        if broken:
            left_out.append({"id": item["id"], "title": item.get("title"), "reason": "; ".join(broken)})
        else:
            kept.append(item)
    bounds = {}
    for name in criteria:
        values = [v for v in (feature(i, name) for i in kept) if v is not None]
        bounds[name] = (min(values), max(values)) if values else (0.0, 0.0)
    scored = []
    for item in kept:
        x, parts, missing = {}, {}, []
        for name, spec in criteria.items():
            value, (lo, hi) = feature(item, name), bounds[name]
            if value is None:
                missing.append(name)
                x[name] = 0.0
            else:
                x[name] = 1.0 if hi == lo else ((value - lo) if spec["better"] == "higher" else (hi - value)) / (hi - lo)
            parts[name] = round(spec["weight"] * x[name], 4)
        scored.append(dict(item, score=round(sum(parts.values()), 4), parts=parts, missing=missing,
                           x={k: round(v, 4) for k, v in x.items()}))
    scored.sort(key=lambda s: (-s["score"], s["id"]))
    return {"ranked": scored[:n] if n else scored, "left_out": left_out,
            "criteria": criteria, "settings": {"learn_rate": rank_settings(ctx)["learn_rate"]}}


def cmd_rank(ctx, args):
    key = "options" if ctx.loop == "guide" else "candidates"
    items, extra = read_items(ctx, getattr(args, "file", None), key)
    n = args.n
    if ctx.loop == "feed":
        out = rank_feed(ctx, items, n)
    elif ctx.loop == "coach":
        out = rank_coach(ctx, n)
    elif ctx.loop == "studio":
        out = rank_studio(ctx, items, n)
    elif ctx.loop == "ledger":
        out = rank_ledger(ctx, args)
    else:
        out = rank_guide(ctx, items, extra, n)
    out = dict({"id": ctx.bp["id"], "loop": ctx.loop, "date": ctx.today.isoformat(),
                "engine": describe_engine(ctx.loop, ctx.lang)["name"]}, **out)
    if native_name(ctx):
        out["tuned_after"] = native_name(ctx)
    if ctx.loop in ("feed", "studio", "guide") and not getattr(args, "dry_run", False):
        keep = [{k: r.get(k) for k in ("id", "title", "topic", "tags", "x")} for r in out.get("ranked") or []]
        last = {"date": ctx.today.isoformat(), "loop": ctx.loop, "ranked": keep}
        if out.get("criteria"):
            last["criteria"] = out["criteria"]
        write_json(ctx.path("rank_last.json"), last)
    return out


def cmd_pick(ctx, args):
    if ctx.loop not in ("feed", "studio", "guide"):
        raise Fail(ctx.say("pick is for feed, studio and guide skills", "pick 只用于 feed、studio 和 guide 类的技能"))
    last = read_json(ctx.path("rank_last.json"))
    if not last:
        raise Fail(ctx.say("nothing ranked yet: run `rank` first", "还没有排序结果：先运行 `rank`"))
    if not last.get("ranked"):
        raise Fail(ctx.say("the last ranking kept nothing; rank new options first",
                           "上一次排序一个都没留下；先给新的选项排序"))
    ranked = last["ranked"]
    index = next((i for i, r in enumerate(ranked) if r["id"] == args.option_id), None)
    if index is None:
        raise Fail(ctx.say(f"{args.option_id} is not in the last ranking", f"上一次排序里没有 {args.option_id}"))
    chosen = ranked[index]
    state = engine_state(ctx)
    out = {"ok": True, "picked": chosen["id"], "was_rank": index + 1}
    if ctx.loop == "feed" and chosen.get("topic"):
        clicks = state.setdefault("clicks", {})
        clicks[chosen["topic"]] = clicks.get(chosen["topic"], 0) + 1
        out["topic"] = chosen["topic"]
    elif ctx.loop == "studio":
        bucket = state.setdefault("tag_clicks", {})
        for dim, value in (chosen.get("tags") or {}).items():
            cell = bucket.setdefault(dim, {})
            cell[str(value)] = cell.get(str(value), 0) + 1
    elif ctx.loop == "guide":
        criteria = guide_criteria(ctx, {"criteria": last.get("criteria") or {}})
        weights = {k: v["weight"] for k, v in criteria.items()}
        before = dict(weights)
        for other in ranked[:index]:
            for name in weights:
                diff = (chosen.get("x") or {}).get(name, 0.0) - (other.get("x") or {}).get(name, 0.0)
                weights[name] = max(0.01, weights[name] + rank_settings(ctx)["learn_rate"] * diff)
        total = sum(weights.values()) or 1.0
        weights = {k: round(v / total, 4) for k, v in weights.items()}
        state["weights"] = weights
        state["weights_base"] = stated_weights(criteria)
        out["weights"] = {"before": before, "after": weights}
    state.setdefault("picks", 0)
    state["picks"] += 1
    save_engine(ctx, state)
    append_jsonl(ctx.path("picks.jsonl"), {"id": chosen["id"], "rank": index + 1, "date": ctx.today.isoformat()})
    return out


def cmd_engine(ctx, args):
    out = describe_engine(ctx.loop, ctx.lang)
    native = ctx.bp.get("native") or {}
    if native:
        out["native"] = {"name": ctx.t(native.get("name")), "does": ctx.t(native.get("does")),
                         "here": ctx.t(native.get("here")), "settings": native.get("settings") or {}}
    state = engine_state(ctx)
    if ctx.loop == "feed":
        out["learned"] = {"arms": {k: v["mean"] for k, v in sorted(arms(ctx).items())},
                          "clicks": state.get("clicks") or {}, "settings": rank_settings(ctx)}
    elif ctx.loop == "coach":
        out["learned"] = {"theta": hlr_theta(ctx), "updates": (state.get("hlr") or {}).get("updates", 0),
                          "target_recall": rank_settings(ctx)["target_recall"],
                          "half_life_new_card_days": round(hlr_half_life(hlr_theta(ctx), [1.0, 1.0, 1.0]), 2)}
    elif ctx.loop == "studio":
        out["learned"] = {"posteriors": tag_posteriors(ctx), "settings": {"explore": rank_settings(ctx)["explore"]}}
    elif ctx.loop == "ledger":
        out["learned"] = {"entries": len(ctx.entries()), "settings": {"z": rank_settings(ctx)["z"]}}
    else:
        out["learned"] = {"criteria": guide_criteria(ctx, {}), "picks": state.get("picks", 0),
                          "settings": {"learn_rate": rank_settings(ctx)["learn_rate"]}}
    return out


def cmd_graph(ctx, args):
    graph = loop_graph(ctx.bp, ctx.lang)
    if args.format == "mermaid":
        return graph_mermaid(graph)
    if args.format == "dot":
        return graph_dot(graph)
    return graph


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
    add(sub, "keys", cmd_keys, "every profile key this skill reads, what it means, and an example")
    sp = add(sub, "profile", cmd_profile, "show or change the profile; store a capability probe")
    sp.add_argument("--set", action="append", metavar="KEY=VALUE")
    sp.add_argument("--caps", metavar="FILE", help="capability JSON from `kit.py caps`")
    sp = add(sub, "interest", cmd_interest,
             "set how much the person wants a topic: -1 never appears, 0 to 1 is its share of units "
             "(0.5 and up is a main topic and gets a first turn before side topics)")
    sp.add_argument("name")
    sp.add_argument("weight")

    queue = group("queue", "explicit requests, served before anything else")
    sp = add(queue, "add", cmd_queue_add, "queue one request")
    sp.add_argument("text")
    sp.add_argument("--tag", help="topic this request counts toward")
    add(queue, "list", cmd_queue_list, "show the queue")
    add(queue, "drop", cmd_queue_drop, "remove a request").add_argument("id")
    series = group("series", "an outline per topic, so each unit knows its place")
    sp = add(series, "set", cmd_series_set, "store (or replace) the outline for a topic")
    sp.add_argument("topic")
    sp.add_argument("--title", help="the name of the series (default: the topic)")
    sp.add_argument("--episode", action="append", metavar="TITLE", help="one per episode, in order")
    sp.add_argument("--from", dest="start", type=int, metavar="N", help="start at episode N (default 1)")
    add(series, "list", cmd_series_list, "every outline and how far it has come")
    add(series, "drop", cmd_series_drop, "forget the outline for a topic").add_argument("topic")

    sp = add(sub, "plan", cmd_plan, "briefs for the next unit(s) with stages and checks")
    sp.add_argument("--n", type=int, help="how many units the day should have (coach: card limit). "
                    "Units already planned and not logged count toward it and come back unchanged")
    sp.add_argument("--more", type=int, metavar="N", help="add N units on top of what is already planned")
    sp.add_argument("--size", type=float, help="override the unit size for this plan")
    sp.add_argument("--ask", metavar="TEXT", help="feed, guide: the question or request made just now; it gets "
                    "its own brief in this call (`asked` names it), ahead of anything waiting")
    sp.add_argument("--topic", metavar="NAME", help="with --ask: the interest this question belongs to, if any")
    sp.add_argument("--show", action="store_true", help="print the saved plan for the date; change nothing")
    sp.add_argument("--dry-run", "--peek", dest="dry_run", action="store_true",
                    help="work out the plan without saving it (use with --date to look ahead)")
    add(sub, "drop", cmd_drop, "remove a planned unit that will not be made").add_argument("unit_id")
    sp = add(sub, "log", cmd_log, "record a delivered unit")
    sp.add_argument("unit_id")
    sp.add_argument("--title", required=True)
    sp.add_argument("--file", action="append", metavar="PATH",
                    help="a file that was delivered; repeat for each file (audio, page, deck ...)")
    sp.add_argument("--summary")
    sp.add_argument("--topic")
    sp.add_argument("--tag", action="append", metavar="KEY=VALUE", help="extra dimension, e.g. length=long")
    sp = add(sub, "rate", cmd_rate,
             "rate a unit 1-5. Notes with \"too long\", \"too short\", \"too hard\", \"too easy\" "
             "(or 太长 太短 太难 太浅) tune size and depth; every note is shown in the next briefs")
    sp.add_argument("unit_id", help="a unit id, or `last`")
    sp.add_argument("stars", type=int)
    sp.add_argument("--note")
    sp = add(sub, "rank", cmd_rank,
             "the loop's engine: feed recommends (recall, score, explore, re-rank), coach ranks cards by recall "
             "(half-life regression), studio picks styles (bandit), ledger flags anomalies and trends, guide ranks "
             "options on weighted criteria. Every item comes with the parts of its score")
    sp.add_argument("file", nargs="?", metavar="FILE.json",
                    help="feed/studio: candidates [{id, title, topic, published, size, tags}]; "
                    "guide: options [{id, title, features}] or {\"criteria\": ..., \"options\": [...]}")
    sp.add_argument("--n", type=int, help="keep the top N")
    sp.add_argument("--since", metavar="YYYY-MM-DD", help="ledger: look for anomalies from this day (default 30 days back)")
    sp.add_argument("--dry-run", action="store_true", help="do not remember this ranking for `pick`")
    add(sub, "pick", cmd_pick, "feed, studio, guide: the person chose this item from the last `rank`; "
        "the engine learns from it").add_argument("option_id")
    add(sub, "engine", cmd_engine, "which algorithm this loop runs, where it comes from, and what it has learned")
    sp = add(sub, "gate", cmd_gate, "record the person's answer at a confirmation point: ok, edit or no. "
             "A taste gate stops asking after three ok in a row; a consent gate always asks")
    sp.add_argument("stage")
    sp.add_argument("answer", choices=ANSWERS,
                    help="missed: a gate that was not asked, and the person corrected the assumption afterwards")
    sp.add_argument("--note", help="what they changed or said")
    sp.add_argument("--unit", metavar="UNIT_ID")
    sp = add(sub, "back", cmd_back, "record that a stage sent work back to an earlier one. Repeated backtracks "
             "become `lessons` in the next briefs")
    sp.add_argument("from_stage", metavar="FROM")
    sp.add_argument("to_stage", metavar="TO")
    sp.add_argument("--reason", required=True)
    sp.add_argument("--unit", metavar="UNIT_ID")
    sp.add_argument("--topic")
    add(sub, "graph", cmd_graph, "this loop as a graph: inputs, engine, stages, unit, you, signal, memory"
        ).add_argument("--format", choices=("json", "mermaid", "dot"), default="json")
    add(sub, "stats", cmd_stats, "what has been learned so far")
    add(sub, "today", cmd_today, "what is due now, for a scheduler")
    add(sub, "streak", cmd_streak, "days in a row with activity")
    add(sub, "export", cmd_export, "all state as one JSON object")
    add(sub, "reset", cmd_reset, "delete all state for this app").add_argument("--yes", action="store_true")

    card = group("card", "coach: add material to practise")
    sp = add(card, "add", cmd_card_add, "add one card")
    sp.add_argument("--front", required=True)
    sp.add_argument("--back", required=True)
    sp.add_argument("--example", help="one sentence that uses it, shown with the answer")
    sp.add_argument("--tag")
    sp.add_argument("--source")
    sp.add_argument("--unverified", action="store_true",
                    help="mark the card as not checked against a dictionary or reference")
    sp = add(card, "import", cmd_card_import,
             "import cards from TSV (front, back, tag, example) or JSON; repeats and rows missing a side are listed")
    sp.add_argument("file")
    sp.add_argument("--max-words", type=int, metavar="N",
                    help="list cards whose back is longer than N words (a Chinese character counts as 0.6 of a word)")
    add(sub, "due", cmd_due, "coach: cards to review now").add_argument("--n", type=int)
    sp = add(sub, "grade", cmd_grade,
             "coach: record how a card went. again = tomorrow, hard = same interval, "
             "good = next interval (a new card: 2 days), easy = skip one interval (a new card: 4 days)")
    sp.add_argument("card_id")
    sp.add_argument("grade", choices=("again", "hard", "good", "easy"))

    sp = add(sub, "add", cmd_add, "ledger: record one entry")
    sp.add_argument("--kind", required=True)
    sp.add_argument("--value", required=True, type=float)
    sp.add_argument("--unit")
    sp.add_argument("--also", action="append", metavar="UNIT=VALUE",
                    help="a second measure of the same entry, e.g. --value 42 --unit min --also km=7.5")
    sp.add_argument("--value2", type=float, help="same as --also, with --unit2")
    sp.add_argument("--unit2")
    sp.add_argument("--at", metavar="ISO", help="date or date-time (default now)")
    sp.add_argument("--note")
    sp = add(sub, "import", cmd_import, "ledger: every row of a CSV export at once, with sums that balance")
    sp.add_argument("file", metavar="FILE.csv")
    sp.add_argument("--at-column", metavar="NAME")
    sp.add_argument("--value-column", metavar="NAME")
    sp.add_argument("--value", type=float, help="the same value for every row, e.g. 1 for one book")
    sp.add_argument("--kind-column", metavar="NAME")
    sp.add_argument("--kind", help="the same kind for every row")
    sp.add_argument("--note-column", metavar="NAME")
    sp.add_argument("--unit")
    sp.add_argument("--also-column", action="append", metavar="UNIT=NAME",
                    help="a second measure from another column, e.g. pages=\"Number of Pages\"")
    sp.add_argument("--where", action="append", metavar="NAME=TEXT", help="keep only rows whose column equals TEXT")
    sp.add_argument("--skip", action="append", metavar="REGEX",
                    help="leave out rows whose note matches, e.g. transfers between own accounts; they are listed")
    sp.add_argument("--negate", action="store_true", help="flip the sign, when spending is written as negative")
    sp.add_argument("--date-order", choices=("mdy", "dmy"), help="for dates such as 03/04/2026")
    sp.add_argument("--dry-run", action="store_true", help="show what would be added and add nothing")
    sp = add(sub, "review", cmd_review, "ledger: totals for a period against the one before and goals")
    sp.add_argument("--period", choices=PERIODS,
                    help="week: the 7 days ending on the rhythm's day; month: calendar month to date "
                    "(the whole previous month in its first 7 days); year: calendar year to date")
    sp.add_argument("--end", metavar="YYYY-MM-DD", help="last day of the window")
    sp.add_argument("--no-mark", action="store_true", help="peek without recording the review")
    sp = add(sub, "recurring", cmd_recurring,
             "ledger: charges from one merchant at a steady interval, with next date and cost per year")
    sp.add_argument("--kind", action="append", help="look only at these kinds")
    sp.add_argument("--since", metavar="YYYY-MM-DD", help="ignore entries before this day")
    sp.add_argument("--min", type=int, default=3, help="fewest charges that count as recurring (default 3)")
    sp.add_argument("--tolerance", type=float, default=0.15,
                    help="how far an amount may stray from the usual one, as a share (default 0.15)")
    sp.add_argument("--out", metavar="FILE.csv", help="also write the table as CSV")
    sp = add(sub, "progress", cmd_progress,
             "ledger: check next week's sessions against the week before (at most 10 percent more minutes)")
    sp.add_argument("file", metavar="NEXT.json",
                    help="the sessions, as for kit.py ics: a list, or {\"events\": [...]}, each with start and minutes or end")
    sp.add_argument("--kind", action="append", help="count only these kinds from the ledger (default every kind with minutes)")
    sp.add_argument("--effort-kind", default="effort", help="the kind that holds how hard it felt, 1-10")
    sp.add_argument("--cap", type=float, default=10.0, help="most percent more minutes than last week")
    sp.add_argument("--hard", type=float, default=8.0, help="mean effort above this means no rise")
    sp.add_argument("--end", metavar="YYYY-MM-DD", help="last day of the week before (default: the day before the plan)")
    sp.add_argument("--last", type=float, metavar="MIN", help="last week's minutes, when they are not in the ledger")
    sp.add_argument("--effort", type=float, help="last week's mean effort, when it is not in the ledger")
    sp.add_argument("--missed", type=int, help="sessions missed last week, when the ledger cannot tell")
    sp.add_argument("--dry-run", action="store_true", help="check without keeping the plan for next week's missed check")

    job = group("job", "studio: one piece of work on the person's files")
    sp = add(job, "new", cmd_job_new, "open a job and fingerprint its inputs")
    sp.add_argument("--input", nargs="+", required=True, metavar="PATH")
    sp.add_argument("--preset")
    sp = add(job, "done", cmd_job_done, "close a job and check originals are intact")
    sp.add_argument("job_id")
    sp.add_argument("--output", nargs="+", required=True, metavar="PATH")
    sp.add_argument("--index", metavar="FILE.csv",
                    help="also check that every input appears once in this index and no new name repeats")
    sp.add_argument("--column", metavar="NAME", help="the index column that holds the original file name")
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
    if isinstance(result, str):
        sys.stdout.write(result)
        return 0
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
