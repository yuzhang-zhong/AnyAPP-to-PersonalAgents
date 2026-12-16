#!/usr/bin/env python3
"""AnyApp: turn an app into a skill a personal agent can run for one person.

Standard library only, Python 3.9+. Every command prints JSON unless it says
otherwise. Nothing here goes online or drives an app.

  list [--loop L] [--region R] [--lang en|zh]     the catalog, one line per app
  find TEXT [--like WHAT_IT_DOES]                 is this app in the catalog? what is nearest?
  show ID|FILE [--lang en|zh] [--json]            one blueprint, readable
  fit --value V [--connector yes|no|unknown]      the fit gate for an app that is not listed
  fit --values                                    the nine values the gate knows, one line each
  new ID --name NAME --loop L [--out FILE]        a blueprint skeleton to fill in
  validate [ID|FILE ...]                          schema check (default: whole catalog)
  check ID|FILE [--have web,schedule,...]         which stages degrade on this machine
  graph ID|FILE [--format json|mermaid|dot]       the loop as a graph: inputs, engine, stages, unit, you,
                                                  signal, memory, and the cycle that closes it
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
GATE_KINDS = ("taste", "consent")
REGIONS = ("CN", "US", "GLOBAL")
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
# The settings through which a blueprint adapts its loop's engine to the app's own algorithm, with their bounds.
NATIVE_SETTINGS = {
    "feed": {"half_life_days": (0.05, 3650), "diversity": (0, 1), "explore": (0, 1), "series_boost": (1, 3)},
    "coach": {"target_recall": (0.7, 0.97)},
    "studio": {"explore": (0, 1)},
    "ledger": {"z": (2, 6)},
    "guide": {"learn_rate": (0.01, 0.5)},
}


def stage_after(stages, i):
    """The stages that must finish before stage i starts: its `after` list, or else the stage before it."""
    stage = stages[i]
    if isinstance(stage, dict) and "after" in stage:
        return list(stage["after"] or [])
    return [stages[i - 1].get("id")] if i > 0 and isinstance(stages[i - 1], dict) else []


def stage_backs(stage):
    """A stage's send-backs as a list (a blueprint may write one as an object)."""
    back = stage.get("back") if isinstance(stage, dict) else None
    if back is None:
        return []
    return back if isinstance(back, list) else [back]


def stage_shape(stages, i, lang):
    """Plain lines on where a stage sits in the graph: what it waits for, what runs beside it, when it runs at all
    and whether it repeats. Empty for a stage that simply follows the one before."""
    zh = lang == "zh"
    stage, ids = stages[i], [s["id"] for s in stages]
    after, out = stage_after(stages, i), []
    default = [ids[i - 1]] if i else []
    if after != default:
        if not after:
            out.append("这一步不用等别的步骤，一开始就可以做" if zh else "Starts with the run; it waits for no other stage")
        elif len(after) == 1:
            out.append(f"等 `{after[0]}` 做完再开始" if zh else f"Starts once `{after[0]}` is done")
        else:
            names = "、".join(f"`{a}`" for a in after) if zh else ", ".join(f"`{a}`" for a in after)
            out.append(f"等 {names} 都做完再开始" if zh else f"Starts once {names} are all done")
    beside = [s["id"] for j, s in enumerate(stages) if j != i and stage_after(stages, j) == after
              and s["id"] not in after]
    if beside:
        names = "、".join(f"`{b}`" for b in beside) if zh else ", ".join(f"`{b}`" for b in beside)
        out.append(f"可以和 {names} 同时做" if zh else f"Can run at the same time as {names}")
    if stage.get("when"):
        out.append(f"只在这种情况下做：{t(stage['when'], lang)}；否则跳过，后面的步骤照常进行" if zh else
                   f"Only when: {t(stage['when'], lang)}. Otherwise skip it; the stages after it go on as usual")
    if stage.get("repeat"):
        r = stage["repeat"]
        out.append(f"重复做，直到{t(r['until'], lang)}，最多 {r['max']} 轮" if zh else
                   f"Repeat until: {t(r['until'], lang)} (at most {r['max']} rounds)")
    return out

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


FIT_MEANING = {
    "content": "things to read, watch or hear",
    "practice": "drills, lessons, cards, quizzes: getting better at something",
    "decision": "an answer, a recommendation, a plan for one question",
    "own-files": "work done on the person's own files (scans, clips, photos, drafts)",
    "own-records": "sense made of what the person logs or exports (runs, spending, books)",
    "people": "other people being there: chat, friends, followers, sellers, matches",
    "inventory": "live supply the service holds: rides, rooms, stock, couriers, seats",
    "payments": "moving money",
    "device": "hardware or sensors only the app can reach",
}

# What each listed app is for, in the words people search with. Names and aliases stay in the blueprint.
KEYWORDS = {
    "anki": "flashcards spaced repetition memorize memory 闪卡 记忆卡 间隔重复 背诵 记忆",
    "baicizhan": "vocabulary words english 背单词 单词 词汇 英语",
    "bilibili": "video learning lectures tutorials 视频 学习 网课 教程",
    "calm": "meditation sleep mindfulness relax breathing 冥想 助眠 睡眠 正念 放松 呼吸",
    "camscanner": "scan scanner documents ocr receipts 扫描 文档 文件整理 票据 归档",
    "dedao": "courses book digest knowledge lectures 听书 课程 知识付费 通识 讲书",
    "duolingo": "language learning speaking 学外语 语言学习 外语 口语 学语言",
    "fanqie": "novel fiction audiobook story 小说 网文 有声书 故事",
    "goodreads": "reading log books tracker 读书 书单 阅读记录 读书记录",
    "google-news": "news headlines briefing 新闻 时事 简报 早报",
    "google-photos": "photos album memories 相册 照片 回忆 影集",
    "google-translate": "translate translation interpreter 翻译 口译",
    "grammarly": "writing grammar proofreading editing 写作 语法 润色 改稿 校对",
    "jiakaobaodian": "driving test theory licence license 驾考 驾照 科目一 科目四 考驾照",
    "jianying": "video editing editor clips 剪辑 剪视频 视频制作 剪片",
    "keep": "fitness workout training exercise gym 健身 运动 训练 锻炼",
    "kindle": "reading highlights ebook notes 读书 划线 笔记 电子书 阅读",
    "linkedin": "job search resume cv career interview 求职 简历 找工作 职场 面试",
    "moji-weather": "weather forecast 天气 天气预报 穿衣",
    "netflix": "movies tv shows series watch 电影 电视剧 追剧 看什么 片单",
    "nike-run-club": "running run jogging marathon 跑步 跑步训练 马拉松",
    "nyt-games": "puzzle puzzles word game crossword 解谜 字谜 益智 游戏 填字",
    "rocket-money": "budget subscriptions finance expenses spending 记账 订阅 预算 理财 账单 开销",
    "toutiao": "news feed headlines 新闻 资讯 头条 热点",
    "xiachufang": "recipes cooking meal plan dinner 菜谱 做饭 食谱 下厨 吃什么",
    "xiaohongshu": "guides recommendations lifestyle reviews 攻略 种草 推荐 探店 测评",
    "ximalaya": "podcast podcasts audio radio 播客 音频 电台 听书",
    "youtube": "video learning tutorials 视频 学习 教程",
    "zhihu": "questions answers research 问答 提问 回答 知乎式",
    "zuoyebang": "homework tutoring study problems 作业 辅导 题目 讲题 学习",
}
FILLER = {"app", "apps", "an", "a", "the", "for", "to", "my", "of", "like", "software", "application"}
FILLER_ZH = ("这个", "那个", "软件", "应用", "一个", "类似", "之类", "的app", "app")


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


