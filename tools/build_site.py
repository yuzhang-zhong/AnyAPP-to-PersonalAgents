#!/usr/bin/env python3
"""Draw every blueprint as a workflow and build the browsable site.

Reads skills/anyapp-to-personalagents/catalog/*.json and writes:

  docs/flows/<id>.svg, <id>.zh.svg      the full workflow for each app
  docs/cards/<id>.svg, <id>.zh.svg      a small card per app for the README gallery
  docs/overview.svg, overview.zh.svg    the hero: the five steps and all apps by loop
  docs/index.html, docs/zh/index.html   gallery with search and filters
  docs/apps/<id>.md, <id>.zh.md        one page per app, readable on GitHub
  docs/apps/<id>.html, docs/zh/apps/<id>.html   the same pages for the site
  docs/sitemap.xml, docs/robots.txt, docs/llms.txt, docs/llms-full.txt, docs/.nojekyll
  README.md, README.zh-CN.md            the gallery between the flows markers

Standard library only. Run from the repository root:

  python3 tools/build_site.py [--base-url URL] [--date YYYY-MM-DD]
"""
import argparse
import html
import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "skills" / "anyapp-to-personalagents" / "catalog"
DOCS = ROOT / "docs"
REPO = "https://github.com/yuzhang-zhong/AnyAPP-to-PersonalAgents"
BASE = "https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents"
FONT = ("Inter,-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Hiragino Sans GB',"
        "'Microsoft YaHei','Noto Sans CJK SC','WenQuanYi Zen Hei',Roboto,Helvetica,Arial,sans-serif")
LOOPS = {
    "feed": {"color": "#3451b2", "light": "#eef1fb", "en": "Feed", "zh": "信息流",
             "say": {"en": "something new, made for you, on a rhythm",
                     "zh": "按节奏为你做新内容"}},
    "coach": {"color": "#2f6f4f", "light": "#eef5f1", "en": "Coach", "zh": "教练",
              "say": {"en": "practice that remembers what you got wrong",
                      "zh": "记得你错在哪的练习"}},
    "studio": {"color": "#6e4bb5", "light": "#f3effa", "en": "Studio", "zh": "工作室",
               "say": {"en": "your own files turned into finished work",
                       "zh": "把你自己的文件做成成品"}},
    "ledger": {"color": "#a16207", "light": "#faf4e8", "en": "Ledger", "zh": "账本",
               "say": {"en": "your records, reviewed on a rhythm",
                       "zh": "你的记录，按期回顾"}},
    "guide": {"color": "#b4472a", "light": "#faefeb", "en": "Guide", "zh": "向导",
              "say": {"en": "a decision researched and argued for you",
                      "zh": "替你查清楚、讲明白的决定"}},
}
ORDER = ("feed", "coach", "studio", "ledger", "guide")
REGION = {"CN": {"en": "China", "zh": "中国"}, "US": {"en": "United States", "zh": "美国"},
          "GLOBAL": {"en": "Global", "zh": "全球"}}
STAGE_ZH = {
    "deliver": "交付", "check": "核对", "write": "写稿", "plan": "规划", "intake": "收材料",
    "verify": "查证", "research": "查资料", "wrap": "收尾", "render": "渲染", "voice": "配音",
    "cards": "做卡片", "session": "练一轮", "review": "回顾", "file": "归档", "capture": "记录",
    "script": "写脚本", "read": "读原文", "gather": "收集", "cut": "剪辑", "guidance": "写指导",
    "notes": "做笔记", "solve": "解题", "clarify": "问清楚", "outline": "列提纲", "export": "导出",
    "listen": "听", "index": "建索引", "speak": "朗读", "canon": "设定集", "record": "记一笔",
    "next": "下一步", "compare": "比较", "choose": "挑选", "caption": "配字幕", "page": "出页面",
    "video": "出视频", "terms": "术语表", "translate": "翻译", "edit": "修改", "learn": "学习",
    "syllabus": "列大纲", "mock": "模拟考", "log": "记录", "assemble": "汇总", "match": "匹配",
    "employer": "查公司", "forecast": "看预报", "decide": "给建议", "history": "读历史",
    "tonight": "今晚看啥", "candidates": "找候选", "adapt": "适配", "build": "搭建",
    "recurring": "找固定支出", "cancel-notes": "退订指引", "select": "筛选", "fetch": "取数据",
    "map": "画地图", "hints": "给提示", "explain": "讲解",
}
UI = {
    "say": {"en": "YOU SAY", "zh": "你说"}, "get": {"en": "YOU GET", "zh": "你得到"},
    "does": {"en": "HOW YOUR AGENT RUNS IT", "zh": "AGENT 怎么做"},
    "feedback": {"en": "IT LEARNS FROM", "zh": "它从哪里学"}, "tunes": {"en": "It tunes", "zh": "会调整"},
    "rhythm": {"en": "Rhythm", "zh": "节奏"}, "unit": {"en": "One unit", "zh": "一份产出"},
    "stays": {"en": "Stays in the app", "zh": "留在 App 里"},
}


def tx(value, lang):
    if isinstance(value, dict):
        return value.get(lang) or value.get("en") or ""
    return value or ""


def esc(text):
    return html.escape(str(text), quote=True)


def wide(ch):
    return ord(ch) >= 0x2E80


def text_width(text, size):
    total = 0.0
    for ch in text:
        if wide(ch):
            total += 1.0
        elif ch in " .,;:'!|ilIj()[]`":
            total += 0.32
        elif ch in "tfr-":
            total += 0.42
        elif ch.isupper() or ch in "mwMW@%":
            total += 0.74
        else:
            total += 0.6
    return total * size


def wrap(text, width, size, max_lines=None):
    tokens = re.findall(r"[⺀-￯]|[^\s⺀-￯]+\s*|\s+", text.strip())
    lines, line = [], ""
    for token in tokens:
        if line and text_width((line + token).rstrip(), size) > width:
            lines.append(line.rstrip())
            line = token.lstrip()
        else:
            line += token
    if line.strip():
        lines.append(line.rstrip())
    for i in range(1, len(lines)):  # no closing punctuation at a line start
        while lines[i] and lines[i][0] in "，。、；：！？）」』”’,.;:!?)" and len(lines[i]) > 1:
            lines[i - 1] += lines[i][0]
            lines[i] = lines[i][1:].lstrip()
    lines = [ln for ln in lines if ln]
    if max_lines and len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1]
        while last and text_width(last + "…", size) > width:
            last = last[:-1]
        lines[-1] = last.rstrip(" ,，.;。") + "…"
    return lines


def text_block(lines, x, y, size, fill, weight="400", anchor="start", gap=1.45):
    spans = "".join(
        '<tspan x="{x}" dy="{dy}">{t}</tspan>'.format(x=x, dy=0 if i == 0 else round(size * gap, 1), t=esc(ln))
        for i, ln in enumerate(lines))
    return ('<text x="{x}" y="{y}" font-size="{s}" fill="{f}" font-weight="{w}" text-anchor="{a}">{spans}</text>'
            .format(x=x, y=y, s=size, f=fill, w=weight, a=anchor, spans=spans))


def block_height(lines, size, gap=1.45):
    return size + (len(lines) - 1) * size * gap if lines else 0


def clean(text):
    return re.sub(r"`([^`]*)`", r"\1", text)


def names(bp, lang):
    app = bp["app"]
    local = app.get("name_local") or ""
    if local == app["name"]:
        local = ""
    if lang == "zh" and local:
        return local, app["name"]
    return app["name"], local


def stage_label(stage, lang):
    sid = stage["id"]
    if lang == "zh":
        return STAGE_ZH.get(sid, sid)
    return sid.replace("-", " ").capitalize()


def unit_line(bp, lang):
    unit = bp["unit"]
    size = unit.get("size") or {}
    out = tx(unit["name"], lang)
    if size.get("default"):
        units_zh = {"minutes": "分钟", "items": "条", "cards": "张", "pages": "页", "words": "字",
                    "files": "个文件", "seconds": "秒", "questions": "题", "entries": "条"}
        word = units_zh.get(size.get("unit"), size.get("unit", "")) if lang == "zh" else size.get("unit", "")
        if lang != "zh" and str(size["default"]) == "1" and word.endswith("s"):
            word = word[:-1]
        out += ("，{} {}" if lang == "zh" else ", {} {}").format(size["default"], word).rstrip()
    return out


