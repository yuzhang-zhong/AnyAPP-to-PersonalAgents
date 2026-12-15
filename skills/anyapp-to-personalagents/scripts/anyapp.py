#!/usr/bin/env python3
"""AnyApp: turn an app into a skill a personal agent can run for one person.

Standard library only, Python 3.9+. Every command prints JSON unless it says
otherwise. Nothing here goes online or drives an app.

  list [--loop L] [--region R] [--lang en|zh]     the catalog, one line per app
  find TEXT                                       is this app in the catalog?
  show ID|FILE [--lang en|zh] [--json]            one blueprint, readable
  fit --value V [--connector yes|no|unknown]      the fit gate for an app that is not listed
  new ID --name NAME --loop L [--out FILE]        a blueprint skeleton to fill in
  validate [ID|FILE ...]                          schema check (default: whole catalog)
  check ID|FILE [--have web,schedule,...]         which stages degrade on this machine
  scaffold ID|FILE --out DIR [--lang en|zh] [--name SKILL]   write a standalone skill
  build                                           regenerate catalog/_index.json and the catalog pages
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
CATALOG = SKILL / "catalog"
RUNTIME = HERE / "runtime"
LOOPS = ("feed", "coach", "studio", "ledger", "guide")
VERDICTS = ("rebuild", "companion")
CAPS = ("write", "files", "web", "browser", "tts", "ffmpeg", "image", "vision", "ocr", "schedule", "message")
FORMATS = ("audio", "video", "page", "cards", "deck", "text", "file", "image", "calendar", "table")
TRIGGERS = ("schedule", "on-demand", "event")
REGIONS = ("CN", "US", "GLOBAL")
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")

LOOP_INFO = {
    "feed": {
        "en": "Feed: a fresh unit arrives on a rhythm, picked for one person and tuned by their ratings.",
        "zh": "信息流：按节奏送来新的一份，为一个人挑选，并随评分调整。",
    },
    "coach": {
        "en": "Coach: practice in small sessions, with spaced review of what was missed.",
        "zh": "教练：小步练习，错过的内容按间隔重复复习。",
    },
    "studio": {
        "en": "Studio: raw material in, one finished artefact out, with a record of every job.",
        "zh": "工作室：原材料进来，一件成品出去，每一单都有记录。",
    },
    "ledger": {
        "en": "Ledger: the person records entries; the agent returns a review each period.",
        "zh": "账本：人来记录，智能体每期给出回顾。",
    },
    "guide": {
        "en": "Guide: one question or decision in, one researched and structured answer out.",
        "zh": "向导：一个问题或决定进来，一份查证过、有结构的答案出去。",
    },
}

# value the person gets from the app -> (verdict, loop, reason)
FIT = {
    "content": ("rebuild", "feed", "The value is content to read, watch or hear; an agent can research and make it for one person."),
    "practice": ("rebuild", "coach", "The value is practice and review; an agent can write the exercises and keep the schedule."),
    "decision": ("rebuild", "guide", "The value is an answer to a question; an agent can research it and lay it out."),
    "own-files": ("companion", "studio", "The value is work done on the person's own files; the agent does the work next to the app."),
    "own-records": ("companion", "ledger", "The value is sense made of the person's own records; the agent reviews an export."),
    "people": ("network-bound", None, "The value is other people being there (chat, a social graph, a marketplace of sellers). An agent cannot rebuild that."),
    "inventory": ("network-bound", None, "The value is live inventory held by the service (rides, rooms, stock, deliveries). An agent cannot rebuild that."),
    "payments": ("network-bound", None, "The value is moving money through the service's own rails. An agent must not rebuild that."),
    "device": ("network-bound", None, "The value is hardware or sensors only the app can reach."),
}


class Fail(Exception):
    pass


# ---------------------------------------------------------------- helpers

def is_text(value):
    if isinstance(value, str):
        return bool(value.strip())
    return (isinstance(value, dict) and set(value) >= {"en", "zh"}
            and all(isinstance(v, str) and v.strip() for v in value.values()))


def t(value, lang):
    if isinstance(value, dict) and ("en" in value or "zh" in value):
        return value.get(lang) or value.get("en") or next(iter(value.values()))
    if isinstance(value, list):
        return [t(v, lang) for v in value]
    return value


def read(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise Fail(f"not found: {path}")
    except json.JSONDecodeError as exc:
        raise Fail(f"{path} is not valid JSON: {exc}")


def catalog_files():
    return sorted(p for p in CATALOG.glob("*.json") if not p.name.startswith("_"))


def load(ref):
    """A blueprint by catalog id or by file path."""
    path = Path(ref)
    if path.suffix == ".json" and path.exists():
        return read(path), path
    path = CATALOG / f"{ref}.json"
    if path.exists():
        return read(path), path
    raise Fail(f"no blueprint called {ref!r}; try `anyapp.py find {ref}` or pass a .json file")


def emit(data):
    print(json.dumps(data, ensure_ascii=False, indent=2))


def norm(text):
    return re.sub(r"[\s\-_.·]+", "", str(text).lower())


def within(short, long):
    """True when `short` is a meaningful part of `long`: 4+ Latin letters, or 2+ CJK characters."""
    if not short or short not in long:
        return False
    return len(short) >= (2 if re.search(r"[^\x00-\x7f]", short) else 4)


# ---------------------------------------------------------------- validate

def validate(bp):
    """Return a list of problems; an empty list means the blueprint is sound."""
    errs = []

    def need(cond, message):
        if not cond:
            errs.append(message)

    def text(path, value):
        need(is_text(value), f"{path}: needs text (a string, or both en and zh)")

    if not isinstance(bp, dict):
        return ["blueprint must be a JSON object"]
    for key in ("app", "unit", "caps", "state", "rhythm", "feedback", "example"):
        if key in bp and not isinstance(bp[key], dict):
            errs.append(f"{key}: must be an object")
            bp = {**bp, key: {}}
    need(bp.get("schema") == 2, "schema: must be 2")
    need(isinstance(bp.get("id"), str) and SLUG.match(bp.get("id", "")), "id: lowercase words joined by hyphens")
    app = bp.get("app") or {}
    need(isinstance(app.get("name"), str) and app.get("name"), "app.name: required")
    need(app.get("region") in REGIONS, f"app.region: one of {', '.join(REGIONS)}")
    need(isinstance(app.get("category"), str) and app.get("category"), "app.category: required")
    text("app.usage", app.get("usage"))
    need(isinstance(app.get("usage_source"), str) and app.get("usage_source"), "app.usage_source: a URL or 'not disclosed'")
    text("app.connector", app.get("connector"))
    need(re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(app.get("checked", ""))), "app.checked: YYYY-MM-DD")
    need(bp.get("verdict") in VERDICTS, f"verdict: one of {', '.join(VERDICTS)}")
    need(bp.get("loop") in LOOPS, f"loop: one of {', '.join(LOOPS)}")
    for key in ("job", "behavior", "stays_in_app"):
        text(key, bp.get(key))
    unit = bp.get("unit") or {}
    text("unit.name", unit.get("name"))
    need(unit.get("format") in FORMATS, f"unit.format: one of {', '.join(FORMATS)}")
    size = unit.get("size") or {}
    nums = [size.get(k) for k in ("min", "default", "max")]
    need(all(isinstance(n, (int, float)) for n in nums) and nums == sorted(nums),
         "unit.size: numbers with min <= default <= max")
    need(isinstance(size.get("unit"), str) and size.get("unit"), "unit.size.unit: e.g. minutes, cards, items")
    asks = bp.get("ask_once")
    need(isinstance(asks, list) and 2 <= len(asks) <= 5, "ask_once: 2 to 5 questions")
    for i, item in enumerate(asks if isinstance(asks, list) else []):
        text(f"ask_once[{i}]", item)
    sources = bp.get("sources")
    need(isinstance(sources, list) and sources, "sources: at least one")
    for i, item in enumerate(sources if isinstance(sources, list) else []):
        text(f"sources[{i}]", item)
    caps = bp.get("caps") or {}
    required, preferred = caps.get("required") or [], caps.get("preferred") or []
    for name in list(required) + list(preferred):
        need(name in CAPS, f"caps: unknown capability {name!r}")
    need("write" in required, "caps.required: must include write")
    need(not set(required) & set(preferred), "caps: a capability is either required or preferred, not both")
    stages = bp.get("stages")
    need(isinstance(stages, list) and 3 <= len(stages) <= 8, "stages: 3 to 8")
    seen = set()
    for i, stage in enumerate(stages if isinstance(stages, list) else []):
        where = f"stages[{i}]"
        if not isinstance(stage, dict):
            errs.append(f"{where}: must be an object")
            continue
        sid = stage.get("id")
        need(isinstance(sid, str) and SLUG.match(sid or "") and sid not in seen, f"{where}.id: unique slug")
        seen.add(sid)
        text(f"{where}.do", stage.get("do"))
        fallback = stage.get("fallback") or {}
        if not isinstance(fallback, dict):
            errs.append(f"{where}.fallback: must map a capability to text")
            fallback = {}
        if not isinstance(stage.get("needs") or [], list):
            errs.append(f"{where}.needs: must be a list")
            continue
        for name in stage.get("needs") or []:
            need(name in CAPS, f"{where}.needs: unknown capability {name!r}")
            need(name in required or name in preferred, f"{where}.needs: {name} is missing from caps")
            if name in preferred:
                need(name in fallback, f"{where}: {name} is optional, so it needs a fallback")
        for name, value in fallback.items():
            need(name in (stage.get("needs") or []), f"{where}.fallback: {name} is not in needs")
            text(f"{where}.fallback.{name}", value)
    state = bp.get("state") or {}
    need(isinstance(state.get("profile", {}), dict), "state.profile: an object of defaults")
    for arm in state.get("arms") or []:
        need(isinstance(arm, str) and SLUG.match(arm), f"state.arms: {arm!r} is not a slug")
    rhythm = bp.get("rhythm") or {}
    need(rhythm.get("trigger") in TRIGGERS, f"rhythm.trigger: one of {', '.join(TRIGGERS)}")
    if rhythm.get("trigger") == "schedule":
        text("rhythm.default", rhythm.get("default"))
    feedback = bp.get("feedback") or {}
    text("feedback.signal", feedback.get("signal"))
    tunes = feedback.get("tunes")
    need(isinstance(tunes, list) and tunes, "feedback.tunes: what the signal changes")
    for i, item in enumerate(tunes if isinstance(tunes, list) else []):
        text(f"feedback.tunes[{i}]", item)
    checks = bp.get("checks")
    need(isinstance(checks, list) and 2 <= len(checks) <= 6, "checks: 2 to 6")
    for i, item in enumerate(checks if isinstance(checks, list) else []):
        text(f"checks[{i}]", item)
    example = bp.get("example") or {}
    text("example.ask", example.get("ask"))
    text("example.result", example.get("result"))
    if re.search(r'"TODO[":]', json.dumps(bp, ensure_ascii=False)):
        errs.append("a TODO is still in the blueprint")
    return errs


def cmd_validate(args):
    targets = args.refs or [str(p) for p in catalog_files()]
    if not targets:
        raise Fail("the catalog is empty")
    report, ids = {}, {}
    for ref in targets:
        bp, path = load(ref)
        errs = validate(bp)
        if not args.refs and path.stem != bp.get("id"):
            errs.append(f"file name {path.name} does not match id {bp.get('id')!r}")
        if bp.get("id") in ids:
            errs.append(f"id also used by {ids[bp.get('id')]}")
        ids[bp.get("id")] = path.name
        if errs:
            report[str(path.name)] = errs
    emit({"ok": not report, "checked": len(targets), "problems": report})
    return 0 if not report else 1


# ---------------------------------------------------------------- read the catalog

def row(bp, lang):
    app = bp["app"]
    return {"id": bp["id"], "app": app["name"], "local": app.get("name_local"), "region": app["region"],
            "loop": bp["loop"], "verdict": bp["verdict"], "behavior": t(bp["behavior"], lang)}


def cmd_list(args):
    rows = []
    for path in catalog_files():
        bp = read(path)
        if args.loop and bp.get("loop") != args.loop:
            continue
        if args.region and (bp.get("app") or {}).get("region") != args.region:
            continue
        rows.append(row(bp, args.lang))
    emit({"count": len(rows), "apps": rows})


def cmd_find(args):
    query = norm(args.text)
    hits = []
    for path in catalog_files():
        bp = read(path)
        app = bp.get("app") or {}
        names = [bp.get("id"), app.get("name"), app.get("name_local")] + list(app.get("aliases") or [])
        keys = [norm(n) for n in names if n]
        if any(query == k for k in keys):
            hits.append((0, bp))
        elif any(within(query, k) or within(k, query) for k in keys):
            hits.append((1, bp))
        elif query and query in norm(app.get("category", "")):
            hits.append((2, bp))
    hits.sort(key=lambda h: h[0])
    excluded = []
    for item in read(CATALOG / "_excluded.json").get("apps", []) if (CATALOG / "_excluded.json").exists() else []:
        keys = [norm(n) for n in [item.get("name"), item.get("name_local")] + list(item.get("aliases") or []) if n]
        if any(query == k or within(query, k) or within(k, query) for k in keys):
            excluded.append(item)
    out = {"query": args.text, "matches": [row(bp, args.lang) for _, bp in hits][:8], "excluded": excluded}
    if hits and hits[0][0] == 0:
        out["next"] = f"anyapp.py show {hits[0][1]['id']}"
    elif excluded:
        out["next"] = "This app is out of scope; tell the person why and offer the nearest listed loop."
    elif not hits:
        out["next"] = "Not listed. Run the fit gate (`anyapp.py fit --value ...`), then `anyapp.py new`."
    emit(out)


def render(bp, lang):
    zh = lang == "zh"
    app = bp["app"]
    title = app["name"] + (f"（{app['name_local']}）" if app.get("name_local") else "")
    size = bp["unit"]["size"]
    lines = [
        f"# {title} → {t(bp['unit']['name'], lang)}",
        "",
        f"{'行为' if zh else 'Behavior'}: {t(bp['behavior'], lang)}",
        f"{'人们用它做什么' if zh else 'Job'}: {t(bp['job'], lang)}",
        f"{'循环' if zh else 'Loop'}: {bp['loop']} · {'结论' if zh else 'Verdict'}: {bp['verdict']}",
        f"{'一份' if zh else 'Unit'}: {t(bp['unit']['name'], lang)} · {bp['unit']['format']} · "
        f"{size['default']} {size['unit']} ({size['min']}-{size['max']})",
        f"{'节奏' if zh else 'Rhythm'}: {bp['rhythm']['trigger']}"
        + (f" · {t(bp['rhythm'].get('default'), lang)}" if bp['rhythm'].get('default') else ""),
        "",
        f"## {'只问一次' if zh else 'Ask once'}",
        *[f"- {q}" for q in t(bp["ask_once"], lang)],
        "",
        f"## {'素材来源' if zh else 'Sources'}",
        *[f"- {s}" for s in t(bp["sources"], lang)],
        "",
        f"## {'步骤' if zh else 'Stages'}",
    ]
    for n, stage in enumerate(bp["stages"], 1):
        needs = ", ".join(stage.get("needs") or []) or ("无" if zh else "none")
        lines.append(f"{n}. **{stage['id']}** ({'需要' if zh else 'needs'}: {needs}) {t(stage['do'], lang)}")
        for cap, text in (stage.get("fallback") or {}).items():
            lines.append(f"   - {'没有' if zh else 'without'} {cap}: {t(text, lang)}")
    lines += [
        "",
        f"## {'交付前检查' if zh else 'Checks before delivery'}",
        *[f"- {c}" for c in t(bp["checks"], lang)],
        "",
        f"## {'怎么越用越准' if zh else 'How it learns'}",
        f"{t(bp['feedback']['signal'], lang)} → {', '.join(t(bp['feedback']['tunes'], lang))}",
        "",
        f"## {'留在原 App 里的' if zh else 'What stays in the app'}",
        t(bp["stays_in_app"], lang),
        "",
        f"## {'例子' if zh else 'Example'}",
        f"{'用户' if zh else 'Ask'}: {t(bp['example']['ask'], lang)}",
        f"{'结果' if zh else 'Result'}: {t(bp['example']['result'], lang)}",
        "",
        f"{'用量' if zh else 'Usage'}: {t(app['usage'], lang)} ({app['usage_source']})",
        f"{'官方连接器' if zh else 'Official connector'}: {t(app['connector'], lang)} "
        f"({'核对于' if zh else 'checked'} {app['checked']})",
    ]
    return "\n".join(lines) + "\n"


def cmd_show(args):
    bp, _ = load(args.ref)
    if args.json:
        emit(bp)
    else:
        print(render(bp, args.lang), end="")


# ---------------------------------------------------------------- fit gate and new blueprints

def cmd_fit(args):
    verdict, loop, reason = FIT[args.value]
    if verdict in VERDICTS and args.connector == "yes":
        verdict, loop = "use-connector", None
        reason = ("The app already has an official connector or MCP server. Use that; "
                  "a rebuilt copy would be worse than the real thing.")
    out = {"verdict": verdict, "loop": loop, "reason": reason}
    if verdict in VERDICTS:
        out["next"] = f"anyapp.py new <id> --name <App> --loop {loop}"
        if args.connector == "unknown":
            out["note"] = "Check for an official connector first: the app's developer site and the host's connector directory."
    elif verdict == "use-connector":
        out["next"] = "Connect the official connector. Offer a companion skill only for what the connector cannot do."
    else:
        out["next"] = ("Say plainly that this app cannot be rebuilt, name what the agent can still do "
                       "around it (drafts, summaries of the person's own exports), and stop.")
    emit(out)


SKELETON_STAGES = {
    "feed": [("plan", [], "TODO: pick the topic for this unit from the brief (`app.py plan`)."),
             ("research", ["web"], "TODO: gather material from the sources."),
             ("write", [], "TODO: write the unit at the size and depth in the brief."),
             ("check", [], "TODO: run the checks; fix what fails."),
             ("render", [], "TODO: render the unit into its final format with kit.py."),
             ("deliver", [], "TODO: hand it over, log it (`app.py log`), ask for a 1-5 rating.")],
    "coach": [("intake", [], "TODO: turn the person's material into cards (`app.py card add`)."),
              ("plan", [], "TODO: get today's due and new cards (`app.py plan`)."),
              ("session", [], "TODO: run the session one item at a time; grade each (`app.py grade`)."),
              ("wrap", [], "TODO: summarise, log the session (`app.py log`), name tomorrow's load.")],
    "studio": [("intake", ["files"], "TODO: open a job for the files (`app.py job new`)."),
               ("make", [], "TODO: do the work on the files."),
               ("check", [], "TODO: run the checks; fix what fails."),
               ("deliver", [], "TODO: hand over the outputs and close the job (`app.py job done`).")],
    "ledger": [("capture", [], "TODO: record entries as the person reports them (`app.py add`)."),
               ("review", [], "TODO: when a review is due (`app.py plan`), compute it (`app.py review`)."),
               ("write", [], "TODO: write the review: what changed, why, one thing to do next."),
               ("deliver", [], "TODO: hand it over and log it (`app.py log`).")],
    "guide": [("clarify", [], "TODO: restate the question and the constraints that decide it."),
              ("research", ["web"], "TODO: gather options and evidence from the sources."),
              ("write", [], "TODO: write the answer in the unit's format."),
              ("check", [], "TODO: run the checks; fix what fails."),
              ("deliver", [], "TODO: hand it over, log it (`app.py log`), ask for a rating.")],
}


def cmd_new(args):
    if not SLUG.match(args.id):
        raise Fail("id: lowercase words joined by hyphens")
    todo = {"en": "TODO", "zh": "TODO"}
    stages = []
    for sid, needs, text in SKELETON_STAGES[args.loop]:
        stage = {"id": sid, "do": {"en": text, "zh": "TODO"}, "needs": needs}
        if needs == ["web"]:
            stage["fallback"] = {"web": {"en": "TODO: what to do offline (ask the person for the material, or say what could not be checked).", "zh": "TODO"}}
        stages.append(stage)
    bp = {
        "schema": 2, "id": args.id,
        "app": {"name": args.name, "name_local": None, "aliases": [], "region": args.region,
                "category": "TODO", "usage": todo, "usage_source": "TODO", "connector": todo,
                "checked": "TODO"},
        "verdict": "companion" if args.loop in ("studio", "ledger") else "rebuild",
        "loop": args.loop, "job": todo, "behavior": todo,
        "unit": {"name": todo, "format": "TODO", "size": {"default": 0, "min": 0, "max": 0, "unit": "TODO"}},
        "ask_once": [todo, todo], "sources": [todo], "stages": stages,
        "caps": {"required": ["write"] + (["files"] if args.loop == "studio" else []),
                 "preferred": ["web"] if args.loop in ("feed", "guide") else []},
        "state": {"profile": {}, "arms": []},
        "rhythm": {"trigger": "schedule" if args.loop in ("feed", "coach", "ledger") else "on-demand",
                   "default": todo},
        "feedback": {"signal": todo, "tunes": ["TODO"]},
        "checks": [todo, todo], "stays_in_app": todo, "example": {"ask": todo, "result": todo},
    }
    text = json.dumps(bp, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8")
        emit({"ok": True, "out": args.out, "loop": LOOP_INFO[args.loop]["en"],
              "next": f"Replace every TODO, then `anyapp.py validate {args.out}` and `anyapp.py scaffold {args.out} --out DIR`."})
    else:
        print(text, end="")


# ---------------------------------------------------------------- check and scaffold

def machine_caps(have):
    cmd = [sys.executable, str(RUNTIME / "kit.py"), "caps"] + (["--have", have] if have else [])
    done = subprocess.run(cmd, capture_output=True, text=True)
    if done.returncode != 0:
        raise Fail(done.stderr.strip() or "capability probe failed")
    return json.loads(done.stdout)["caps"]


def cmd_check(args):
    bp, _ = load(args.ref)
    caps = machine_caps(args.have)
    required = [c for c in bp["caps"]["required"] if not caps.get(c)]
    stages = []
    for stage in bp["stages"]:
        missing = [n for n in stage.get("needs") or [] if not caps.get(n)]
        entry = {"id": stage["id"], "ok": not missing}
        if missing:
            entry["missing"] = missing
            entry["fallback"] = {n: t(stage["fallback"][n], args.lang) for n in missing
                                 if n in (stage.get("fallback") or {})}
        stages.append(entry)
    emit({"id": bp["id"], "runnable": not required, "missing_required": required,
          "full_quality": not required and all(s["ok"] for s in stages), "stages": stages, "caps": caps})


RECIPES = {
    "feed": """1. `python3 scripts/app.py today` shows whether a unit is due and what is already made today.