def runtime():
    """The runtime engine module, for the graph and the engine descriptions it owns."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("anyapp_runtime", RUNTIME / "app.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ENGINE_USE = {
    "feed": {
        "en": "When there is more than one thing it could make today (stories found this morning, several episode ideas), write them to a JSON file, `[{\"id\", \"title\", \"topic\", \"published\", \"size\"}]`, and run `python3 scripts/app.py rank FILE --n N`. Make the top ones; `parts` says why each scored as it did. When the person chooses one from a list you showed, run `python3 scripts/app.py pick ID`.",
        "zh": "今天能做的不止一样时（早上找到的几条新闻、几个选题），把它们写进一个 JSON 文件 `[{\"id\", \"title\", \"topic\", \"published\", \"size\"}]`，运行 `python3 scripts/app.py rank FILE --n N`，做排在前面的；`parts` 说明每一项为什么得这个分。用户从你给的列表里挑了一个时，运行 `python3 scripts/app.py pick ID`。",
    },
    "coach": {
        "en": "`python3 scripts/app.py rank` orders reviewed cards by how likely the person is to have forgotten them. Start a session with the top ones, and in the wrap give `mastery` per tag in plain words. Every `grade` trains the model.",
        "zh": "`python3 scripts/app.py rank` 按「多半已经忘了」的程度给复习过的卡片排序。练习先从排在前面的开始，收尾时用大白话说说每个标签的 `mastery`。每次 `grade` 都在训练这个模型。",
    },
    "studio": {
        "en": "Log every unit with `--tag DIMENSION=VALUE` for the dimensions in `state.arms`, so stars can teach the engine. `python3 scripts/app.py rank` recommends a value per dimension for the next job; with a JSON file of presets `[{\"id\", \"title\", \"tags\"}]` it ranks them. `pick ID` records the person's choice.",
        "zh": "记录每份成品时，按 `state.arms` 里的维度加上 `--tag 维度=取值`，星级才能教会引擎。`python3 scripts/app.py rank` 会给下一单的每个维度推荐一个取值；传入预设的 JSON 文件 `[{\"id\", \"title\", \"tags\"}]` 时给它们排序。`pick ID` 记下用户的选择。",
    },
    "ledger": {
        "en": "`python3 scripts/app.py rank` lists entries far from the usual amount, fixed bills whose price changed, and weekly trends. Open the review with the alerts, each in one plain sentence.",
        "zh": "`python3 scripts/app.py rank` 会列出和平时金额差得很远的记录、价格变了的固定账单，以及每周趋势。回顾开头先讲这些提醒，每条一句大白话。",
    },
    "guide": {
        "en": "When the answer compares options, write them to a JSON file with a number per criterion, `{\"criteria\": {\"price\": {\"weight\": 0.5, \"better\": \"lower\", \"max\": 300}}, \"options\": [{\"id\", \"title\", \"features\": {...}}]}`, and run `python3 scripts/app.py rank FILE`. Lasting criteria go in the profile: `profile --set criteria.NAME=...`. Show what each criterion contributed and what was left out and why. When the person chooses, run `python3 scripts/app.py pick ID`: the weights move toward what they really care about.",
        "zh": "答案要比较几个选项时，把它们写进 JSON 文件，每个标准一个数字：`{\"criteria\": {\"price\": {\"weight\": 0.5, \"better\": \"lower\", \"max\": 300}}, \"options\": [{\"id\", \"title\", \"features\": {...}}]}`，运行 `python3 scripts/app.py rank FILE`。长期有效的标准存进设置：`profile --set criteria.NAME=...`。给出每个标准各贡献了多少、哪些被去掉以及原因。用户选定后运行 `python3 scripts/app.py pick ID`，权重会移向用户真正在意的东西。",
    },
}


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
    need(bp.get("lang") in (None, "en", "zh"), "lang: en or zh (the language a generated skill runs in)")
    need(isinstance(bp.get("id"), str) and SLUG.match(bp.get("id", "")), "id: lowercase words joined by hyphens")
    app = bp.get("app") or {}
    need(isinstance(app.get("name"), str) and app.get("name"), "app.name: required")
    need(app.get("region") in REGIONS, f"app.region: one of {', '.join(REGIONS)}")
    need(isinstance(app.get("category"), str) and app.get("category"), "app.category: required")
    personal = bp.get("lang") in ("en", "zh")     # written for one person: no usage figure to research
    if not personal or app.get("usage") is not None:
        text("app.usage", app.get("usage"))
    if not personal or app.get("usage_source") is not None:
        need(isinstance(app.get("usage_source"), str) and app.get("usage_source"),
             "app.usage_source: a URL or 'not disclosed'")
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
    need(all(isinstance(n, (int, float)) for n in nums) and nums[1] > 0,
         "unit.size.default: above zero (how big one unit is, in unit.size.unit)")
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
    need(isinstance(stages, list) and 3 <= len(stages) <= 10, "stages: 3 to 10")
    seen, ancestors = set(), {}
    for i, stage in enumerate(stages if isinstance(stages, list) else []):
        where = f"stages[{i}]"
        if not isinstance(stage, dict):
            errs.append(f"{where}: must be an object")
            continue
        sid = stage.get("id")
        need(isinstance(sid, str) and SLUG.match(sid or "") and sid not in seen, f"{where}.id: unique slug")
        after = stage.get("after", None)
        if after is not None:
            need(isinstance(after, list) and all(a in seen for a in after) and len(set(after)) == len(after),
                 f"{where}.after: a list of earlier stages ([] for a stage that starts the run)")
        up = set()
        for a in stage_after(stages, i) if (after is None or isinstance(after, list)) else []:
            if a in ancestors:
                up |= {a} | ancestors[a]
        ancestors[sid] = up
        seen.add(sid)
        text(f"{where}.do", stage.get("do"))
        if stage.get("when") is not None:
            text(f"{where}.when", stage.get("when"))
        repeat = stage.get("repeat")
        if repeat is not None:
            need(isinstance(repeat, dict) and isinstance(repeat.get("max"), int) and 2 <= repeat.get("max") <= 8,
                 f"{where}.repeat.max: a whole number from 2 to 8")
            text(f"{where}.repeat.until", (repeat or {}).get("until") if isinstance(repeat, dict) else None)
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
        gate = stage.get("gate")
        if gate is not None:
            need(isinstance(gate, dict) and gate.get("kind") in GATE_KINDS,
                 f"{where}.gate.kind: one of {', '.join(GATE_KINDS)}")
            text(f"{where}.gate.ask", (gate or {}).get("ask") if isinstance(gate, dict) else None)
        back = stage.get("back")
        if back is not None:
            items = back if isinstance(back, list) else [back]
            need(bool(items) and len(items) <= 3, f"{where}.back: one send-back, or a list of up to three")
            for j, b in enumerate(items):
                at = f"{where}.back" + (f"[{j}]" if isinstance(back, list) else "")
                need(isinstance(b, dict) and b.get("to") in ancestors.get(sid, set()),
                     f"{at}.to: a stage that leads to this one")
                text(f"{at}.when", (b or {}).get("when") if isinstance(b, dict) else None)
    if isinstance(stages, list):
        need(any(isinstance(s, dict) and s.get("gate") for s in stages),
             "stages: at least one gate where the person confirms")
        need(any(isinstance(s, dict) and s.get("back") for s in stages),
             "stages: at least one back edge, where a check sends work to an earlier stage")
        need(any(isinstance(s, dict) and not s.get("when") for s in stages),
             "stages: at least one stage that runs every time (not a `when` stage)")
    native = bp.get("native")
    if native is not None:
        if not isinstance(native, dict):
            errs.append("native: must be an object")
        else:
            for key in ("name", "does", "here"):
                text(f"native.{key}", native.get(key))
            settings = native.get("settings") or {}
            allowed = NATIVE_SETTINGS.get(bp.get("loop"), {})
            need(isinstance(settings, dict), "native.settings: an object")
            for key, value in (settings.items() if isinstance(settings, dict) else []):
                if key not in allowed:
                    errs.append(f"native.settings.{key}: not a {bp.get('loop')} setting "
                                f"({', '.join(allowed) or 'none'})")
                    continue
                lo, hi = allowed[key]
                need(isinstance(value, (int, float)) and not isinstance(value, bool) and lo <= value <= hi,
                     f"native.settings.{key}: a number from {lo} to {hi}")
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
    for where in gendered_paths(bp):
        errs.append(f"{where}: says he or she about someone whose gender is not known; "
                    "write the person, they, 用户 or 对方")
    left = todo_paths(bp)
    if left:
        errs.append(f"{len(left)} TODO still to replace: {', '.join(left)}")
    return errs


GENDERED_EN = re.compile(r"\b(?:he|she|him|his|her|hers|himself|herself)\b", re.I)
GENDERED_ZH = re.compile(r"(?<![其吉])[他她](?![人们])|她们")


def gendered_paths(value, path=""):
    """Paths of text that call a person he or she. The worked example is left alone: its story may name one."""
    if isinstance(value, dict):
        found = []
        for key, item in value.items():
            if not path and key == "example":
                continue
            found += gendered_paths(item, f"{path}.{key}" if path else key)
        return found
    if isinstance(value, list):
        return [p for i, item in enumerate(value) for p in gendered_paths(item, f"{path}[{i}]")]
    if isinstance(value, str) and (GENDERED_ZH.search(value) or GENDERED_EN.search(value)):
        return [path]
    return []


def is_todo(value):
    return value == "TODO" or value.startswith(("TODO:", "TODO："))


def todo_paths(value, path=""):
    """Where the scaffold's TODO markers are still standing, as dotted paths."""
    if isinstance(value, str):
        return [path] if is_todo(value) else []
    if isinstance(value, dict):
        if set(value) == {"en", "zh"} and all(isinstance(v, str) for v in value.values()):
            return [f"{path}.{k}" for k, v in value.items() if is_todo(v)]
        return [hit for key, item in value.items() for hit in todo_paths(item, f"{path}.{key}" if path else key)]
    if isinstance(value, list):
        return [hit for i, item in enumerate(value) for hit in todo_paths(item, f"{path}[{i}]")]
    return []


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


def query_words(text):
    """(latin words, cjk text) of a query, without filler such as "app" or 这个软件."""
    lowered = str(text).lower()
    for word in FILLER_ZH:
        lowered = lowered.replace(word, " ")
    latin = [w for w in re.findall(r"[a-z0-9]+", lowered) if w not in FILLER]
    cjk = "".join(re.findall(r"[^\x00-\x7f]+", lowered))
    cjk = re.sub(r"[\s，。、！？·]+", "", cjk)
    return latin, cjk


def keywords_of(bp):
    """Search words for what the app is for: the built-in list, plus its category."""
    words = KEYWORDS.get(bp.get("id"), "").split()
    words += re.findall(r"[a-z]+", str((bp.get("app") or {}).get("category", "")).lower())
    return [w for w in words if w not in ("and",)]