INK, INK2, MUTE, FAINT = "#1c1917", "#44403c", "#78716c", "#a8a29e"
LINE, RULE, WASH = "#e7e5e4", "#d6d3d1", "#fafaf9"
NEEDS = {"web": {"en": "web search", "zh": "联网搜索"}, "files": {"en": "your files", "zh": "你的文件"},
         "tts": {"en": "speech engine", "zh": "语音合成"}, "ffmpeg": {"en": "ffmpeg", "zh": "ffmpeg"},
         "vision": {"en": "reads images", "zh": "看图"}, "image": {"en": "draws images", "zh": "出图"}}
FORMAT_ZH = {"audio": "音频", "video": "视频", "text": "文字", "page": "页面", "file": "文件", "cards": "卡片"}
MONO = "ui-monospace,'SF Mono',SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"


def fit_size(text, size, width, floor):
    while text_width(text, size) > width and size > floor:
        size -= 0.5
    return size


def eyebrow(x, y, words, color, size=11, spacing=1.6):
    """A small square in the loop's colour, then upper-case words set apart by thin dots."""
    label = "  ·  ".join(words)
    return ('<rect x="{x}" y="{sy}" width="8" height="8" rx="2" fill="{c}"/>'
            '<text x="{tx}" y="{y}" font-size="{s}" font-weight="600" fill="{m}" letter-spacing="{ls}">{t}</text>'
            .format(x=x, sy=round(y - size * 0.72, 1), c=color, tx=x + 16, y=y, s=size, m=MUTE, ls=spacing,
                    t=esc(label.upper())))


def frame(W, H, title, desc, body, label="t d"):
    ids = label.split()
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
            'aria-labelledby="{lb}" font-family="{font}">'
            '<title id="{t}">{title}</title>{desc}'
            '<rect x="0.5" y="0.5" width="{w2}" height="{h2}" rx="14" fill="#ffffff" stroke="{line}"/>'
            '{body}</svg>\n').format(W=W, H=H, lb=label, font=FONT, t=ids[0], title=esc(title),
                                     desc=('<desc id="{}">{}</desc>'.format(ids[1], esc(desc)) if len(ids) > 1 else ""),
                                     w2=W - 1, h2=H - 1, line=LINE, body=body)


def track(parts, x0, x1, y, labels, notes, color, label_size=15, note_size=12, note_lines=3, number_size=11):
    """Numbered steps on one hairline: 01 above, a ring on the line, the label and a note below."""
    n = len(labels)
    cw = (x1 - x0) / n
    parts.append('<path d="M{a} {y} H{b}" stroke="{c}" stroke-width="1"/>'.format(a=x0, b=round(x1 - cw + 10, 1), y=y, c=RULE))
    bottom = y
    size = min(fit_size(label, label_size, cw - 26, label_size * 0.7) for label in labels)
    for i, label in enumerate(labels):
        x = round(x0 + i * cw, 1)
        parts.append('<text x="{x}" y="{y}" font-size="{s}" font-family="{mono}" font-weight="600" fill="{c}" letter-spacing="0.5">{n:02d}</text>'
                     .format(x=x, y=round(y - 13, 1), s=number_size, mono=MONO, c=color, n=i + 1))
        parts.append('<circle cx="{x}" cy="{y}" r="4.5" fill="#ffffff" stroke="{c}" stroke-width="1.5"/>'
                     .format(x=round(x + 4.5, 1), y=y, c=color))
        ly = round(y + label_size + 14, 1)
        rows = [label]
        if text_width(label, size) > cw - 12 and " " in label:
            rows = label.split(" ", 1)
        parts.append(text_block(rows, x, ly, size, INK, "600", gap=1.2))
        ly = round(ly + (len(rows) - 1) * size * 1.2, 1)
        bottom = max(bottom, ly)
        if notes and notes[i]:
            lines = wrap(notes[i], cw - 18, note_size, note_lines)
            parts.append(text_block(lines, x, round(ly + note_size + 9, 1), note_size, MUTE, gap=1.4))
            bottom = max(bottom, ly + 9 + block_height(lines, note_size, 1.4) + note_size)
    return bottom


def flow_svg(bp, lang):
    """The full workflow for one app: what it becomes, the steps, what you say, get and teach it."""
    loop = LOOPS[bp["loop"]]
    color = loop["color"]
    zh = lang == "zh"
    W, pad = 1000, 44
    parts = []
    main, second = names(bp, lang)
    fmt = bp["unit"]["format"]
    words = [loop[lang] + ("" if zh else " loop"), REGION[bp["app"]["region"]][lang], FORMAT_ZH.get(fmt, fmt) if zh else fmt]
    parts.append(eyebrow(pad, 56, words, color))
    parts.append('<text x="{x}" y="100" font-size="30" font-weight="600" fill="{ink}" letter-spacing="-0.4">{t}</text>'
                 .format(x=pad, ink=INK, t=esc(main)))
    if second:
        parts.append('<text x="{x}" y="100" font-size="18" fill="{f}">{t}</text>'
                     .format(x=round(pad + text_width(main, 30) + 14, 1), f=FAINT, t=esc(second)))
    lines = wrap(clean(tx(bp["behavior"], lang)), 880, 15.5, 3)
    parts.append(text_block(lines, pad, 134, 15.5, INK2, gap=1.55))
    y = 134 + block_height(lines, 15.5, 1.55) + 30
    parts.append('<path d="M{a} {y} H{b}" stroke="{c}"/>'.format(a=pad, b=W - pad, y=round(y, 1), c=LINE))
    y += 34
    parts.append('<text x="{x}" y="{y}" font-size="11" font-weight="600" fill="{m}" letter-spacing="1.6">{t}</text>'
                 .format(x=pad, y=round(y, 1), m=MUTE, t=esc(UI["does"][lang])))
    stages = bp["stages"]
    notes = [("、" if zh else ", ").join(NEEDS.get(n, {}).get(lang, n) for n in s.get("needs") or []) for s in stages]
    bottom = track(parts, pad, W - pad, round(y + 44, 1), [stage_label(s, lang) for s in stages], notes, color)
    y = bottom + 30
    parts.append('<path d="M{a} {y} H{b}" stroke="{c}"/>'.format(a=pad, b=W - pad, y=round(y, 1), c=LINE))
    y += 34
    gap = 36
    cw = (W - 2 * pad - 2 * gap) / 3
    ask = clean(tx(bp["example"]["ask"], lang))
    ask = ("「" + ask + "」") if zh else ("“" + ask + "”")
    tunes = [clean(tx(t, lang)) for t in bp["feedback"].get("tunes") or []]
    cols = [
        (UI["say"][lang], wrap(ask, cw, 14, 8), INK, None),
        (UI["get"][lang], wrap(clean(tx(bp["example"]["result"], lang)), cw, 14, 9), INK2, None),
        (UI["feedback"][lang], wrap(clean(tx(bp["feedback"]["signal"], lang)), cw, 14, 4), INK2,
         wrap("{}{}{}".format(UI["tunes"][lang], "：" if zh else ": ", ("、" if zh else ", ").join(tunes)), cw, 12.5, 4) if tunes else None),
    ]
    tallest = 0
    for i, (head, body, fill, extra) in enumerate(cols):
        x = round(pad + i * (cw + gap), 1)
        parts.append('<text x="{x}" y="{y}" font-size="11" font-weight="600" fill="{m}" letter-spacing="1.6">{t}</text>'
                     .format(x=x, y=round(y, 1), m=MUTE, t=esc(head)))
        parts.append(text_block(body, x, round(y + 28, 1), 14, fill, gap=1.55))
        h = 28 + block_height(body, 14, 1.55)
        if extra:
            parts.append(text_block(extra, x, round(y + h + 22, 1), 12.5, MUTE, gap=1.5))
            h += 22 + block_height(extra, 12.5, 1.5)
        tallest = max(tallest, h)
    y += tallest + 30
    parts.append('<path d="M{a} {y} H{b}" stroke="{c}"/>'.format(a=pad, b=W - pad, y=round(y, 1), c=LINE))
    sep = "　·　" if zh else "   ·   "
    foot = "{}{}{}{}{}{}{}".format(UI["rhythm"][lang], "：" if zh else ": ", tx(bp["rhythm"]["default"], lang), sep,
                                  UI["unit"][lang], "：" if zh else ": ", unit_line(bp, lang))
    stay = wrap("{}{}{}".format(UI["stays"][lang], "：" if zh else ": ", clean(tx(bp["stays_in_app"], lang))), 900, 12, 2)
    fy = y + 30
    parts.append(text_block(wrap(foot, 900, 12.5, 1), pad, round(fy, 1), 12.5, INK2, "600"))
    parts.append(text_block(stay, pad, round(fy + 22, 1), 12, MUTE, gap=1.5))
    H = int(fy + 22 + block_height(stay, 12, 1.5) + 30)
    body = "".join(parts)
    title = ("Workflow: how a personal agent rebuilds {} for one person" if not zh
             else "工作流：personal agent 怎样为一个人重建{}").format(main)
    desc = " → ".join(stage_label(s, lang) for s in stages)
    return frame(W, H, title, desc, body)