2. `python3 scripts/app.py plan` returns one brief per unit: topic, why it was picked, size, depth, titles to avoid repeating, and each stage with fallbacks already resolved for this machine.
3. Work through the stages below for each brief. Do not skip `check`.
4. `python3 scripts/app.py log UNIT_ID --title "..." --file PATH --summary "..."` records what was delivered.
5. Ask for a rating from 1 to 5 and any words. `python3 scripts/app.py rate last 4 --note "too long"`. The next plan uses it.

A request such as "do one on X next" goes to `python3 scripts/app.py queue add "X"`; queued requests are served before anything the agent picks.""",
    "coach": """1. New material from the person becomes cards: `python3 scripts/app.py card add --front "..." --back "..." --tag T --source S`, or `card import FILE` for many.
2. `python3 scripts/app.py plan` returns today's session: the cards that are due, the new cards that fit, and the streak.
3. Run the session one card at a time. Show the front, wait for the answer, then show the back and say what was right or wrong.
4. Grade every card: `python3 scripts/app.py grade CARD_ID again|hard|good|easy`. A missed card comes back tomorrow; a known one moves out to 2, 4, 7, 15, then 30 days.
5. `python3 scripts/app.py log UNIT_ID --title "..." --summary "..."` closes the session. Say what is due tomorrow.""",
    "studio": """1. `python3 scripts/app.py job new --input FILE...` opens a job, copies nothing, and records a checksum of every input.