def job_match(bp, latin, cjk):
    """How well a description of a job fits this blueprint: 0 is no fit."""
    score = 0
    for word in keywords_of(bp):
        if re.search(r"[^\x00-\x7f]", word):
            score += 2 if len(word) >= 2 and cjk and (word in cjk or (len(cjk) >= 2 and cjk in word)) else 0
        elif word in latin or (len(word) >= 5 and any(len(q) >= 5 and (q.startswith(word) or word.startswith(q))
                                                    for q in latin)):
            score += 2
    return score


def cmd_find(args):
    latin, cjk = query_words(args.text)
    query = norm(" ".join(latin) + cjk)
    if not query or (not cjk and len(query) < 2):
        raise Fail("find needs an app name or what the app does, at least two letters: "
                   "`find Ximalaya`, `find 喜马拉雅`, `find podcast`, `find 背单词`")
    short = not cjk and len(query) <= 3                 # "nyt", "keep": whole names only
    hits = []
    for path in catalog_files():
        bp = read(path)
        app = bp.get("app") or {}
        names = [bp.get("id"), app.get("name"), app.get("name_local")] + list(app.get("aliases") or [])
        keys = [norm(n) for n in names if n]
        if any(query == k for k in keys):
            hits.append((0, 0, bp))
        elif not short and any(within(query, k) or within(k, query) for k in keys):
            hits.append((1, 0, bp))
        elif short and any(query in re.findall(r"[a-z0-9]+", str(n).lower()) for n in names if n):
            hits.append((1, 0, bp))                     # a whole word of a name: "nyt" in "NYT Games"
        else:
            like_latin, like_cjk = query_words(args.like) if args.like else ([], "")
            score = job_match(bp, latin + like_latin, cjk + like_cjk)
            if score:
                hits.append((2, -score, bp))
    hits.sort(key=lambda h: (h[0], h[1], h[2]["id"]))
    named = [bp for tier, _, bp in hits if tier < 2]
    similar = [bp for tier, _, bp in hits if tier == 2][:3]
    excluded = []
    for item in read(CATALOG / "_excluded.json").get("apps", []) if (CATALOG / "_excluded.json").exists() else []:
        keys = [norm(n) for n in [item.get("name"), item.get("name_local")] + list(item.get("aliases") or []) if n]
        if any(query == k or (not short and (within(query, k) or within(k, query))) for k in keys):
            excluded.append(item)
    out = {"query": args.text, "matches": [row(bp, args.lang) for bp in named][:8],
           "similar": [row(bp, args.lang) for bp in similar], "excluded": excluded}
    steps = []
    if hits and hits[0][0] == 0 and not excluded:
        out["next"] = f"anyapp.py show {hits[0][2]['id']}" + (" --lang zh" if args.lang == "zh" else "")
        emit(out)
        return
    if excluded:
        steps.append("This app is out of scope: tell the person the reason, and offer what `instead` says "
                     "(and `how`, when the answer is a connector). Do not build a copy.")
    if named:
        ids = ", ".join(bp["id"] for bp in named[:4])
        steps.append(f"Listed under a matching name: {ids}. Check it is the app the person means, "
                     f"then `anyapp.py show ID`.")
    if similar and not named:
        ids = ", ".join(bp["id"] for bp in similar)
        steps.append(f"Not listed by name. These blueprints do the same kind of job: {ids}. Use the nearest as it "
                     f"is (`anyapp.py show ID`), or model a new blueprint on it (`anyapp.py show ID --json`).")
    if not steps:
        steps.append("Not listed. First find out what the app does (ask the person, or look it up), and try "
                     "`find NAME --like WHAT_IT_DOES`. Then run the fit gate (`anyapp.py fit --value ...`) "
                     "and `anyapp.py new`.")
    out["next"] = " ".join(steps)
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
        for line in stage_shape(bp["stages"], n - 1, lang):
            lines.append(f"   - {line}")
        for cap, text in (stage.get("fallback") or {}).items():
            lines.append(f"   - {'没有' if zh else 'without'} {cap}: {t(text, lang)}")
        if stage.get("gate"):
            g = stage["gate"]
            lines.append(f"   - {'你来确认' if zh else 'you confirm'} ({g['kind']}): {t(g['ask'], lang)}")
        for b in stage_backs(stage):
            lines.append(f"   - {'退回' if zh else 'back to'} {b['to']}: {t(b['when'], lang)}")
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
        *([f"{'用量' if zh else 'Usage'}: {t(app['usage'], lang)} ({app.get('usage_source') or '-'})"]
          if app.get("usage") else []),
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

FIT_ZH = {
    "content": "它的价值是可以读、看、听的内容；智能体可以为一个人去查、去做。",
    "practice": "它的价值是练习和复习；智能体可以出题，并且管好复习的节奏。",
    "decision": "它的价值是回答一个问题；智能体可以查清楚再摆出来。",
    "own-files": "它的价值是处理这个人自己的文件；智能体在应用旁边把活干了。",
    "own-records": "它的价值是把这个人自己的记录看明白；智能体拿导出的记录做回顾。",
    "people": "它的价值在于别人都在那里（聊天、关系链、卖家市场）。智能体重建不了这个。",
    "inventory": "它的价值是服务方手里的实时库存（车、房、货、运力）。智能体重建不了这个。",
    "payments": "它的价值是通过服务方自己的通道转钱。智能体不可以重建这个。",
    "device": "它的价值在只有这个应用才够得着的硬件或传感器上。",
}
FIT_MEANING_ZH = {
    "content": "可以读、看、听的东西",
    "practice": "练习、课程、卡片、测验：把一件事练好",
    "decision": "对一个问题的回答、推荐或计划",
    "own-files": "处理这个人自己的文件（扫描件、片段、照片、草稿）",
    "own-records": "把这个人记下或导出的东西看明白（跑步、开销、读书、笔记）",
    "people": "别人都在那里：聊天、好友、粉丝、卖家、匹配",
    "inventory": "服务方手里的实时供给：车、房、库存、骑手、座位",
    "payments": "转钱",
    "device": "只有这个应用才够得着的硬件或传感器",
}


def cmd_fit(args):
    zh = args.lang == "zh"
    if args.values or not args.value:
        emit({"values": {name: {"means": (FIT_MEANING_ZH if zh else FIT_MEANING)[name],
                                "verdict": FIT[name][0], "loop": FIT[name][1]} for name in FIT},
              "order": ("1. 先由价值决定 rebuild、companion 还是 network-bound。2. 对 rebuild 和 companion，"
                        "有官方连接器就变成 use-connector；这个宿主接不上它时（--can-connect no）退回 companion。"
                        "3. network-bound 始终是 network-bound，连接器只是够到真实服务的路。") if zh else
                       ("1. the value decides rebuild, companion or network-bound. 2. for rebuild and companion, "
                        "an official connector turns the verdict into use-connector; when this host cannot connect "
                        "it (--can-connect no) the verdict falls back to companion. 3. network-bound stays "
                        "network-bound; a connector is then only the way to reach the real service."),
              "next": "anyapp.py fit --value VALUE --connector yes|no|unknown [--can-connect yes|no]"})
        return
    verdict, loop, reason = FIT[args.value]
    if zh:
        reason = FIT_ZH[args.value]
    out = {}
    if verdict in VERDICTS and args.connector == "yes":
        if args.can_connect == "no":
            # The better road exists but is closed here: work from what the person can paste or export.
            verdict = "companion"
            reason = ("这个应用有官方连接器或 MCP 服务，但这个宿主接不上。那就做一个伴随技能，"
                      "用这个人粘贴或导出的内容来做；并且说一句：等宿主能接上连接器，那条路更好。" if zh else
                      "The app has an official connector or MCP server, but this host cannot connect it. Build a "
                      "companion that works from what the person pastes or exports, and say once that the "
                      "connector is the better road when the host can use it.")
            out["connector"] = "exists, not connectable here"
        else:
            verdict, loop = "use-connector", None
            reason = ("这个应用已经有官方连接器或 MCP 服务。直接用它；重做一份只会比真的差。" if zh else
                      "The app already has an official connector or MCP server. Use that; "
                      "a rebuilt copy would be worse than the real thing.")
    out = {"verdict": verdict, "loop": loop, "reason": reason, **out}
    if verdict in VERDICTS:
        out["next"] = (f"anyapp.py list --loop {loop}  (pick the nearest finished blueprint as a model), then "
                       f"anyapp.py new <id> --name <App> --loop {loop} --lang {args.lang}")
        if args.connector == "unknown":
            out["note"] = ("先查有没有官方连接器：应用的开发者网站，和宿主的连接器目录。" if zh else
                           "Check for an official connector first: the app's developer site and the host's connector directory.")
    elif verdict == "use-connector":
        out["next"] = ("接上官方连接器。只为连接器做不到的部分提供伴随技能。这个宿主接不上它的话："
                       "anyapp.py fit --value %s --connector yes --can-connect no --lang zh" % args.value if zh else
                       "Connect the official connector. Offer a companion skill only for what the connector cannot "
                       "do. If this host cannot connect it: "
                       "anyapp.py fit --value %s --connector yes --can-connect no" % args.value)
    else:
        if args.connector == "yes":
            out["route"] = ("实时的那部分（真实的人、库存、钱）走连接器。它不会让这个应用变得可重建；只做它周围的事。" if zh else
                            "Use the connector for the live part (the real people, stock or money). It does not "
                            "make the app rebuildable; build only what sits around it.")
        out["next"] = ("直说这个应用重建不了，说出智能体在它周围还能做什么（草稿、对这个人自己导出内容的总结），然后停下。" if zh else
                       "Say plainly that this app cannot be rebuilt, name what the agent can still do "
                       "around it (drafts, summaries of the person's own exports), and stop.")
    emit(out)