def card_svg(bp, lang):
    """A small card for the README gallery: the app, its loop and its numbered steps."""
    loop = LOOPS[bp["loop"]]
    color = loop["color"]
    zh = lang == "zh"
    W, H, pad = 480, 236, 28
    parts = []
    main, second = names(bp, lang)
    parts.append(eyebrow(pad, 44, [loop[lang], REGION[bp["app"]["region"]][lang]], color, size=12.5, spacing=1.8))
    size = fit_size(main, 29, W - 2 * pad, 20)
    parts.append('<text x="{x}" y="88" font-size="{s}" font-weight="600" fill="{ink}" letter-spacing="-0.4">{t}</text>'
                 .format(x=pad, s=size, ink=INK, t=esc(main)))
    if second and pad + text_width(main, size) + 12 + text_width(second, 17) <= W - pad:
        parts.append('<text x="{x}" y="88" font-size="17" fill="{f}">{t}</text>'
                     .format(x=round(pad + text_width(main, size) + 12, 1), f=FAINT, t=esc(second)))
    unit = tx(bp["unit"]["name"], lang)
    unit = unit if zh else unit[:1].upper() + unit[1:]
    line = "{}{}{}".format(unit, "　·　" if zh else "  ·  ", tx(bp["rhythm"]["default"], lang))
    parts.append(text_block(wrap(line, W - 2 * pad, 15, 1), pad, 118, 15, MUTE))
    track(parts, pad, W - pad + 8, 176, [stage_label(s, lang) for s in bp["stages"]], None, color,
          label_size=16, number_size=12)
    title = ("{}: the workflow a personal agent runs" if not zh else "{}：personal agent 跑的工作流").format(main)
    desc = " → ".join(stage_label(s, lang) for s in bp["stages"])
    return frame(W, H, title, desc, "".join(parts))


def overview_svg(bps, lang):
    """The hero: one line on what happens, the five steps, and all 30 apps by loop."""
    zh = lang == "zh"
    W, pad = 1000, 48
    parts = []
    parts.append(eyebrow(pad, 62, (["Agent Skill", "Open source", "30 apps", "5 loops"] if not zh
                                    else ["Agent Skill", "开源", "30 个 App", "5 种循环"]), INK, spacing=1.8))
    head = ("Name an app. Your agent runs your own version of it." if not zh
            else "说出一个 App，agent 就为你跑一个属于你的版本。")
    sub = ("It does not tap through the app. It rebuilds what the app is for, for one person." if not zh
           else "它不去点 App，而是为你一个人，把这个 App 的用处重建出来。")
    parts.append('<text x="{x}" y="112" font-size="{s}" font-weight="600" fill="{ink}" letter-spacing="-0.6">{t}</text>'
                 .format(x=pad, s=fit_size(head, 34, W - 2 * pad, 24), ink=INK, t=esc(head)))
    parts.append('<text x="{x}" y="146" font-size="16" fill="{m}">{t}</text>'.format(x=pad, m=MUTE, t=esc(sub)))
    steps = (["Name an app", "Fit gate", "Blueprint", "Your own skill", "First unit"] if not zh
             else ["说一个 App", "适配判断", "行为蓝图", "你的 Skill", "第一份成品"])
    notes = (["“Turn Ximalaya into my station”", "rebuild it, or say no and why", "job, unit, sources, stages, rhythm",
              "SKILL.md, memory, renderers", "same turn; your rating tunes the next"] if not zh
             else ["「把喜马拉雅变成我的电台」", "能重建就做，不能就说明原因", "任务、产出、来源、步骤、节奏",
                   "SKILL.md、记忆、渲染器", "当场交付，你的评分调整下一份"])
    bottom = track(parts, pad, W - pad + 24, 214, steps, notes, INK, label_size=15, note_size=12.5, note_lines=2)
    y = bottom + 34
    parts.append('<path d="M{a} {y} H{b}" stroke="{c}"/>'.format(a=pad, b=W - pad, y=round(y, 1), c=LINE))
    y += 40
    gap = 22
    cw = (W - 2 * pad - 4 * gap) / 5
    tallest = y
    for ci, key in enumerate(ORDER):
        loop = LOOPS[key]
        group = [bp for bp in bps if bp["loop"] == key]
        x = round(pad + ci * (cw + gap), 1)
        name = loop[lang] + ("" if zh else " loop")
        parts.append('<rect x="{x}" y="{y}" width="8" height="8" rx="2" fill="{c}"/>'.format(x=x, y=round(y - 9, 1), c=loop["color"]))
        parts.append('<text x="{x}" y="{y}" font-size="15" font-weight="600" fill="{ink}">{t}</text>'
                     .format(x=x + 16, y=round(y, 1), ink=INK, t=esc(name)))
        parts.append('<text x="{x}" y="{y}" font-size="12" font-family="{mono}" fill="{f}" text-anchor="end">{n:02d}</text>'
                     .format(x=round(x + cw, 1), y=round(y, 1), mono=MONO, f=FAINT, n=len(group)))
        say = wrap(loop["say"][lang], cw, 12, 3)
        parts.append(text_block(say, x, round(y + 22, 1), 12, MUTE, gap=1.45))
        yy = y + 22 + block_height(say, 12, 1.45) + 14
        parts.append('<path d="M{a} {y} H{b}" stroke="{c}"/>'.format(a=x, b=round(x + cw, 1), y=round(yy, 1), c=LINE))
        yy += 24
        for bp in group:
            main, second = names(bp, lang)
            ms = fit_size(main, 13.5, cw, 11)
            parts.append('<text x="{x}" y="{y}" font-size="{s}" font-weight="500" fill="{ink}">{t}</text>'
                         .format(x=x, y=round(yy, 1), s=ms, ink=INK, t=esc(main)))
            if second and text_width(main, ms) + 10 + text_width(second, 12) <= cw:
                parts.append('<text x="{x}" y="{y}" font-size="12" fill="{f}" text-anchor="end">{t}</text>'
                             .format(x=round(x + cw, 1), y=round(yy, 1), f=FAINT, t=esc(second)))
            yy += 25
        tallest = max(tallest, yy)
    note = ("Left out on purpose: {} apps whose value is other people, live stock or payments, or that already have an official connector, WeChat among them."
            .format(excluded_count()) if not zh else
            "有意不收：{} 个价值在别人、实时库存或支付上的 App，以及已经有官方连接器的 App，微信就在其中。".format(excluded_count()))
    lines = wrap(note, W - 2 * pad, 12, 2)
    parts.append(text_block(lines, pad, round(tallest + 14, 1), 12, FAINT))
    H = int(tallest + 14 + block_height(lines, 12) + 36)
    return frame(W, H, head, sub, "".join(parts))


# ---------------------------------------------------------------- README block

def readme_block(bps, lang):
    """The README gallery: one small card per app, three to a row, grouped by loop."""
    zh = lang == "zh"
    suffix = ".zh" if zh else ""
    out = [("每张卡片是一个 App 变成的工作流，编号是 agent 跑的步骤。点卡片看完整的图：你说什么、你得到什么、它从哪里学。"
            if zh else
            "Each card is one app turned into a workflow; the numbers are the steps your agent runs. "
            "Click a card for the full picture: what you say, what you get and what it learns from.")]
    for key in ORDER:
        loop = LOOPS[key]
        group = [bp for bp in bps if bp["loop"] == key]
        out.append("")
        out.append("**{}** · {} · {} 个".format(loop["zh"] + "循环", loop["say"]["zh"], len(group)) if zh
                   else "**{} loop** · {} · {} apps".format(loop["en"], loop["say"]["en"], len(group)))
        out.append("")
        out.append("<p>")
        for bp in group:
            main, _ = names(bp, lang)
            steps = " → ".join(stage_label(s, lang) for s in bp["stages"])
            alt = ("{} 的工作流：{}".format(main, steps) if zh
                   else "{} as a personal agent workflow: {}".format(main, steps))
            out.append('  <a href="docs/apps/{id}{sx}.md"><img src="docs/cards/{id}{sx}.svg" width="32%" alt="{alt}"></a>'
                       .format(id=bp["id"], sx=suffix, alt=esc(alt)))
        out.append("</p>")
    return "\n".join(out) + "\n"