2. Work through the stages below on the job's files. Never change an input file; write outputs next to the job.
3. `python3 scripts/app.py job done JOB_ID --output FILE...` closes the job and records the outputs.
4. `python3 scripts/app.py log JOB_ID --title "..." --file PATH` adds it to the history, then ask for a 1-5 rating: `python3 scripts/app.py rate last 5`.
5. `python3 scripts/app.py job list --open` shows anything left unfinished.""",
    "ledger": """1. When the person reports something, record it: `python3 scripts/app.py add --kind K --value V --unit U --note "..."`. For an export file, read it and add one entry per row.
2. `python3 scripts/app.py plan` says whether a review is due and for which window.
3. `python3 scripts/app.py review` returns the numbers for the window: totals by kind, change against the period before, and progress against goals.
4. Write the review from those numbers only. Work through the stages below.
5. `python3 scripts/app.py log UNIT_ID --title "..." --file PATH` records it. Ask for a 1-5 rating.""",
    "guide": """1. Restate the question in one sentence with the constraints that decide it. Ask only for a constraint that would change the answer.
2. `python3 scripts/app.py plan` returns a brief with the size, the depth, and each stage with fallbacks resolved for this machine.
3. Work through the stages below. Do not skip `check`.
4. `python3 scripts/app.py log UNIT_ID --title "..." --file PATH --summary "..."` records the answer so a later question can build on it.
5. Ask for a 1-5 rating: `python3 scripts/app.py rate last 4 --note "..."`.""",
}


def skill_md(bp, lang, name):
    app = bp["app"]
    label = app.get("name_local") if lang == "zh" and app.get("name_local") else app["name"]
    behavior = t(bp["behavior"], lang).rstrip("。.")
    ask = t(bp["example"]["ask"], lang)
    desc = (f"{behavior}. A personal rebuild of what people use {app['name']} for: the agent makes it for one "
            f"person and learns from their feedback; it never opens or automates the app. "
            f"Use when the user asks for something like: {ask}")
    desc = desc.replace("<", "").replace(">", "").replace('"', "'")[:1000]
    out = ["---", f"name: {name}", f'description: "{desc}"', "---", "", f"# {label} → {t(bp['unit']['name'], lang)}", "",
           t(bp["behavior"], lang), "",
           f"This skill rebuilds the loop behind {app['name']} for one person. It does not open, scrape or "
           f"automate the app, and it does not use the app's content. Talk to the person in their own language.",
           "", "## First run", "",
           "1. `python3 scripts/app.py init` creates the state folder and prints its path as `home`. Then "
           "`python3 scripts/kit.py caps --have web,schedule --save HOME` (with that path) records what this "
           "machine can do. List after `--have` only what you really have: `web` (search and fetch), "
           "`browser`, `vision`, `schedule`, `message`.",
           "2. Ask these once, in one message, and accept \"you choose\":"]
    out += [f"   - {q}" for q in t(bp["ask_once"], lang)]
    out += ["3. Store the answers: `python3 scripts/app.py profile --set key=value` and, for topics, "
            "`python3 scripts/app.py interest NAME WEIGHT` (-1 never, 1 love).",
            "4. Deliver the first unit in the same turn. Setup is not the result.", "",
            "## Every run", "", RECIPES[bp["loop"]], "", "## Stages", ""]
    for n, stage in enumerate(bp["stages"], 1):
        needs = ", ".join(stage.get("needs") or [])
        out.append(f"{n}. **{stage['id']}**{f' (needs {needs})' if needs else ''}: {t(stage['do'], lang)}")
        for cap, text in (stage.get("fallback") or {}).items():
            out.append(f"   - Without `{cap}`: {t(text, lang)}")
    size = bp["unit"]["size"]
    out += ["", "## The unit", "",
            f"One {t(bp['unit']['name'], lang)}, format `{bp['unit']['format']}`, {size['default']} {size['unit']} "
            f"by default (never under {size['min']} or over {size['max']}). The brief from `plan` carries the "
            f"size for this person; follow the brief.", "",
            "## Sources", ""]
    out += [f"- {s}" for s in t(bp["sources"], lang)]
    out += ["", "## Checks before delivery", ""]
    out += [f"- {c}" for c in t(bp["checks"], lang)]
    out += ["", "If a check fails, fix the unit and check again. If it still fails, deliver nothing and say what is missing.",
            "", "## How it learns", "",
            f"{t(bp['feedback']['signal'], lang)} This tunes: {', '.join(t(bp['feedback']['tunes'], lang))}.", "",
            "## Rhythm", ""]
    rhythm = bp["rhythm"]
    if rhythm["trigger"] == "schedule":
        out.append(f"Default: {t(rhythm.get('default'), lang)}. If the host can schedule, set it up once and tell the "
                   f"person how to stop it. If it cannot, say so and run when asked; `python3 scripts/app.py today` "
                   f"says whether a unit is due.")
    else:
        out.append("Runs when the person asks. Nothing is scheduled.")
    out += ["", "## What stays in the app", "", t(bp["stays_in_app"], lang), "",
            "## Rules", "",
            "- Never sign in to, scrape or automate the app, and never copy its paid or licensed content.",
            "- Work only from public sources and from what the person gives you. Name sources for facts.",
            "- State lives in `~/.anyapp/" + bp["id"] + "/` (or `$ANYAPP_HOME`). `python3 scripts/app.py export` shows all of it; "
            "`reset --yes` deletes it. Tell the person where it is the first time.",
            "- If a tool is missing, use the fallback written on the stage and say what was different. Never fail silently.",
            "- `kit.py tts` uses the first speech engine it finds. `edge-tts` sends the text to Microsoft's speech "
            "service; the others run on this machine. Say which one was used the first time, and set "
            "`ANYAPP_TTS_BACKENDS` if the person wants local only.",
            "- `python3 scripts/app.py --help` and `python3 scripts/kit.py --help` list every command.", ""]
    return "\n".join(out)


def cmd_scaffold(args):
    bp, _ = load(args.ref)
    errs = validate(bp)
    if errs:
        raise Fail("blueprint is not valid: " + "; ".join(errs[:5]))
    name = args.name or f"my-{bp['id']}"
    if not SLUG.match(name) or len(name) > 64:
        raise Fail("--name: lowercase words joined by hyphens, at most 64 characters")
    root = Path(args.out).expanduser() / name
    if root.exists() and not args.force:
        raise Fail(f"{root} already exists; pass --force to replace it")
    if root.exists():
        shutil.rmtree(root)
    (root / "scripts").mkdir(parents=True)
    for file in ("app.py", "kit.py"):
        shutil.copy2(RUNTIME / file, root / "scripts" / file)
    (root / "blueprint.json").write_text(json.dumps(bp, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (root / "SKILL.md").write_text(skill_md(bp, args.lang, name), encoding="utf-8")
    emit({"ok": True, "skill": name, "path": str(root),
          "files": sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()),
          "next": f"Read {root / 'SKILL.md'} and run its First run section now, in this turn."})


# ---------------------------------------------------------------- build the catalog pages

def cmd_build(args):
    bps = [read(p) for p in catalog_files()]
    bad = {bp.get("id"): validate(bp) for bp in bps}
    bad = {k: v for k, v in bad.items() if v}
    if bad:
        raise Fail("fix the catalog first: " + json.dumps(bad, ensure_ascii=False))
    order = {r: i for i, r in enumerate(REGIONS)}
    bps.sort(key=lambda b: (order[b["app"]["region"]], b["id"]))
    index = {"schema": 2, "count": len(bps), "apps": [
        {**row(bp, "en"), "behavior_zh": t(bp["behavior"], "zh"), "format": bp["unit"]["format"],
         "category": bp["app"]["category"]} for bp in bps]}
    (CATALOG / "_index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    refs = SKILL / "references"
    refs.mkdir(exist_ok=True)
    for lang, file in (("en", "catalog.md"), ("zh", "catalog.zh.md")):
        zh = lang == "zh"
        lines = [f"# 目录：{len(bps)} 个 App，各自变成什么行为" if zh else
                 f"# Catalog: {len(bps)} apps and the behavior each becomes", "",
                 ("由 `scripts/anyapp.py build` 从 `catalog/*.json` 生成，请勿手改。完整蓝图用 `anyapp.py show ID --lang zh`。"
                  if zh else
                  "Generated from `catalog/*.json` by `scripts/anyapp.py build`; do not edit by hand. "
                  "`anyapp.py show ID` prints a full blueprint."), ""]
        for region, heading in (("CN", "中国" if zh else "China"), ("US", "美国" if zh else "United States"),
                                ("GLOBAL", "全球" if zh else "Global")):
            group = [bp for bp in bps if bp["app"]["region"] == region]
            if not group:
                continue
            lines += [f"## {heading}", "",
                      "| App | 循环 | 智能体的行为 | 一份成品 | 例子 |" if zh else
                      "| App | Loop | What the agent does | One unit | Example ask |",
                      "|---|---|---|---|---|"]
            for bp in group:
                app = bp["app"]
                label = (f"{app['name_local']} ({app['name']})" if app.get("name_local") else app["name"])
                cells = [f"{label} `{bp['id']}`", bp["loop"], t(bp["behavior"], lang),
                         f"{t(bp['unit']['name'], lang)} · {bp['unit']['format']}", t(bp["example"]["ask"], lang)]
                lines.append("| " + " | ".join(str(c).replace("|", "/").replace("\n", " ") for c in cells) + " |")
            lines.append("")
        (refs / file).write_text("\n".join(lines), encoding="utf-8")
    emit({"ok": True, "apps": len(bps), "wrote": ["catalog/_index.json", "references/catalog.md", "references/catalog.zh.md"]})


# ---------------------------------------------------------------- CLI

def main(argv=None):
    parser = argparse.ArgumentParser(prog="anyapp.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("list"); p.add_argument("--loop", choices=LOOPS); p.add_argument("--region", choices=REGIONS)
    p.add_argument("--lang", choices=("en", "zh"), default="en"); p.set_defaults(fn=cmd_list)
    p = sub.add_parser("find"); p.add_argument("text"); p.add_argument("--lang", choices=("en", "zh"), default="en")
    p.set_defaults(fn=cmd_find)
    p = sub.add_parser("show"); p.add_argument("ref"); p.add_argument("--lang", choices=("en", "zh"), default="en")
    p.add_argument("--json", action="store_true"); p.set_defaults(fn=cmd_show)
    p = sub.add_parser("fit"); p.add_argument("--value", choices=sorted(FIT), required=True)
    p.add_argument("--connector", choices=("yes", "no", "unknown"), default="unknown"); p.set_defaults(fn=cmd_fit)
    p = sub.add_parser("new"); p.add_argument("id"); p.add_argument("--name", required=True)
    p.add_argument("--loop", choices=LOOPS, required=True); p.add_argument("--region", choices=REGIONS, default="GLOBAL")
    p.add_argument("--out"); p.set_defaults(fn=cmd_new)
    p = sub.add_parser("validate"); p.add_argument("refs", nargs="*"); p.set_defaults(fn=cmd_validate)
    p = sub.add_parser("check"); p.add_argument("ref"); p.add_argument("--have", default="")
    p.add_argument("--lang", choices=("en", "zh"), default="en"); p.set_defaults(fn=cmd_check)
    p = sub.add_parser("scaffold"); p.add_argument("ref"); p.add_argument("--out", required=True)
    p.add_argument("--lang", choices=("en", "zh"), default="en"); p.add_argument("--name")
    p.add_argument("--force", action="store_true"); p.set_defaults(fn=cmd_scaffold)
    p = sub.add_parser("build"); p.set_defaults(fn=cmd_build)
    args = parser.parse_args(argv)
    try:
        return args.fn(args) or 0
    except Fail as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