SKELETON_STAGES = {
    "feed": [("plan", [], "TODO: pick the topic for this unit from the brief (`app.py plan` gives the brief and its `unit_id`)."),
             ("research", ["web"], "TODO: gather material from the sources."),
             ("write", [], "TODO: write the unit at the size and depth in the brief."),
             ("check", [], "TODO: run the checks; fix what fails."),
             ("render", [], "TODO: render the unit into its final format with kit.py (`kit.py formats` lists them)."),
             ("deliver", [], "TODO: hand it over, log it (`app.py log UNIT_ID --title TEXT`), ask for a 1-5 rating later.")],
    "coach": [("intake", [], "TODO: turn the person's material into cards (`app.py card add --front A --back B`)."),
              ("plan", [], "TODO: get today's due and new cards (`app.py plan`)."),
              ("session", [], "TODO: run the session one item at a time; grade each (`app.py grade CARD_ID again|hard|good|easy`)."),
              ("wrap", [], "TODO: summarise, log the session (`app.py log UNIT_ID --title TEXT`), name tomorrow's load.")],
    "studio": [("intake", ["files"], "TODO: open a job for the files (`app.py job new --input FILE [FILE ...]`)."),
               ("make", [], "TODO: do the work on the files."),
               ("check", [], "TODO: run the checks; fix what fails."),
               ("deliver", [], "TODO: hand over the outputs and close the job (`app.py job done JOB_ID --output FILE [FILE ...]`).")],
    "ledger": [("capture", [], "TODO: record each entry as the person reports it (`app.py add --kind K --value N --unit U --note TEXT --at YYYY-MM-DD`)."),
               ("review", [], "TODO: when a review is due (`app.py plan`), compute it (`app.py review` gives the window, the numbers, the entries and a `unit_id`)."),
               ("write", [], "TODO: write the review from those numbers and entries only: what changed, why, one thing to do next."),
               ("deliver", [], "TODO: hand it over and log it (`app.py log UNIT_ID --title TEXT`).")],
    "guide": [("clarify", [], "TODO: restate the question and the constraints that decide it."),
              ("research", ["web"], "TODO: gather options and evidence from the sources."),
              ("write", [], "TODO: write the answer in the unit's format."),
              ("check", [], "TODO: run the checks; fix what fails."),
              ("deliver", [], "TODO: hand it over, log it (`app.py log UNIT_ID --title TEXT`), ask for a rating later.")],
}

SKELETON_STAGES_ZH = {
    "feed": ["TODO：按任务单为这一期选题（`app.py plan` 给出任务单和它的 `unit_id`）。",
             "TODO：从信息源里收集材料。",
             "TODO：按任务单要求的篇幅和深度写出这一期。",
             "TODO：逐条跑检查，不过的改掉。",
             "TODO：用 kit.py 渲染成最终格式（`kit.py formats` 列出能做的格式）。",
             "TODO：交付，记一笔（`app.py log UNIT_ID --title 标题`），过后请对方打 1-5 分。"],
    "coach": ["TODO：把对方给的材料变成卡片（`app.py card add --front 正面 --back 背面`）。",
              "TODO：取今天到期的和新的卡片（`app.py plan`）。",
              "TODO：一次一题地进行，每题记分（`app.py grade CARD_ID again|hard|good|easy`）。",
              "TODO：小结，记下这次练习（`app.py log UNIT_ID --title 标题`），说明明天的量。"],
    "studio": ["TODO：为这些文件开一个任务（`app.py job new --input 文件 [文件 ...]`）。",
               "TODO：对文件做处理。",
               "TODO：逐条跑检查，不过的改掉。",
               "TODO：交付成品并关闭任务（`app.py job done JOB_ID --output 文件 [文件 ...]`）。"],
    "ledger": ["TODO：对方每报一条就记一条（`app.py add --kind 类别 --value 数值 --unit 单位 --note 文字 --at YYYY-MM-DD`）。",
               "TODO：到了回顾的时候（`app.py plan`）就计算（`app.py review` 给出时间窗、数字、条目和 `unit_id`）。",
               "TODO：只根据这些数字和条目写回顾：变了什么、为什么、下一步做哪一件事。",
               "TODO：交付并记一笔（`app.py log UNIT_ID --title 标题`）。"],
    "guide": ["TODO：复述问题，以及决定答案的那些限制条件。",
              "TODO：从信息源里收集选项和证据。",
              "TODO：按这一期的格式写出回答。",
              "TODO：逐条跑检查，不过的改掉。",
              "TODO：交付，记一笔（`app.py log UNIT_ID --title 标题`），过后请对方打分。"],
}


# Where the skeleton puts its one confirmation and its one send-back: (gated stage, from, to).
SKELETON_GATE_BACK = {
    "feed": ("plan", "check", "research"),
    "coach": ("intake", "session", "intake"),
    "studio": ("check", "check", "make"),
    "ledger": ("write", "review", "capture"),
    "guide": ("clarify", "check", "research"),
}