def patch_readme(path, block):
    text = path.read_text(encoding="utf-8")
    start, end = "<!-- flows:start -->", "<!-- flows:end -->"
    if start not in text or end not in text:
        return False
    head, rest = text.split(start, 1)
    _, tail = rest.split(end, 1)
    path.write_text(head + start + "\n" + block + end + tail, encoding="utf-8")
    return True


# ------------------------------------------------------------------------ site

CSS = """
:root{--ink:#1c1917;--ink2:#44403c;--mute:#78716c;--faint:#a8a29e;--line:#e7e5e4;--bg:#fafaf9;--accent:#3451b2}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%%}
body{margin:0;font-family:%s;color:var(--ink);background:var(--bg);line-height:1.65;font-size:16px}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
header,main,footer{max-width:1120px;margin:0 auto;padding:0 24px}
header{padding-top:22px;display:flex;justify-content:space-between;align-items:center;font-size:.92rem}
header .brand{font-weight:600;color:var(--ink);letter-spacing:-.01em}.nav a{margin-left:18px;color:var(--mute)}
.eyebrow{font-size:.74rem;letter-spacing:.14em;text-transform:uppercase;color:var(--mute);font-weight:600;margin:56px 0 10px}
h1{font-size:clamp(2rem,4.6vw,3.1rem);line-height:1.12;letter-spacing:-.025em;font-weight:600;margin:0 0 16px;max-width:900px}
h2{font-size:1.45rem;letter-spacing:-.015em;font-weight:600;margin:64px 0 14px}h3{font-weight:600;letter-spacing:-.01em}
.lead{font-size:1.15rem;color:var(--ink2);max-width:760px}.goal{color:var(--ink2);max-width:760px;border-left:2px solid var(--ink);padding-left:14px}
.cta{display:flex;flex-wrap:wrap;gap:10px;margin:26px 0 8px}
.btn{display:inline-block;padding:10px 18px;border-radius:10px;border:1px solid var(--line);background:#fff;color:var(--ink);font-weight:600;font-size:.95rem}
.btn.dark{background:var(--ink);border-color:var(--ink);color:#fff}.btn:hover{text-decoration:none;border-color:var(--ink)}
.hero{width:100%%;height:auto;display:block;margin:36px 0 8px;border-radius:14px}
.controls{display:flex;flex-wrap:wrap;gap:8px;margin:18px 0 6px;align-items:center}
.controls input{flex:1 1 260px;padding:11px 14px;border:1px solid var(--line);border-radius:10px;font-size:1rem;background:#fff}
.chip{border:1px solid var(--line);background:#fff;border-radius:999px;padding:6px 14px;cursor:pointer;font-size:.86rem;color:var(--ink2)}
.chip[aria-pressed=true]{background:var(--ink);color:#fff;border-color:var(--ink)}
.count{font-size:.85rem;color:var(--mute)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:18px;margin-top:18px}
.card{display:flex;flex-direction:column;background:transparent}
.card img{width:100%%;height:auto;display:block;border-radius:14px;transition:transform .15s ease}
.card a:hover img{transform:translateY(-2px)}.card p{margin:10px 2px 0;color:var(--ink2);font-size:.92rem;line-height:1.55}
.flow{width:100%%;height:auto;display:block;border-radius:14px;margin:18px 0}
.tag{display:inline-block;font-size:.75rem;letter-spacing:.08em;text-transform:uppercase;color:var(--mute);margin-right:12px}
ol.steps li{margin:.5em 0}code{background:#f0eeec;padding:1px 6px;border-radius:5px;font-size:.9em}
pre{background:var(--ink);color:#fafaf9;padding:16px 18px;border-radius:12px;overflow:auto;font-size:.9rem}pre code{background:none;color:inherit}
table{border-collapse:collapse;width:100%%;font-size:.95rem}td,th{border-bottom:1px solid var(--line);padding:10px 8px;text-align:left;vertical-align:top}
details{border-bottom:1px solid var(--line);padding:14px 0}summary{cursor:pointer;font-weight:600}details p{color:var(--ink2);margin:.6em 0 0}
footer{color:var(--mute);font-size:.86rem;padding:56px 24px 48px;border-top:1px solid var(--line);margin-top:72px}.hidden{display:none}
""" % FONT

JS = """
const q=document.getElementById('q'),cards=[...document.querySelectorAll('.card')],chips=[...document.querySelectorAll('.chip')];
let loop='all',region='all';
function apply(){const t=q.value.trim().toLowerCase();let n=0;cards.forEach(c=>{const ok=(loop==='all'||c.dataset.loop===loop)&&(region==='all'||c.dataset.region===region)&&(!t||c.dataset.text.includes(t));c.classList.toggle('hidden',!ok);if(ok)n++});document.getElementById('count').textContent=n}
chips.forEach(b=>b.addEventListener('click',()=>{if(b.dataset.loop!==undefined){loop=b.dataset.loop}else{region=b.dataset.region}chips.forEach(x=>{if((x.dataset.loop!==undefined)===(b.dataset.loop!==undefined))x.setAttribute('aria-pressed',x===b)});apply()}));
q.addEventListener('input',apply);
"""


def rich(text):
    return re.sub(r"`([^`]*)`", r"<code>\1</code>", esc(text))


def page_shell(lang, title, description, canonical, alternate, body, jsonld=None, depth=0):
    up = "../" * depth
    home = up if lang == "en" else up
    other = "English" if lang == "zh" else "简体中文"
    ld = '<script type="application/ld+json">{}</script>'.format(json.dumps(jsonld, ensure_ascii=False)) if jsonld else ""
    return """<!doctype html>
<html lang="{hl}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{canonical}">
<link rel="alternate" hreflang="{ohl}" href="{alternate}">
<link rel="alternate" hreflang="{hl}" href="{canonical}">
<meta property="og:type" content="article">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{canonical}">
<meta name="twitter:card" content="summary">
<style>{css}</style>
{ld}
</head>
<body>
<header>
<a class="brand" href="{home}">AnyApp to Personal Agents</a>
<span class="nav"><a href="{home}">{home_label}</a><a href="{repo}">GitHub</a><a href="{alternate}">{other}</a></span>
</header>
<main>
{body}
</main>
<footer>{foot}</footer>
</body>
</html>
""".format(hl="zh-CN" if lang == "zh" else "en", ohl="en" if lang == "zh" else "zh-CN", title=esc(title),
           desc=esc(description), canonical=canonical, alternate=alternate, css=CSS, ld=ld, home=home or "./",
           home_label="全部 30 个 App" if lang == "zh" else "All 30 apps", repo=REPO, other=other, body=body,
           foot=("AnyApp to Personal Agents 是 MIT 许可的开源项目，与文中任何 App 或公司无关联，App 名称只用来说明它重建的是哪件事。"
                 if lang == "zh" else
                 "AnyApp to Personal Agents is open source under the MIT license. It is not affiliated with any app or company named here; app names only say which job is being rebuilt."))


def app_page(bp, bps, lang, today):
    zh = lang == "zh"
    main, second = names(bp, lang)
    loop = LOOPS[bp["loop"]]
    canonical = "{}/{}apps/{}.html".format(BASE, "zh/" if zh else "", bp["id"])
    alternate = "{}/{}apps/{}.html".format(BASE, "" if zh else "zh/", bp["id"])
    title = ("把{}变成 personal agent 的 Skill：步骤和工作流".format(main) if zh
             else "Turn {} into a personal agent skill: workflow and steps".format(main))
    behavior = clean(tx(bp["behavior"], lang))
    desc = ("{}：{}。开源，适用于 OpenClaw、Hermes、Claude Code 和 Codex。".format(main, behavior) if zh
            else "{} as a personal agent skill: {}. Open source, for OpenClaw, Hermes, Claude Code and Codex.".format(main, behavior))
    L = (lambda en, cn: cn if zh else en)
    img = "{}flows/{}{}.svg".format("../../" if zh else "../", bp["id"], ".zh" if zh else "")
    b = []
    b.append("<h1>{}</h1>".format(esc(L("Turn {} into a skill your personal agent runs", "把{}变成 personal agent 自己跑的 Skill").format(main + (" (" + second + ")" if second else "")))))
    b.append('<p class="lead"><strong>{}</strong> {}</p>'.format(
        esc(L("With the open-source AnyApp to Personal Agents skill, your agent does not operate {}. It rebuilds what the app is for:", "用开源的 AnyApp to Personal Agents，agent 不去操作{}，而是把它的用处重建出来：").format(main)),
        esc(behavior + L(".", "。"))))
    b.append('<p><span class="tag" style="color:{c}">{loop}</span><span class="tag">{region}</span><span class="tag">{fmt}</span></p>'
             .format(c=loop["color"], loop=esc(loop[lang] + L(" loop", "循环")), region=esc(REGION[bp["app"]["region"]][lang]), fmt=esc(bp["unit"]["format"])))
    b.append('<img class="flow" src="{}" alt="{}" width="1000">'.format(img, esc(L("Workflow diagram for {}", "{} 的工作流图").format(main))))
    b.append("<h2>{}</h2>".format(L("What job does it do for you?", "它替你做的是哪件事")))
    b.append("<p>{}</p>".format(esc(clean(tx(bp["job"], lang)))))
    b.append("<h2>{}</h2>".format(L("What do you say, and what do you get?", "你说什么，拿到什么")))
    b.append("<p><strong>{}</strong> {}</p><p><strong>{}</strong> {}</p>".format(
        L("You say:", "你说："), esc(clean(tx(bp["example"]["ask"], lang))), L("You get:", "你拿到："), esc(clean(tx(bp["example"]["result"], lang)))))
    b.append("<h2>{}</h2>".format(L("What are the steps?", "具体分哪几步")))
    b.append('<ol class="steps">')
    for stage in bp["stages"]:
        needs = stage.get("needs") or []
        fb = stage.get("fallback") or {}
        extra = ""
        if fb:
            extra = "<br><small>{}</small>".format(" ".join(
                "{} <code>{}</code>: {}".format(L("Without", "没有"), esc(cap), rich(tx(text, lang))) for cap, text in fb.items()))
        b.append("<li><strong>{}</strong>{} {}{}</li>".format(
            esc(stage_label(stage, lang)), (" <small>(" + esc(", ".join(needs)) + ")</small>") if needs else "",
            rich(tx(stage["do"], lang)), extra))
    b.append("</ol>")
    b.append("<h2>{}</h2><ul>{}</ul>".format(L("What does it ask you, once?", "它只问一次的问题"),
             "".join("<li>{}</li>".format(esc(clean(tx(q, lang)))) for q in bp["ask_once"])))
    b.append("<h2>{}</h2><p>{}</p><p>{}</p>".format(
        L("How does it learn what you like?", "它怎么越用越懂你"), esc(clean(tx(bp["feedback"]["signal"], lang))),
        esc(L("It tunes: ", "会调整：") + L(", ", "、").join(clean(tx(t, lang)) for t in bp["feedback"].get("tunes") or []) + L(".", "。"))))
    b.append("<h2>{}</h2><ul>{}</ul>".format(L("What does it check before delivering?", "交付前它核对什么"),
             "".join("<li>{}</li>".format(esc(clean(tx(c, lang)))) for c in bp["checks"])))
    b.append("<h2>{}</h2><p>{}</p>".format(L("What stays in {}?".format(main), "哪些事还得用{}".format(main)), esc(clean(tx(bp["stays_in_app"], lang)))))
    caps = bp["caps"]
    b.append("<h2>{}</h2><p>{} <code>{}</code>. {} <code>{}</code>. {}</p>".format(
        L("What does the agent need?", "agent 需要什么能力"), L("Required:", "必需："), esc(", ".join(caps["required"])),
        L("Better with:", "有了更好："), esc(", ".join(caps.get("preferred") or []) or "-"),
        L("When a preferred capability is missing, the step falls back as written above and the agent says so.", "缺少可选能力时，按上面写的替代办法做，并且会告诉你。")))
    b.append("<h2>{}</h2>".format(L("How do I get it?", "怎么用")))
    b.append("<p>{}</p>".format(L("Install the skill, then tell your agent the sentence above. Or generate the skill yourself:", "装好这个 Skill 后，把上面那句话说给你的 agent。也可以自己生成：")))
    b.append("<pre><code>git clone {repo}\ncd AnyAPP-to-PersonalAgents\npython3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold {id} --out SKILLS_DIR{lang}</code></pre>"
             .format(repo=REPO, id=bp["id"], lang=" --lang zh" if zh else ""))
    b.append('<p><a href="{repo}/blob/main/skills/anyapp-to-personalagents/catalog/{id}.json">{t}</a></p>'.format(
        repo=REPO, id=bp["id"], t=L("Read the full blueprint (JSON)", "查看完整蓝图（JSON）")))
    app = bp["app"]
    b.append("<h2>{}</h2><table><tr><th>{}</th><td>{}{}</td></tr><tr><th>{}</th><td>{} ({} {})</td></tr></table>".format(
        L("Why is {} in the list?".format(main), "为什么收录{}".format(main)), L("Use", "使用情况"), esc(tx(app["usage"], lang)),
        ' <a rel="nofollow noopener" href="{}">{}</a>'.format(esc(app["usage_source"]), L("source", "来源")) if app.get("usage_source") else "",
        L("Official connector", "官方连接器"), esc(tx(app["connector"], lang)), L("checked", "核对于"), esc(app.get("checked", ""))))
    same = [x for x in bps if x["loop"] == bp["loop"] and x["id"] != bp["id"]]
    b.append("<h2>{}</h2><p>{}</p>".format(L("Other apps with the same loop", "同一种循环的其他 App"),
             " · ".join('<a href="{}.html">{}</a>'.format(x["id"], esc(names(x, lang)[0])) for x in same)))
    ld = {"@context": "https://schema.org", "@type": "TechArticle", "headline": title, "description": desc,
          "inLanguage": "zh-CN" if zh else "en", "dateModified": today, "mainEntityOfPage": canonical,
          "about": {"@type": "SoftwareSourceCode", "name": "AnyApp to Personal Agents", "codeRepository": REPO,
                    "license": "https://opensource.org/licenses/MIT", "programmingLanguage": "Python"}}
    return page_shell(lang, title, desc[:300], canonical, alternate, "\n".join(b), ld, depth=2 if zh else 1)