def cmd_new(args):
    if not SLUG.match(args.id):
        raise Fail("id: lowercase words joined by hyphens")
    one = getattr(args, "lang", None)        # one language: plain strings, half as much to write
    todo = "TODO" if one else {"en": "TODO", "zh": "TODO"}
    offline = {"en": "TODO: what to do offline (ask the person for the material, or say what could not be checked).",
               "zh": "TODO：不能联网时怎么办（请对方提供材料，或者说明哪些没法核对）。"}
    stages = []
    for (sid, needs, text), text_zh in zip(SKELETON_STAGES[args.loop], SKELETON_STAGES_ZH[args.loop]):
        do = {"en": text, "zh": text_zh, None: {"en": text, "zh": text_zh}}[one]
        stage = {"id": sid, "do": do, "needs": needs}
        if needs == ["web"]:
            stage["fallback"] = {"web": offline[one] if one else dict(offline)}
        stages.append(stage)
    gate_at, back_from, back_to = SKELETON_GATE_BACK[args.loop]
    for stage in stages:
        if stage["id"] == gate_at:
            ask = {"en": "TODO: what the person confirms here before the work goes on.",
                   "zh": "TODO：继续之前请对方确认什么。"}
            stage["gate"] = {"kind": "taste", "ask": ask[one] if one else ask}
        if stage["id"] == back_from:
            when = {"en": "TODO: what sends the work back to an earlier stage.",
                    "zh": "TODO：什么情况会把活退回前面的步骤。"}
            stage["back"] = {"to": back_to, "when": when[one] if one else when}
    bp = {
        "schema": 2, "id": args.id,
        "app": {"name": args.name, "name_local": None, "aliases": [], "region": args.region,
                "category": "TODO", **({} if one else {"usage": todo, "usage_source": "TODO"}),
                "connector": todo, "checked": "TODO"},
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
    if one:
        bp["lang"] = one
    text = json.dumps(bp, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        out = Path(args.out)
        if out.is_dir() or not out.suffix:        # a folder was named: the file goes inside it
            out = out / f"{args.id}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        result = {"ok": True, "out": str(out), "loop": LOOP_INFO[args.loop]["en"],
                  "next": f"Replace every TODO, then `anyapp.py validate {out}` and `anyapp.py scaffold {out} --out DIR`."}
        if (CATALOG / f"{args.id}.json").is_file():
            result["note"] = (f"The catalog already has a blueprint with the id `{args.id}`. "
                              f"`anyapp.py scaffold {args.id} --out DIR` uses it as it is.")
        emit(result)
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
    out = {"id": bp["id"], "runnable": not required, "missing_required": required,
           "full_quality": not required and all(s["ok"] for s in stages), "stages": stages, "caps": caps}
    if bp["rhythm"]["trigger"] == "schedule" and not caps.get("schedule"):
        # Not a lower-grade result, so full_quality is untouched; but the person must hear it.
        when = t(bp["rhythm"].get("default"), args.lang)
        out["rhythm"] = {"degraded": True, "say": (
            f"这台机器上没有定时能力，所以不会自动按「{when}」运行；你叫我的时候我就做。" if args.lang == "zh" else
            f"Nothing here can run on a schedule, so this will not run by itself ({when}); it runs when you ask.")}
        out["needs_telling"] = True
    emit(out)


RECIPES = {
    "feed": {
        "en": """1. `python3 scripts/app.py today` shows whether a unit is due and what is already made today.
2. `python3 scripts/app.py plan` returns one brief per unit: topic, why it was picked, size, depth, titles to avoid repeating, and each stage with fallbacks already resolved for this machine. Call it once per run. Calling it again is safe: it returns the same units until they are logged. `plan --show` re-reads the plan, `plan --more 1` adds a unit, `drop UNIT_ID` removes one that will not be made.
3. Read `recent_notes` in each brief and act on every note. They are the person's own words about earlier units.
4. Work through the stages below for each brief. Do not skip `check`.
5. `python3 scripts/app.py log UNIT_ID --title "..." --file PATH --summary "..."` records what was delivered. Repeat `--file` for every file handed over.
6. Once the person has used it, ask for a rating from 1 to 5 and any words: `python3 scripts/app.py rate last 4 --note "too long"`. The next plan uses it. `today` lists a unit under `next` for rating from the day after it was delivered.

A request such as "do one on X next" goes to `python3 scripts/app.py queue add "X"`. Queued requests are served before anything the agent picks. "Do one on X now" is `python3 scripts/app.py plan --ask "X"`: it returns a brief for X in the same call, and `asked` is its `unit_id`.""",
        "zh": """1. `python3 scripts/app.py today`：看今天是否该出新的一份，以及今天已经做了什么。
2. `python3 scripts/app.py plan`：每一份给一张任务单，里面有主题、选它的理由、长度、深度、不要重复的旧标题，以及在这台机器上已经换好替代做法的各个步骤。每次运行调用一次；重复调用是安全的，没记录交付之前返回的还是同一批。`plan --show` 重看任务单，`plan --more 1` 加一份，`drop UNIT_ID` 去掉不做的那份。
3. 读每张任务单里的 `recent_notes`，逐条照做。那是用户对前几份的原话。
4. 按下面的步骤把每张任务单做完，不要跳过 `check`。
5. `python3 scripts/app.py log UNIT_ID --title "..." --file PATH --summary "..."`：记录交付了什么。交付了几个文件，就写几次 `--file`。
6. 等用户用过之后，请用户打 1 到 5 分，并随口说两句：`python3 scripts/app.py rate last 4 --note "太长"`。下一次的任务单会用上。`today` 从交付的第二天起才把这一期列进 `next` 里提醒打分。

用户说「下一期讲 X」这类话时，用 `python3 scripts/app.py queue add "X"` 排进队列；队列里的请求排在智能体自己选的主题之前。用户说「现在就讲 X」时，用 `python3 scripts/app.py plan --ask "X"`：这一次调用就给出 X 的任务单，结果里的 `asked` 是它的 `unit_id`。""",
    },
    "coach": {
        "en": """1. New material from the person becomes cards: `python3 scripts/app.py card add --front "..." --back "..." --example "..." --tag T --source S`, or `card import FILE --max-words 25` for many; it lists repeats, rows missing a side and backs longer than the limit, so fix those. Add `--unverified` to a card you could not check against a source.
2. `python3 scripts/app.py plan` returns today's session: the cards that are due, the new cards that fit, the ones held back for later, and the streak. Calling it again is safe; `plan --show` re-reads it.
3. Read `recent_notes` in the brief and act on every note.
4. Run the session one card at a time. Show the front, wait for the answer, then show the back and say what was right or wrong.
5. Grade every card: `python3 scripts/app.py grade CARD_ID again|hard|good|easy`. A missed card comes back tomorrow; a known one moves out to 2, 4, 7, 15, then 30 days.
6. `python3 scripts/app.py log UNIT_ID --title "..." --summary "..."` closes the session. Say what is due tomorrow, then ask for a 1-5 rating: `python3 scripts/app.py rate last 4 --note "..."`.""",
        "zh": """1. 用户给的新材料先做成卡片：`python3 scripts/app.py card add --front "..." --back "..." --example "..." --tag T --source S`，数量多就用 `card import FILE --max-words 25`，它会列出重复的卡、缺一面的行和背面超长的卡，把这些改好。没法对照来源核实的卡片加上 `--unverified`。
2. `python3 scripts/app.py plan`：给出今天这一节，包括到期要复习的卡、放得下的新卡、先压后的卡，以及连续天数。重复调用是安全的，`plan --show` 可以重看。
3. 读任务单里的 `recent_notes`，逐条照做。
4. 一张一张来：先出正面，等用户回答，再给背面，并说清哪里对、哪里错。
5. 每张卡都要评级：`python3 scripts/app.py grade CARD_ID again|hard|good|easy`。没记住的明天再来；记住的依次隔 2、4、7、15、30 天再出现。
6. `python3 scripts/app.py log UNIT_ID --title "..." --summary "..."`：结束这一节。告诉用户明天有多少要复习，再请用户打 1 到 5 分：`python3 scripts/app.py rate last 4 --note "..."`。""",
    },
    "studio": {
        "en": """1. `python3 scripts/app.py job new --input FILE...` opens a job, copies nothing, and records a checksum of every input.
2. Work through the stages below on the job's files. Never change an input file; write outputs next to the job, or where the person said.
3. `python3 scripts/app.py job done JOB_ID --output FILE...` closes the job and records the outputs.
4. `python3 scripts/app.py log JOB_ID --title "..." --file PATH` adds it to the history (repeat `--file` for every output), then ask for a 1-5 rating: `python3 scripts/app.py rate last 5 --note "..."`. Notes come back as `recent_notes` on the next job.
5. `python3 scripts/app.py job list --open` shows anything left unfinished.""",
        "zh": """1. `python3 scripts/app.py job new --input FILE...`：开一单。不复制文件，只给每个输入文件记一个校验值。
2. 按下面的步骤处理这一单的文件。绝不改动输入文件；成品写在这一单旁边，或者用户指定的位置。
3. `python3 scripts/app.py job done JOB_ID --output FILE...`：结单，并记下成品。
4. `python3 scripts/app.py log JOB_ID --title "..." --file PATH`：记进历史（有几个成品就写几次 `--file`），再请用户打 1 到 5 分：`python3 scripts/app.py rate last 5 --note "..."`。用户说的话会作为 `recent_notes` 出现在下一单里。
5. `python3 scripts/app.py job list --open`：看还有哪些单子没做完。""",
    },
    "ledger": {
        "en": """1. When the person reports something, record it: `python3 scripts/app.py add --kind K --value V --unit U --note "..." --at YYYY-MM-DD` (`--at` only when it did not happen today; ask for the date if you cannot tell). A second measure of the same entry goes in `--also UNIT=VALUE`. For a record that is words and not a number, such as a note or an idea, use `--value 1 --unit note` and put the words in `--note`. For an export file (CSV), run `python3 scripts/app.py import FILE.csv --dry-run` first: it reads every row, leaves out rows already in the ledger and shows sums that must balance; run it again without `--dry-run` to add them.
2. `python3 scripts/app.py plan` says whether a review is due and for which window. If the person simply asks for a review, skip this and go to step 3.
3. `python3 scripts/app.py review` returns the window, its `unit_id`, the numbers (totals by kind and by unit, change against the period before, progress against goals) and `list`, the entries themselves with their notes. The first review ends today when there are entries newer than the last complete week, and a later one starts the day after the last one ended, so nothing is left out or counted twice; `window_note` says when that makes the window shorter than usual. `--period week|month|year` picks another window and `--end YYYY-MM-DD` a fixed one.
4. Write the review from those numbers and entries only. Work through the stages below.
5. `python3 scripts/app.py log UNIT_ID --title "..." --file PATH` records it, with the `unit_id` from step 3. Ask for a 1-5 rating: `python3 scripts/app.py rate last 4 --note "..."`.""",
        "zh": """1. 用户报了一条，就记一条：`python3 scripts/app.py add --kind K --value V --unit U --note "..." --at YYYY-MM-DD`（不是今天发生的才写 `--at`；看不出日期就问一句）。同一条里的第二个数字写在 `--also UNIT=VALUE`。记的是一句话而不是数字（比如一条笔记、一个想法）时，写 `--value 1 --unit 条`，把原话放进 `--note`。如果是导出文件（CSV），先运行 `python3 scripts/app.py import FILE.csv --dry-run`：它读每一行，跳过账本里已有的，并给出必须对得上的合计；核对后去掉 `--dry-run` 再运行一次，才会记进去。
2. `python3 scripts/app.py plan`：告诉你是否该出回顾了，以及回顾的是哪一段时间。用户只是想要一份回顾时，跳过这一步，直接做第 3 步。
3. `python3 scripts/app.py review`：给出这次回顾的时间范围、它的 `unit_id`、数字（按类别和按单位的合计、和上一期相比的变化、目标完成了多少），以及 `list`，也就是这段时间里的每一条记录和备注原文。第一次回顾时，如果有比上一个完整周更新的记录，范围会算到今天；之后每次从上次回顾结束的后一天算起，所以不会漏掉也不会重复，范围因此变短时 `window_note` 会说明。`--period week|month|year` 可以换时间段，`--end YYYY-MM-DD` 可以固定结束日。
4. 回顾只能根据这些数字和记录来写。按下面的步骤做完。
5. `python3 scripts/app.py log UNIT_ID --title "..." --file PATH`：记录这份回顾，`UNIT_ID` 用第 3 步给的 `unit_id`。请用户打 1 到 5 分：`python3 scripts/app.py rate last 4 --note "..."`。""",
    },
    "guide": {
        "en": """1. Restate the question in one sentence with the constraints that decide it. Ask only for a constraint that would change the answer.
2. `python3 scripts/app.py plan --ask "THE QUESTION"` returns a brief for this question: `asked` is its `unit_id`, and the brief carries the question as `request` with the size, the depth, and each stage with fallbacks resolved for this machine. Calling it again with the same question is safe; `plan --show` re-reads the plan, `drop UNIT_ID` removes a unit that will not be made.
3. Read `recent_notes` in the brief and act on every note.
4. Work through the stages below. Do not skip `check`.
5. `python3 scripts/app.py log UNIT_ID --title "..." --file PATH --summary "..."` records the answer so a later question can build on it. Repeat `--file` for every file handed over.
6. Ask for a 1-5 rating: `python3 scripts/app.py rate last 4 --note "..."`.""",
        "zh": """1. 用一句话复述问题，并带上决定答案的限制条件。只追问会改变答案的条件。
2. `python3 scripts/app.py plan --ask "问题原话"`：给出这个问题的任务单。结果里的 `asked` 是它的 `unit_id`；任务单用 `request` 带着问题，还有长度、深度，以及在这台机器上已经换好替代做法的各个步骤。同一个问题重复调用是安全的；`plan --show` 重看，`drop UNIT_ID` 去掉不做的那份。
3. 读任务单里的 `recent_notes`，逐条照做。
4. 按下面的步骤做完，不要跳过 `check`。
5. `python3 scripts/app.py log UNIT_ID --title "..." --file PATH --summary "..."`：记录这份答案，以后的问题可以接着它往下做。交付了几个文件，就写几次 `--file`。
6. 请用户打 1 到 5 分：`python3 scripts/app.py rate last 4 --note "..."`。""",
    },
}

# Profile keys worth naming in "First run", per loop. `app.py keys` lists all of them.
FIRST_KEYS = {
    "feed": ("language", "size", "per_day", "hosts", "style", "rhythm"),
    "guide": ("language", "size", "style"),
    "coach": ("language", "new_per_day", "size", "style", "rhythm"),
    "ledger": ("language", "review_period", "goals", "rhythm"),
    "studio": ("language", "style"),
}
KIT_LINES = {
    "tts": ("speech from a script; lines are read exactly as written, `[pause 8]` is silence",
            "把稿子读成语音；每一行原样朗读，`[pause 8]` 表示静音 8 秒"),
    "page": ("one self-contained HTML page: headings, lists, tables, photos, flip cards, checklist, audio player",
             "一个自带样式的 HTML 页面：标题、列表、表格、照片、翻面卡、清单、音频播放器"),
    "deck": ("an Anki import file plus a printable sheet", "Anki 导入文件，外加一张可打印的对照表"),
    "ics": ("calendar events with repeats and reminders", "带重复和提醒的日历事件"),
    "cards": ("swipeable card images (PNG)", "可以左右滑的图片卡（PNG）"),
    "video": ("a slideshow video from images and a voice track", "用图片和配音合成的幻灯片视频"),
    "cut": ("a rough cut: checks a cut list against the clips and joins the shots into one video",
            "粗剪：对照素材检查剪辑表，再把镜头拼成一条视频"),
    "feed": ("a podcast feed (RSS) for a folder of episodes", "给一个节目文件夹生成播客订阅源（RSS）"),
    "photos": ("photos in the order they were taken, grouped by day, with soft and look-alike shots marked",
               "把照片按拍摄时间排好、按天分组，并标出偏糊的和几乎一样的"),
    "timecheck": ("a check: a watch plan's cuts and timestamps against the transcript",
                  "一项检查：把观看计划里的片段和时间戳跟字幕对一遍"),
    "shopping": ("one shopping list from several recipes, the same ingredient added up",
                 "把几道菜的用料合成一张购物清单，同一样食材的用量加在一起"),
    "costs": ("a check: each price times its count, the total and the share per person against the budget, and a cost card",
              "核对费用：每个价格乘数量、合计、每人分摊和预算对比，并写出费用卡"),
    "paper": ("a check that also writes: each story's sources and report times, old stories, repeats and "
              "single sources, and the paper as Markdown",
              "一项检查，顺带写稿：每条的来源和报道时间、过期的、重复的、单一来源的，并写出 Markdown 版的早报"),
    "roundtable": ("a check that also writes: three or four positions with holders, evidence, opened sources and "
                   "weakest points, each dispute marked fact, forecast or values, and the answer as Markdown",
                   "一项检查，顺带写稿：三四种立场各有主张者、证据、打开过的来源和最弱一环，每处分歧标明争的是事实、预测还是价值，并写出 Markdown 版的回答"),
    "weather": ("a check: each decision point's forecast hours, clothes and rain gear by the person's thresholds, "
                "go or reconsider for plans, warnings first, and a first brief",
                "一项检查：按每个时间点取预报，按用户的标准定穿衣和雨具，计划照常还是再想想，预警放最前，并写出简报初稿"),
    "pdf": ("page images joined into one PDF", "把一页页图片合成一个 PDF"),
    "compare": ("a check: the numbers, length and agreed terms of an edit or a translation against its source",
                "一项检查：把改稿或译文和原文对一遍数字、长度和约定的术语"),
    "caps": ("what this machine can do", "这台机器能做什么"),
}
UNIT_ZH = {"minutes": "分钟", "seconds": "秒", "words": "词", "pages": "页", "cards": "张卡", "documents": "份文件",
           "photos": "张照片", "questions": "道题", "sessions": "节", "CV pages": "页简历", "decisions": "个决定",
           "picks": "个推荐", "stories": "条新闻", "dinners": "顿晚饭"}
FORMAT_KIT = {"audio": ("tts",), "page": ("page",), "deck": ("deck",), "cards": ("cards",), "video": ("video",),
              "calendar": ("ics",)}


def kit_commands(bp):
    """The kit commands this blueprint's stages use, in the order they first appear."""
    blob = json.dumps(bp["stages"], ensure_ascii=False)
    found = [m for m in re.findall(r"kit\.py ([a-z]+)", blob) if m in KIT_LINES and m != "caps"]
    found += list(FORMAT_KIT.get(bp["unit"]["format"], ()))
    if (bp.get("rhythm") or {}).get("trigger") == "schedule":
        found.append("ics")                  # the reminder to hand over when the host cannot schedule
    return list(dict.fromkeys(found))


def skill_md(bp, lang, name):
    zh = lang == "zh"
    loop = bp["loop"]

    def say(en, zh_text):
        return zh_text if zh else en

    app = bp["app"]
    label = app.get("name_local") if zh and app.get("name_local") else app["name"]
    unit = t(bp["unit"]["name"], lang)
    behavior = t(bp["behavior"], lang).rstrip("。.")
    ask = t(bp["example"]["ask"], lang)
    if zh:
        desc = (f"{behavior}。把人们用{label}做的那件事，为一个人重做一遍：由智能体来做，并根据反馈越做越准；"
                f"不打开、也不操作这个 App。适用于用户提出类似这样的请求：{ask}")
    else:
        desc = (f"{behavior}. A personal rebuild of what people use {app['name']} for: the agent makes it for one "
                f"person and learns from their feedback; it never opens or automates the app. "
                f"Use when the user asks for something like: {ask}")
    desc = desc.replace("<", "").replace(">", "").replace('"', "'").replace("\\", "/")[:1000]
    size = dict(bp["unit"]["size"])
    if zh:
        size["unit"] = UNIT_ZH.get(size["unit"], size["unit"])
    closed = t(bp["behavior"], lang).rstrip()
    if not closed.endswith(("。", ".", "！", "!", "？", "?")):
        closed += say(".", "。")
    own = [k for k in ((bp.get("state") or {}).get("profile") or {}) if k not in FIRST_KEYS[loop]]
    keys = ("`、`" if zh else "`, `").join(list(FIRST_KEYS[loop]) + own)
    out = ["---", f"name: {name}", f'description: "{desc}"', "---", "", f"# {label} → {unit}", "",
           closed, "",
           say(f"This skill rebuilds the loop behind {app['name']} for one person. It does not open, scrape or "
               f"automate the app, and it does not use the app's content. Talk to the person in their own language.",
               f"这个技能把{label}背后的那套循环为一个人重建出来。它不打开、不抓取、不操作这个 App，也不使用 App 里的内容。"
               f"用用户自己的语言和用户说话。"),
           "", say("## First run", "## 第一次运行"), "",
           say("1. Run every command from this skill's own folder. `python3 scripts/app.py init` creates the state "
               "folder and prints its path as `home`. Then run `python3 scripts/kit.py caps --have "
               "WHAT_THIS_HOST_HAS --save STATE_FOLDER`, with that path in place of STATE_FOLDER, to record what "
               "this machine can do. After `--have`, list only what you, the agent, really have, from: `web` "
               "(search and fetch), `browser`, `vision`, `schedule`, `message`. Leave `--have` out if you have none. "
               "Speech, ffmpeg, image drawing and OCR are probed for you.",
               "1. 所有命令都在这个技能自己的文件夹里运行。`python3 scripts/app.py init`：建立状态文件夹，并把路径作为 `home` "
               "打印出来。接着运行 `python3 scripts/kit.py caps --have WHAT_THIS_HOST_HAS --save STATE_FOLDER`"
               "（把 STATE_FOLDER 换成刚才那个路径），记下这台机器能做什么。"
               "`--have` 后面只写你这个智能体确实具备的能力，从这几个里选：`web`（搜索和抓取网页）、`browser`、`vision`、"
               "`schedule`、`message`；一个都没有就不写 `--have`。语音、ffmpeg、画图和 OCR 会自动探测。"),
           say('2. Ask these once, in one message, and accept "you choose":',
               "2. 下面这些问题只问一次，放在同一条消息里；用户说「你定」也可以：")]
    out += [f"   - {q}" for q in t(bp["ask_once"], lang)]
    if loop in ("feed", "guide"):
        out.append(say(
            f"3. Store each answer where the engine reads it. A subject or topic: `python3 scripts/app.py interest NAME "
            f"WEIGHT` (1 a main topic, 0.3 now and then, -1 never). Everything else: `python3 scripts/app.py profile "
            f"--set key=value`. The keys that matter here are `{keys}`; `python3 scripts/app.py keys` lists all of "
            f"them with examples. " + (f"A total such as \"{size['default'] * 2} {size['unit']} each morning\" is "
            f"`size` times `per_day`: `size={size['default']}` and `per_day=2`. " if loop == "feed" else "") +
            f"A wish that fits no key goes into `style` in the person's own words.",
            f"3. 把每个回答存到引擎会读的地方。学科或主题：`python3 scripts/app.py interest NAME WEIGHT`（1 是主打，0.3 "
            f"是偶尔出现，-1 是永远不要）。其余的用 `python3 scripts/app.py profile --set key=value`。这里用得上的键是 "
            f"`{keys}`；`python3 scripts/app.py keys` 会列出全部的键和例子。" + (f"「每天早上一共 {size['default'] * 2} "
            f"{size['unit']}」这样的总量等于 `size` 乘以 `per_day`，也就是 `size={size['default']}`、`per_day=2`。"
            if loop == "feed" else "") + f"哪个键都装不下的要求，用用户的原话写进 `style`。"))
    elif loop == "studio":
        out.append(say(
            f"3. Store the answers: `python3 scripts/app.py profile --set key=value`. The keys that matter here are "
            f"`{keys}`; `python3 scripts/app.py keys` lists all of them. Write how the person wants things named, "
            f"filed and laid out into `style`, in their own words. What the person says about where and how to file "
            f"wins over the wording of the stages below.",
            f"3. 把回答存起来：`python3 scripts/app.py profile --set key=value`。这里用得上的键是 `{keys}`；"
            f"`python3 scripts/app.py keys` 会列出全部的键。用户希望怎么命名、放在哪里、排成什么样，用用户的原话写进 "
            f"`style`。用户说的存放位置和整理方式，优先于下面步骤里的写法。"))
    else:
        out.append(say(
            f"3. Store the answers: `python3 scripts/app.py profile --set key=value`. The keys that matter here are "
            f"`{keys}`; `python3 scripts/app.py keys` lists all of them with examples. A wish that fits no key goes "
            f"into `style` in the person's own words.",
            f"3. 把回答存起来：`python3 scripts/app.py profile --set key=value`。这里用得上的键是 `{keys}`；"
            f"`python3 scripts/app.py keys` 会列出全部的键和例子。哪个键都装不下的要求，用用户的原话写进 `style`。"))
    scheduled = bp["rhythm"]["trigger"] == "schedule"
    out += [say(f"4. Deliver the first {unit} in the same turn. Setup is not the result. Hand it over in one message: "
                f"what the last stage below says to send, then one sentence on anything this machine could not do "
                f"(a `degraded` stage, no schedule), then {'when the next one comes' if scheduled else 'how to ask for the next one'}. "
                f"Do not send setup notes separately.",
                f"4. 在同一轮里交付第一份成品（{unit}）。设置本身不算结果。交付只发一条消息：先是下面最后一个步骤要求发的内容，"
                f"再用一句话说明这台机器做不到的地方（某一步降级了、不能定时），最后说{'下一份什么时候来' if scheduled else '下次想要时怎么叫你'}。不要另发一条讲设置过程。"), "",
            say("## Every run", "## 每次运行"), "", RECIPES[loop][lang], ""]
    native = bp.get("native")
    if native:
        out += [say(f"The engine is tuned after {t(native['name'], 'en')}: {t(native['does'], 'en')} "
                    f"Here: {t(native['here'], 'en')} These settings are the defaults in the brief's `rank`; "
                    f"the person's own `rank` settings in the profile win.",
                    f"排序方式参照{t(native['name'], 'zh')}：{t(native['does'], 'zh')}这里的做法：{t(native['here'], 'zh')}"
                    f"这些设置是任务单里 `rank` 的默认值；用户档案里自己的 `rank` 设置优先。"), ""]
    out += [say("## Stages", "## 步骤"), ""]
    for n, stage in enumerate(bp["stages"], 1):
        needs = ", ".join(f"`{c}`" for c in stage.get("needs") or [])
        head = f"{n}. **{stage['id']}**"
        if needs:
            head += say(f" (needs {needs})", f"（需要 {needs}）")
        out.append(head + say(": ", "：") + t(stage["do"], lang))
        for line in stage_shape(bp["stages"], n - 1, lang):
            out.append("   - " + line + ("。" if lang == "zh" else "."))
        for cap, text in (stage.get("fallback") or {}).items():
            out.append(say(f"   - Without `{cap}`: ", f"   - 没有 `{cap}` 时：") + t(text, lang))
        if stage.get("gate"):
            g = stage["gate"]
            if g["kind"] == "consent":
                out.append(say(f"   - **Ask first, every time:** {t(g['ask'], lang)}. Wait for a yes, then "
                               f"`python3 scripts/app.py gate {stage['id']} ok`.",
                               f"   - **每次都先问：**{t(g['ask'], lang)}。等用户同意，再运行 "
                               f"`python3 scripts/app.py gate {stage['id']} ok`。"))
            else:
                out.append(say(f"   - **Show the person and let them confirm:** {t(g['ask'], lang)}. Record the answer "
                               f"with `python3 scripts/app.py gate {stage['id']} ok|edit|no --note \"...\"`. "
                               f"When the brief's `gates` says `ask: false`, go on without asking, but say in the "
                               f"delivery what you chose here; if they correct it afterwards, run "
                               f"`python3 scripts/app.py gate {stage['id']} missed --note \"...\"`.",
                               f"   - **给用户看，请用户确认：**{t(g['ask'], lang)}。把回答记下来："
                               f"`python3 scripts/app.py gate {stage['id']} ok|edit|no --note \"...\"`。"
                               f"任务单里 `gates` 写着 `ask: false` 时可以不停下来问，但交付时要说明这一步你是怎么选的；"
                               f"对方事后纠正，就运行 `python3 scripts/app.py gate {stage['id']} missed --note \"...\"`。"))
        for b in stage_backs(stage):
            out.append(say(f"   - **Go back to `{b['to']}`** when: {t(b['when'], lang)}. Redo from there and record it with "
                           f"`python3 scripts/app.py back {stage['id']} {b['to']} --reason \"...\"`.",
                           f"   - **退回 `{b['to']}`**：{t(b['when'], lang)}。从那一步重做，并记下来："
                           f"`python3 scripts/app.py back {stage['id']} {b['to']} --reason \"...\"`。"))
    commands = kit_commands(bp)
    if commands:
        out += ["", say("## Renderers", "## 渲染工具"), ""]
        out += [f"- `python3 scripts/kit.py {c}`" + say(": ", "：") + KIT_LINES[c][1 if zh else 0] for c in commands]
        out += ["", say("`python3 scripts/kit.py formats COMMAND` prints a complete input example and the main options. "
                        "Every result is JSON; `out` is the file that was written and `degraded` means a lower-grade "
                        "fallback was used.",
                        "`python3 scripts/kit.py formats COMMAND` 会打印一份完整的输入示例和主要选项。每个命令的结果都是 "
                        "JSON：`out` 是写出的文件，`degraded` 表示用了降级的替代做法。")]
        if "tts" in commands:
            out.append(say(
                "Before a long recording, run `python3 scripts/kit.py tts --in SCRIPT --out FILE --sample` once: it "
                "voices the opening and reports this engine's `chars_per_minute`. Size the script to that pace. "
                "`backend` in the result names the voice engine that was used.",
                "录长音频之前，先运行一次 `python3 scripts/kit.py tts --in SCRIPT --out FILE --sample`：它只读开头一小段，"
                "并报告这个语音引擎的 `chars_per_minute`，稿子的字数就按这个语速来定。结果里的 `backend` 是实际使用的语音引擎。"))
    out += ["", say("## The unit", "## 一份成品"), ""]
    base = say(f"One {unit}, format `{bp['unit']['format']}`, {size['default']} {size['unit']} by default "
               f"(never under {size['min']} or over {size['max']}).",
               f"成品是{unit}，格式是 `{bp['unit']['format']}`，默认 {size['default']} {size['unit']}"
               f"（不少于 {size['min']}，不超过 {size['max']}）。")
    if loop in ("feed", "guide", "coach"):
        base += say(f" The brief from `plan` carries the size for this person; follow the brief. If the person asks "
                    f"for a size outside that range for one try, use `python3 scripts/app.py plan --size N` for that "
                    f"run and leave the profile at the normal size.",
                    f"`plan` 给的任务单里有适合这位用户的长度，照任务单做。用户想试一次超出这个范围的长度时，那一次用 "
                    f"`python3 scripts/app.py plan --size N`，设置里仍保留平时的长度。")
    out += [base, "", say("## Sources", "## 素材来源"), ""]
    out += [f"- {s}" for s in t(bp["sources"], lang)]
    out += ["", say("## Checks before delivery", "## 交付前检查"), ""]
    out += [f"- {c}" for c in t(bp["checks"], lang)]
    tunes = say(", ", "、").join(t(bp["feedback"]["tunes"], lang))
    signal = t(bp["feedback"]["signal"], lang).rstrip()
    out += ["", say("If a check fails, fix it and check again. If it still fails, deliver nothing and say what is missing.",
                    "有一项没通过就改，改完再查。还是不过就不要交付，并告诉用户缺了什么。"),
            "", say("## How it learns", "## 怎么越用越准"), "",
            say(f"{signal} This tunes: {tunes}.", f"{signal}{'' if signal.endswith(('。', '！', '？')) else '。'}据此调整：{tunes}。"),
            (say("Ask for the rating when a stage above says to. Words such as \"too long\" or \"too hard\" change the "
                 "size and depth by themselves; every other note comes back in `recent_notes` and is yours to act on."
                 + (" Depth moves for the rated unit's topic only, and each brief carries the depth for its topic."
                    if loop in ("feed", "guide") else ""),
                 "上面的步骤说什么时候请用户评价，就什么时候问。「太长」「太难」这类话会自动调整长度和深度；其他的话会出现在 "
                 "`recent_notes` 里，由你来落实。"
                 + ("深浅只调整被评价那一份所属的主题，每份任务单带的是它那个主题的深浅。" if loop in ("feed", "guide") else ""))
            if loop in ("feed", "guide", "coach") else
             say("Ask for the rating when a stage above says to. Whatever the person says comes back in `recent_notes` "
                 "next time and is yours to act on.",
                 "上面的步骤说什么时候请用户评价，就什么时候问。用户说的话下次会出现在 `recent_notes` 里，由你来落实。")),
            "", say("## Engine", "## 引擎"), ""]
    engine = runtime().describe_engine(loop, lang)
    out += [say(f"**{engine['name']}.** The same method as {engine['from']}, cut down to one person:",
                f"**{engine['name']}。** 和{engine['from']}是同一种方法，只是缩小到一个人：")]
    out += [f"- {step['text']}" for step in engine["steps"]]
    out += ["", say(f"It learns from: {engine['learns']}", f"学习来源：{engine['learns']}"), "", ENGINE_USE[loop][lang], "",
            say("`python3 scripts/app.py engine` shows what it has learned; `python3 scripts/app.py graph --format mermaid` "
                "draws this whole loop as a graph, from inputs to the person and back.",
                "`python3 scripts/app.py engine` 显示它学到了什么；`python3 scripts/app.py graph --format mermaid` "
                "把整个循环画成一张图，从输入到用户，再绕回来。"),
            "", say("## Rhythm", "## 节奏"), ""]
    rhythm = bp["rhythm"]
    if rhythm["trigger"] == "schedule":
        when = t(rhythm.get("default"), lang)
        out.append(say(
            f"Default: {when}. If the host can schedule, set it up once and tell the person how to stop it. If it "
            f"cannot, say so in one sentence and run when asked; `python3 scripts/app.py today` says whether "
            f"something is due.",
            f"默认：{when}。宿主能定时的话，设置一次，并告诉用户怎么停掉。不能定时就用一句话说明，改成用户叫的时候再做；"
            f"`python3 scripts/app.py today` 会说现在有没有到期的。"))
    else:
        out.append(say("Runs when the person asks. Nothing is scheduled.", "用户叫的时候才运行，不设定时。"))
    out += ["", say("## What stays in the app", "## 留在原 App 里的"), "", t(bp["stays_in_app"], lang), "",
            say("## Rules", "## 规则"), ""]
    home = "`~/.anyapp/" + bp["id"] + "/`"
    out += [say("- Never sign in to, scrape or automate the app, and never copy its paid or licensed content.",
                "- 绝不登录、抓取或自动操作这个 App，也不复制它的付费内容和版权内容。"),
            say("- Work only from public sources and from what the person gives you. Name sources for facts.",
                "- 只用公开资料和用户给的材料。事实要写明出处。"),
            say(f"- State lives in {home} (or `$ANYAPP_HOME`). `python3 scripts/app.py export` shows all of it; "
                f"`reset --yes` deletes it. Tell the person where it is the first time.",
                f"- 状态存在 {home}（或 `$ANYAPP_HOME`）。`python3 scripts/app.py export` 可以看到全部内容，`reset --yes` "
                f"会删掉它。第一次运行时告诉用户它在哪里。"),
            say("- If a tool is missing, use the fallback written on the stage and say what was different. Never fail silently.",
                "- 缺工具时，用步骤里写好的替代做法，并说明哪里不一样。不要悄悄失败。"),
            say("- Read `lessons` in the brief before the stages: each is a backtrack that keeps happening, so do more "
                "at the stage it names the first time.",
                "- 开始各步骤之前先读任务单里的 `lessons`：每一条都是反复发生的退回，在它点名的那一步一次做足。"),
            say("- A consent gate is asked every time, however often the person has said yes before.",
                "- 「每次都先问」的确认点，不管用户以前同意过多少次，每次都要问。"),
            say("- A taste gate stops asking once the person rarely changes what you propose there, and asks again "
                "after any change, any correction (`missed`) and every tenth run. Do not ask more than the brief says: "
                "a question they always wave through gets waved through unread.",
                "- 口味类确认点在用户很少改动之后会不再问；用户一改、事后纠正（`missed`）、或每到第十次，都会重新问。"
                "不要比任务单问得更多：每次都直接点通过的问题，用户最后会不看就点。")]
    if "tts" in commands:
        out.append(say(
            "- `kit.py tts` uses the first speech engine it finds. `edge-tts` sends the text to Microsoft's speech "
            "service; the others run on this machine. Say which one was used the first time, and set "
            "`ANYAPP_TTS_BACKENDS` if the person wants local only.",
            "- `kit.py tts` 会用找到的第一个语音引擎。`edge-tts` 会把文字发给微软的语音服务，其余的都在本机运行。"
            "第一次要告诉用户用的是哪一个；用户只想用本机引擎时，设置 `ANYAPP_TTS_BACKENDS`。"))
    out += [say("- `python3 scripts/app.py --help` and `python3 scripts/kit.py --help` list every command.",
                "- `python3 scripts/app.py --help` 和 `python3 scripts/kit.py --help` 会列出所有命令。"), ""]
    return "\n".join(out)


def cmd_graph(args):
    bp, _ = load(args.ref)
    engine = runtime()
    graph = engine.loop_graph(bp, args.lang)
    if args.format == "mermaid":
        sys.stdout.write(engine.graph_mermaid(graph))
    elif args.format == "dot":
        sys.stdout.write(engine.graph_dot(graph))
    else:
        emit(graph)


def cmd_scaffold(args):
    bp, _ = load(args.ref)
    errs = validate(bp)
    if errs:
        raise Fail("blueprint is not valid: " + "; ".join(errs[:5]))
    args.lang = args.lang or bp.get("lang") or "en"
    name = args.name or (bp["id"] if bp["id"].startswith("my-") else f"my-{bp['id']}")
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
    bp = {**bp, "lang": args.lang}                      # the engine's defaults follow the skill's language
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
    p.add_argument("--like", metavar="WHAT_IT_DOES", help="what the app is for, to find the nearest blueprint")
    p.set_defaults(fn=cmd_find)
    p = sub.add_parser("show"); p.add_argument("ref"); p.add_argument("--lang", choices=("en", "zh"), default="en")
    p.add_argument("--json", action="store_true"); p.set_defaults(fn=cmd_show)
    p = sub.add_parser("fit"); p.add_argument("--value", choices=sorted(FIT))
    p.add_argument("--values", action="store_true", help="list the values the gate knows")
    p.add_argument("--connector", choices=("yes", "no", "unknown"), default="unknown")
    p.add_argument("--can-connect", dest="can_connect", choices=("yes", "no", "unknown"), default="unknown",
                   help="whether this host can connect the official connector; `no` gives the companion road")
    p.add_argument("--lang", choices=("en", "zh"), default="en"); p.set_defaults(fn=cmd_fit)
    p = sub.add_parser("new"); p.add_argument("id"); p.add_argument("--name", required=True)
    p.add_argument("--loop", choices=LOOPS, required=True); p.add_argument("--region", choices=REGIONS, default="GLOBAL")
    p.add_argument("--out"); p.add_argument("--lang", choices=("en", "zh"),
                                            help="write the blueprint in one language (plain strings)")
    p.set_defaults(fn=cmd_new)
    p = sub.add_parser("validate"); p.add_argument("refs", nargs="*"); p.set_defaults(fn=cmd_validate)
    p = sub.add_parser("check"); p.add_argument("ref"); p.add_argument("--have", default="")
    p.add_argument("--lang", choices=("en", "zh"), default="en"); p.set_defaults(fn=cmd_check)
    p = sub.add_parser("graph", help="the blueprint as a graph with its feedback cycle and engine")
    p.add_argument("ref"); p.add_argument("--format", choices=("json", "mermaid", "dot"), default="json")
    p.add_argument("--lang", choices=("en", "zh"), default="en"); p.set_defaults(fn=cmd_graph)
    p = sub.add_parser("scaffold"); p.add_argument("ref"); p.add_argument("--out", required=True)
    p.add_argument("--lang", choices=("en", "zh"), help="default: the blueprint's own `lang`, else en")
    p.add_argument("--name")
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