def app_md(bp, bps, lang):
    """The same page as Markdown, so it reads on GitHub with no site."""
    zh = lang == "zh"
    L = (lambda en, cn: cn if zh else en)
    main, second = names(bp, lang)
    suffix = ".zh" if zh else ""
    full = main + (" ({})".format(second) if second else "")
    o = []
    o.append("# " + L("Turn {} into a skill your personal agent runs", "把{}变成 personal agent 自己跑的 Skill").format(full))
    o.append("")
    o.append("**{}** {}{}".format(
        L("With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate {}. It rebuilds what the app is for:",
          "用开源的 [AnyApp to Personal Agents](../../README.zh-CN.md)，agent 不去操作{}，而是把它的用处重建出来：").format(main),
        clean(tx(bp["behavior"], lang)), L(".", "。")))
    o.append("")
    o.append("[{}]({}{}.md) · [{}](../../{}#{}) · {} `{}` · {} `{}`".format(
        L("简体中文", "English"), bp["id"], "" if zh else ".zh", L("All 30 workflows", "全部 30 条工作流"),
        "README.zh-CN.md" if zh else "README.md", L("what-does-each-app-look-like-as-a-workflow", "每个-app-变成的工作流长什么样"),
        L("Loop:", "循环："), bp["loop"], L("Blueprint:", "蓝图："), "catalog/{}.json".format(bp["id"])))
    o.append("")
    o.append("![{}](../flows/{}{}.svg)".format(
        L("Workflow for {}: ", "{} 的工作流：").format(main) + " → ".join(stage_label(x, lang) for x in bp["stages"]), bp["id"], suffix))
    o.append("")
    o.append("## " + L("What job does it do for you?", "它替你做的是哪件事"))
    o.append("")
    o.append(tx(bp["job"], lang))
    o.append("")
    o.append("## " + L("What do you say, and what do you get?", "你说什么，拿到什么"))
    o.append("")
    o.append("- **{}** {}".format(L("You say:", "你说："), tx(bp["example"]["ask"], lang)))
    o.append("- **{}** {}".format(L("You get:", "你拿到："), tx(bp["example"]["result"], lang)))
    o.append("")
    o.append("## " + L("What are the steps?", "具体分哪几步"))
    o.append("")
    for i, stage in enumerate(bp["stages"], 1):
        needs = stage.get("needs") or []
        o.append("{}. **{}**{} {}".format(i, stage_label(stage, lang),
                 " ({})".format(", ".join("`{}`".format(n) for n in needs)) if needs else "", tx(stage["do"], lang)))
        for cap, text in (stage.get("fallback") or {}).items():
            o.append("   - {} `{}`{} {}".format(L("Without", "没有"), cap, L(":", "："), tx(text, lang)))
    o.append("")
    o.append("## " + L("What does it ask you, once?", "它只问一次的问题"))
    o.append("")
    o.extend("- " + tx(q, lang) for q in bp["ask_once"])
    o.append("")
    o.append("## " + L("How does it learn what you like?", "它怎么越用越懂你"))
    o.append("")
    o.append(tx(bp["feedback"]["signal"], lang))
    tunes = [tx(t, lang) for t in bp["feedback"].get("tunes") or []]
    if tunes:
        o.append("")
        o.append(L("It tunes: ", "会调整：") + L(", ", "、").join(tunes) + L(".", "。"))
    o.append("")
    o.append("## " + L("What does it check before delivering?", "交付前它核对什么"))
    o.append("")
    o.extend("- " + tx(c, lang) for c in bp["checks"])
    o.append("")
    o.append("## " + L("What stays in {}?", "哪些事还得用{}").format(main))
    o.append("")
    o.append(tx(bp["stays_in_app"], lang))
    o.append("")
    o.append("## " + L("What does the agent need?", "agent 需要什么能力"))
    o.append("")
    caps = bp["caps"]
    o.append("{} {}{} {} {}{} {}".format(
        L("Required:", "必需："), ", ".join("`{}`".format(c) for c in caps["required"]), L(".", "。"),
        L("Better with:", "有了更好："), ", ".join("`{}`".format(c) for c in caps.get("preferred") or []) or "-", L(".", "。"),
        L("When a preferred capability is missing, the step falls back as written above and the agent says so.", "缺少可选能力时，按上面写的替代办法做，并且会告诉你。")))
    o.append("")
    o.append("## " + L("How do I get it?", "怎么用"))
    o.append("")
    o.append(L("Install the skill ([instructions](../../README.md#how-do-i-install-it)), then say the sentence above to your agent. Or generate the standalone skill yourself:",
               "装好这个 Skill（[安装说明](../../README.zh-CN.md#怎么安装)），把上面那句话说给你的 agent。也可以自己生成独立的 Skill："))
    o.append("")
    o.append("```bash\npython3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold {} --out SKILLS_DIR{}\n```".format(bp["id"], " --lang zh" if zh else ""))
    o.append("")
    o.append(L("Full blueprint: ", "完整蓝图：") + "[`catalog/{0}.json`](../../skills/anyapp-to-personalagents/catalog/{0}.json)".format(bp["id"]))
    o.append("")
    app = bp["app"]
    o.append("## " + L("Why is {} in the list?", "为什么收录{}").format(main))
    o.append("")
    o.append("- **{}** {}{}".format(L("Use:", "使用情况："), tx(app["usage"], lang),
             " ([{}]({}))".format(L("source", "来源"), app["usage_source"]) if app.get("usage_source") else ""))
    o.append("- **{}** {} {}".format(L("Official connector:", "官方连接器："), tx(app["connector"], lang),
             L("Checked on {}.", "核对于 {}。").format(app.get("checked", ""))))
    o.append("")
    same = [x for x in bps if x["loop"] == bp["loop"] and x["id"] != bp["id"]]
    o.append("## " + L("Other apps with the same loop", "同一种循环的其他 App"))
    o.append("")
    o.append(" · ".join("[{}]({}{}.md)".format(names(x, lang)[0], x["id"], suffix) for x in same))
    o.append("")
    return "\n".join(o)


def version():
    return json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]


def excluded_count():
    return len(json.loads((CATALOG / "_excluded.json").read_text(encoding="utf-8"))["apps"])


GOAL = {"en": "Any personal agent that installs this one skill can take an app a person names and deliver what that "
              "app is for, rebuilt for that person, in the same turn, without signing in to, scraping or automating "
              "the app.",
        "zh": "任何个人智能体装上这一个 Skill，就能接过用户点名的 App，当场为这个人把这个 App 的用处重新做出来，"
              "不登录、不抓取、不操控原 App。"}


def faq_items(bps):
    """Questions people and search engines ask, answered the same way on the site and in llms.txt."""
    n, out = len(bps), excluded_count()
    return [
        ("What is AnyApp to Personal Agents?",
         "An open-source agent skill, MIT licensed, that turns an app into a skill a personal agent runs for one "
         "person. It ships {} blueprints for widely used apps in China and the United States, a fit gate, a "
         "generator that writes a standalone skill per app, and a runtime with memory, spaced review and learning "
         "from ratings.".format(n),
         "AnyApp to Personal Agents 是什么？",
         "一个 MIT 许可的开源 Agent Skill，把一个 App 变成个人智能体为一个人运行的 Skill。它带 {} 个中美高使用量 App 的"
         "蓝图、一道适配判断、一个为每个 App 写出独立 Skill 的生成器，以及带记忆、间隔复习和按评分学习的运行时。".format(n)),
        ("What is the core goal?", GOAL["en"], "核心目标是什么？", GOAL["zh"]),
        ("Which apps are a good fit?",
         "Apps whose value is content made for you, practice that remembers your mistakes, a decision researched "
         "for you, work on your own files or records reviewed on a rhythm: Ximalaya, Duolingo, Zhihu, CamScanner "
         "and Keep are examples. They feel local but need research, writing and several steps.",
         "哪些 App 适合？",
         "用处在于为你做的内容、记得你错在哪的练习、替你查清楚的决定、处理你自己的文件，或按节奏回顾你自己记录的 App，"
         "比如喜马拉雅、多邻国、知乎、扫描全能王和 Keep。它们用起来有本地感，背后却要查资料、写、分好几步做。"),
        ("Why are WeChat and apps with an official MCP server not included?",
         "WeChat's value is the people on it, and an agent cannot rebuild a network; the same holds for marketplaces, "
         "ride-hailing and payments. Apps with an official MCP server or connector, such as Notion, Gmail and Amap, "
         "should be used through it. {} such apps are listed with a reason and a source.".format(out),
         "为什么不收微信和已有官方 MCP 的 App？",
         "微信的用处是上面的人，智能体重建不了一张关系网；电商、打车和支付也一样。已有官方 MCP 或连接器的 App，"
         "比如 Notion、Gmail、高德地图，应该直接用连接器。这样的 App 共列出 {} 个，每个都有原因和来源。".format(out)),
        ("Which personal agents does it work with?",
         "Any host that loads Agent Skills folders. It was installed and loaded on OpenClaw 2026.12.12 and Hermes "
         "Agent 0.19.0, and it follows the Claude Code and Codex skill layouts.",
         "支持哪些个人智能体？",
         "任何能加载 Agent Skills 文件夹的宿主。已在 OpenClaw 2026.12.12 和 Hermes Agent 0.19.0 上安装并加载，"
         "也符合 Claude Code 和 Codex 的 Skill 目录结构。"),
        ("Does it copy, scrape or automate the app?",
         "No. It never signs in to, scrapes or automates an app, and paid or licensed content stays in the app. "
         "Everything is made new from public sources and from files the person provides, and state stays on their "
         "machine in ~/.anyapp/.",
         "它会复制、抓取或操控原 App 吗？",
         "不会。它从不登录、抓取或操控 App，付费和有版权的内容都留在 App 里。所有内容都从公开来源和用户提供的文件重新做出来，"
         "状态保存在用户自己机器的 ~/.anyapp/ 里。"),
        ("How is it tested?",
         "Automated tests run on Python 3.9 and 3.13 on every change, the skill and the skills it generates are "
         "loaded on OpenClaw and Hermes Agent, and fresh agent sessions given only the skill folder handled ten "
         "requests; what they found is fixed and recorded in the field test.",
         "怎么测试的？",
         "每次改动都在 Python 3.9 和 3.13 上跑自动测试；主 Skill 和生成的 Skill 都在 OpenClaw 和 Hermes Agent 上加载过；"
         "全新的智能体会话只拿到 Skill 文件夹就处理了 10 个请求，查出的问题都已修好并写进实测记录。"),
    ]


def index_page(bps, lang, today):
    zh = lang == "zh"
    L = (lambda en, cn: cn if zh else en)
    canonical = "{}/{}".format(BASE, "zh/" if zh else "")
    alternate = "{}/{}".format(BASE, "" if zh else "zh/")
    title = L("AnyApp to Personal Agents: 30 apps as workflows your personal agent runs",
              "AnyApp to Personal Agents：把 30 个 App 变成 personal agent 自己跑的工作流")
    desc = L("An open-source agent skill that turns any app into a skill your personal agent runs. 30 worked examples with workflow diagrams: Ximalaya, Duolingo, Bilibili, Kindle, Keep and more.",
             "开源 Agent Skill，把任何 App 变成 personal agent 自己跑的 Skill。30 个带工作流图的例子：喜马拉雅、多邻国、哔哩哔哩、Kindle、Keep 等。")
    pre = "../" if zh else ""
    sx = ".zh" if zh else ""
    b = []
    b.append('<p class="eyebrow">{}</p>'.format(esc(L("Agent Skill · Open source · MIT · {} apps".format(len(bps)),
                                                       "Agent Skill · 开源 · MIT · {} 个 App".format(len(bps))))))
    b.append("<h1>{}</h1>".format(esc(L("Name an app. Your agent runs your own version of it.",
                                        "说出一个 App，agent 就为你跑一个属于你的版本。"))))
    b.append('<p class="lead">{}</p>'.format(esc(L(
        "AnyApp to Personal Agents is an open-source agent skill. Your agent does not tap through the app. It rebuilds what the app is for, for one person: it researches, writes, renders, remembers and delivers on a rhythm.",
        "AnyApp to Personal Agents 是一个开源的 Agent Skill。Agent 不去点 App，而是为你一个人把这个 App 的用处重建出来：查资料、写、渲染、记住你、按节奏交付。"))))
    b.append('<p class="goal">{}</p>'.format(esc(GOAL[lang])))
    b.append('<p class="cta"><a class="btn dark" href="{readme}">{install}</a><a class="btn" href="{repo}">GitHub</a>'
             '<a class="btn" href="#apps">{see}</a><a class="btn" href="{alt}">{other}</a></p>'.format(
                 repo=REPO, readme=L(REPO + "#install", REPO + "/blob/main/README.zh-CN.md#安装"), install=L("Install the skill", "安装 Skill"), see=L("See the 30 apps", "看 30 个 App"),
                 alt=alternate, other=L("简体中文", "English")))
    b.append('<img class="hero" src="{}overview{}.svg" alt="{}" width="1000">'.format(pre, sx, esc(L(
        "How it works: name an app, a fit gate, a blueprint, your own skill, the first unit. The 30 apps sorted into five loops.",
        "怎么运作：说出 App、判断合不合适、蓝图、你自己的 Skill、第一份成品。30 个 App 按五种循环分组。"))))
    b.append('<h2 id="apps">{}</h2>'.format(esc(L("30 apps, 30 workflows", "30 个 App，30 条工作流"))))
    b.append('<p>{}</p>'.format(esc(L("Each card is the workflow your agent runs. Open one for the steps, what it asks once, how it learns and what stays in the app.",
                                      "每张卡就是 agent 实际跑的工作流。点开看具体步骤、它只问一次的问题、怎么越用越懂你、哪些事还留在 App 里。"))))
    b.append('<div class="controls"><input id="q" type="search" placeholder="{}" aria-label="{}">'.format(
        L("Search: podcast, 喜马拉雅, flashcards, receipts…", "搜索：播客、背单词、Kindle、记账…"), L("Search apps", "搜索 App")))
    b.append('<button class="chip" data-loop="all" aria-pressed="true">{}</button>'.format(L("All loops", "全部循环")))
    for key in ORDER:
        b.append('<button class="chip" data-loop="{}" aria-pressed="false">{}</button>'.format(key, esc(LOOPS[key][lang])))
    b.append('<button class="chip" data-region="all" aria-pressed="true">{}</button>'.format(L("All regions", "全部地区")))
    for key in ("CN", "US", "GLOBAL"):
        b.append('<button class="chip" data-region="{}" aria-pressed="false">{}</button>'.format(key, esc(REGION[key][lang])))
    b.append('</div><p class="count"><span id="count">{}</span> {}</p><div class="grid">'.format(len(bps), L("workflows shown", "条工作流")))
    for key in ORDER:
        for bp in [x for x in bps if x["loop"] == key]:
            main, second = names(bp, lang)
            app = bp["app"]
            hay = " ".join([app["name"], app.get("name_local") or "", " ".join(app.get("aliases") or []), app.get("category", ""),
                            tx(bp["job"], "en"), tx(bp["job"], "zh"), tx(bp["behavior"], "en"), tx(bp["behavior"], "zh"),
                            tx(bp["unit"]["name"], "en"), tx(bp["unit"]["name"], "zh"), bp["loop"], LOOPS[bp["loop"]]["zh"]]).lower()
            b.append('<article class="card" id="{id}" data-loop="{loop}" data-region="{region}" data-text="{hay}">'
                     '<a href="apps/{id}.html"><img loading="lazy" src="{pre}cards/{id}{sx}.svg" alt="{alt}" width="480" height="236"></a>'
                     '<p>{behavior}</p></article>'
                     .format(id=bp["id"], loop=bp["loop"], region=app["region"], hay=esc(hay), pre=pre, sx=sx,
                             behavior=esc(clean(tx(bp["behavior"], lang)) + L(".", "。")),
                             alt=esc(L("{}: ", "{}：").format(main + (" (" + second + ")" if second else "")) + " → ".join(stage_label(s, lang) for s in bp["stages"]))))
    b.append("</div>")
    b.append('<h2>{}</h2><pre><code>git clone {}\n# {}</code></pre>'.format(
        L("How do I install it?", "怎么安装"), REPO,
        L("copy skills/anyapp-to-personalagents into your agent's skills folder, then say: turn Ximalaya into my own station",
          "把 skills/anyapp-to-personalagents 放进 agent 的 skills 目录，然后说：把喜马拉雅变成我自己的电台")))
    b.append('<p><a href="{}">{}</a></p>'.format(L(REPO + "#install", REPO + "/blob/main/README.zh-CN.md#安装"), L("Commands for OpenClaw, Hermes Agent, Claude Code, Codex, Cursor and Gemini CLI are in the README.", "OpenClaw、Hermes Agent、Claude Code、Codex、Cursor、Gemini CLI 的安装命令见 README。")))
    items = faq_items(bps)
    b.append("<h2>{}</h2>".format(L("FAQ", "常见问题")))
    for q_en, a_en, q_zh, a_zh in items:
        b.append("<details><summary>{}</summary><p>{}</p></details>".format(esc(q_zh if zh else q_en), esc(a_zh if zh else a_en)))
    b.append('<p><a href="{}/blob/main/{}">{}</a> · <a href="{}/releases">{}</a></p>'.format(REPO, "CHANGELOG.zh-CN.md" if zh else "CHANGELOG.md",
                                                              L("What changed in each version", "每个版本改了什么"), REPO, L("Releases", "发布版本")))
    b.append("<script>{}</script>".format(JS))
    code = {"@type": "SoftwareSourceCode", "name": "AnyApp to Personal Agents", "alternateName": "AnyAPP-to-PersonalAgents",
            "description": desc, "codeRepository": REPO, "programmingLanguage": "Python", "dateModified": today,
            "softwareVersion": version(), "license": "https://opensource.org/licenses/MIT",
            "author": {"@type": "Person", "name": "Yuzhang Zhong", "url": "https://github.com/yuzhang-zhong"},
            "keywords": ["agent skills", "personal agent", "AI agent", "OpenClaw", "Hermes Agent", "Claude Code", "Codex",
                         "app to skill", "SKILL.md"] + ([] if not zh else ["个人智能体", "智能体技能"]),
            "inLanguage": "zh-CN" if zh else "en", "url": canonical}
    faq_ld = {"@type": "FAQPage", "inLanguage": "zh-CN" if zh else "en",
              "mainEntity": [{"@type": "Question", "name": q_zh if zh else q_en,
                              "acceptedAnswer": {"@type": "Answer", "text": a_zh if zh else a_en}}
                             for q_en, a_en, q_zh, a_zh in items]}
    ld = {"@context": "https://schema.org", "@graph": [code, faq_ld]}
    return page_shell(lang, title, desc, canonical, alternate, "\n".join(b), ld, depth=1 if zh else 0)


def llms_txt(bps):
    """A plain-text map of the site for language models, in the llms.txt layout."""
    out = [
        "# AnyAPP-to-PersonalAgents",
        "",
        "> An open-source Agent Skill that turns any app into a skill a personal agent runs for one person. "
        "Instead of operating the app, the agent rebuilds what the app is for: it researches, writes, renders, "
        "remembers and delivers on a rhythm. Ships {} worked blueprints for widely used apps in China and the "
        "United States, a runtime engine with memory, and renderers for audio, pages, flashcards, calendars "
        "and feeds. MIT licence. Works with OpenClaw, Hermes Agent, Claude Code, Codex and any host that reads "
        "SKILL.md.".format(len(bps)),
        "",
        "An app is treated as a loop, not a screen. Five loops cover the catalog: feed, coach, studio, ledger "
        "and guide. A fit gate decides first whether an app should be rebuilt, kept as a companion, reached "
        "through its own connector, or left alone because its value is other people.",
        "",
        "Core goal: " + GOAL["en"],
        "",
        "## Key facts",
        "",
        "- Version {}, MIT licence, Python 3.9 or later with the standard library only".format(version()),
        "- {} blueprints: {} from China, {} from the United States and the rest of the world".format(
            len(bps), sum(1 for bp in bps if bp["app"]["region"] == "CN"),
            sum(1 for bp in bps if bp["app"]["region"] != "CN")),
        "- {} apps left out with a reason and a source: network-bound ones such as WeChat, and apps with an "
        "official MCP server or connector".format(excluded_count()),
        "- Loaded on OpenClaw 2026.12.12 and Hermes Agent 0.19.0; follows the Claude Code and Codex skill layouts",
        "- Site: {}/ (English) and {}/zh/ (Simplified Chinese)".format(BASE, BASE),
        "",
        "## Start here",
        "",
        "- [README]({}/blob/main/README.md): what it is, install commands, the 30 workflows, comparison, FAQ".format(REPO),
        "- [SKILL.md]({}/blob/main/skills/anyapp-to-personalagents/SKILL.md): the procedure an agent follows".format(REPO),
        "- [Blueprint reference]({}/blob/main/skills/anyapp-to-personalagents/references/blueprint.md): "
        "the schema, capabilities and renderers".format(REPO),
        "- [Hosts]({}/blob/main/skills/anyapp-to-personalagents/references/hosts.md): "
        "install paths and what was tested on each host".format(REPO),
        "- [Field test]({}/blob/main/docs/field-test.md): ten requests run by fresh agent sessions, "
        "what went wrong and how it was fixed".format(REPO),
        "- [How the 30 apps were chosen]({}/blob/main/docs/selection.md): usage figures with sources, "
        "and the apps left out".format(REPO),
        "- [README in Simplified Chinese]({}/blob/main/README.zh-CN.md)".format(REPO),
        "- [Changelog]({}/blob/main/CHANGELOG.md): what changed in each version".format(REPO),
        "",
    ]
    for loop in ORDER:
        out += ["## {} loop".format(loop.capitalize()), ""]
        for bp in bps:
            if bp["loop"] == loop:
                app = bp["app"]
                local = " ({})".format(app["name_local"]) if app.get("name_local") else ""
                out.append("- [{}{}]({}/blob/main/docs/apps/{}.md): {}".format(
                    app["name"], local, REPO, bp["id"], clean(tx(bp["behavior"], "en")).rstrip(".")))
        out.append("")
    out += ["## FAQ", ""]
    for q_en, a_en, _, _ in faq_items(bps):
        out += ["### " + q_en, "", a_en, ""]
    out += ["## Optional", "",
            "- [Everything in one file]({}/blob/main/docs/llms-full.txt): this map followed by all 30 app pages in English and Chinese".format(REPO),
            "- [Citation file]({}/blob/main/CITATION.cff)".format(REPO), ""]
    return "\n".join(out)


def llms_full(bps):
    """llms.txt followed by every app page, so a model can read the whole catalog in one fetch."""
    out = [llms_txt(bps).rstrip("\n"), "", "## All {} apps".format(len(bps)), ""]
    for bp in bps:
        for lang in ("en", "zh"):
            out += ["---", "", app_md(bp, bps, lang).rstrip("\n"), ""]
    return "\n".join(out) + "\n"


def main():
    global BASE
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--base-url", default=BASE)
    parser.add_argument("--date", default=date.today().isoformat())
    parser.add_argument("--check", action="store_true", help="write nothing; exit 1 if diagrams or README blocks are stale")
    args = parser.parse_args()
    BASE = args.base_url.rstrip("/")
    bps = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(CATALOG.glob("[a-z0-9]*.json"))]
    bps.sort(key=lambda bp: (ORDER.index(bp["loop"]), {"CN": 0, "US": 1, "GLOBAL": 2}[bp["app"]["region"]], bp["id"]))
    if args.check:
        stale = []
        for lang in ("en", "zh"):
            suffix = ".zh" if lang == "zh" else ""
            wanted = {DOCS / "flows" / "{}{}.svg".format(bp["id"], suffix): flow_svg(bp, lang) for bp in bps}
            wanted[DOCS / "overview{}.svg".format(suffix)] = overview_svg(bps, lang)
            wanted.update({DOCS / "cards" / "{}{}.svg".format(bp["id"], suffix): card_svg(bp, lang) for bp in bps})
            wanted.update({DOCS / "apps" / "{}{}.md".format(bp["id"], suffix): app_md(bp, bps, lang) for bp in bps})
            wanted[DOCS / "llms.txt"] = llms_txt(bps)
            wanted[DOCS / "llms-full.txt"] = llms_full(bps)
            stale += [str(p.relative_to(ROOT)) for p, text in wanted.items()
                      if not p.is_file() or p.read_text(encoding="utf-8") != text]
            readme = ROOT / ("README.zh-CN.md" if lang == "zh" else "README.md")
            if "<!-- flows:start -->\n" + readme_block(bps, lang) + "<!-- flows:end -->" not in readme.read_text(encoding="utf-8"):
                stale.append(readme.name)
        print(json.dumps({"ok": not stale, "stale": stale}))
        raise SystemExit(1 if stale else 0)
    for sub in ("flows", "cards", "apps", "zh/apps"):
        (DOCS / sub).mkdir(parents=True, exist_ok=True)
    urls = []
    for lang in ("en", "zh"):
        suffix = ".zh" if lang == "zh" else ""
        for bp in bps:
            (DOCS / "flows" / "{}{}.svg".format(bp["id"], suffix)).write_text(flow_svg(bp, lang), encoding="utf-8")
            (DOCS / "cards" / "{}{}.svg".format(bp["id"], suffix)).write_text(card_svg(bp, lang), encoding="utf-8")
            (DOCS / "apps" / "{}{}.md".format(bp["id"], suffix)).write_text(app_md(bp, bps, lang), encoding="utf-8")
            rel = "{}apps/{}.html".format("zh/" if lang == "zh" else "", bp["id"])
            (DOCS / rel).write_text(app_page(bp, bps, lang, args.date), encoding="utf-8")
            urls.append(rel)
        (DOCS / "overview{}.svg".format(suffix)).write_text(overview_svg(bps, lang), encoding="utf-8")
        rel = "zh/index.html" if lang == "zh" else "index.html"
        (DOCS / rel).write_text(index_page(bps, lang, args.date), encoding="utf-8")
        urls.append("zh/" if lang == "zh" else "")
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")
    (DOCS / "llms.txt").write_text(llms_txt(bps), encoding="utf-8")
    (DOCS / "llms-full.txt").write_text(llms_full(bps), encoding="utf-8")
    (DOCS / "robots.txt").write_text("User-agent: *\nAllow: /\n\nSitemap: {}/sitemap.xml\n".format(BASE), encoding="utf-8")
    items = "".join("<url><loc>{}/{}</loc><lastmod>{}</lastmod></url>\n".format(BASE, u, args.date) for u in sorted(urls))
    (DOCS / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + items + "</urlset>\n", encoding="utf-8")
    patched = [name for name, lang in (("README.md", "en"), ("README.zh-CN.md", "zh"))
               if patch_readme(ROOT / name, readme_block(bps, lang))]
    print(json.dumps({"ok": True, "apps": len(bps), "pages": len(urls), "readme_patched": patched}))


if __name__ == "__main__":
    main()
