#!/usr/bin/env python3
"""Draw every blueprint as a workflow and build the browsable site.

Reads skills/anyapp-to-personalagents/catalog/*.json and writes:

  docs/flows/<id>.svg, <id>.zh.svg      one workflow card per app
  docs/overview.svg, overview.zh.svg    all apps on one picture, by loop
  docs/index.html, docs/zh/index.html   gallery with search and filters
  docs/apps/<id>.md, <id>.zh.md        one page per app, readable on GitHub
  docs/apps/<id>.html, docs/zh/apps/<id>.html   the same pages for the site
  docs/sitemap.xml, docs/robots.txt, docs/llms.txt, docs/.nojekyll
  README.md, README.zh-CN.md            the block between the flows markers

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
FONT = ("-apple-system,BlinkMacSystemFont,'Segoe UI','PingFang SC','Hiragino Sans GB',"
        "'Microsoft YaHei','Noto Sans CJK SC','WenQuanYi Zen Hei',Roboto,Helvetica,Arial,sans-serif")
LOOPS = {
    "feed": {"color": "#2563eb", "light": "#eff6ff", "en": "Feed", "zh": "信息流",
             "say": {"en": "something new, made for you, on a rhythm",
                     "zh": "按节奏为你做新内容"}},
    "coach": {"color": "#15803d", "light": "#f0fdf4", "en": "Coach", "zh": "教练",
              "say": {"en": "practice that remembers what you got wrong",
                      "zh": "记得你错在哪的练习"}},
    "studio": {"color": "#7e22ce", "light": "#faf5ff", "en": "Studio", "zh": "工作室",
               "say": {"en": "your own files turned into finished work",
                       "zh": "把你自己的文件做成成品"}},
    "ledger": {"color": "#b45309", "light": "#fffbeb", "en": "Ledger", "zh": "账本",
               "say": {"en": "your records, reviewed on a rhythm",
                       "zh": "你的记录，按期回顾"}},
    "guide": {"color": "#be185d", "light": "#fdf2f8", "en": "Guide", "zh": "向导",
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
    "does": {"en": "YOUR AGENT DOES", "zh": "智能体做的事"},
    "feedback": {"en": "Feedback", "zh": "反馈"}, "tunes": {"en": "It tunes", "zh": "会调整"},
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
        out += ("，{} {}" if lang == "zh" else ", {} {}").format(size["default"], word).rstrip()
    return out


def pill(x, y, label, color, fill, size=12):
    w = text_width(label, size) + 20
    return w, ('<rect x="{x}" y="{y}" width="{w}" height="24" rx="12" fill="{fill}" stroke="{c}" stroke-width="1"/>'
               '<text x="{tx}" y="{ty}" font-size="{s}" fill="{c}" font-weight="600" text-anchor="middle">{t}</text>'
               .format(x=round(x, 1), y=y, w=round(w, 1), fill=fill, c=color, tx=round(x + w / 2, 1), ty=y + 16.5,
                       s=size, t=esc(label)))


def flow_svg(bp, lang):
    loop = LOOPS[bp["loop"]]
    color, light = loop["color"], loop["light"]
    W, pad = 1000, 28
    parts = []
    main, second = names(bp, lang)
    # header
    parts.append('<rect x="{p}" y="26" width="6" height="30" rx="3" fill="{c}"/>'.format(p=pad, c=color))
    parts.append('<text x="{x}" y="49" font-size="24" font-weight="700" fill="#111827">{t}</text>'
                 .format(x=pad + 16, t=esc(main)))
    if second:
        parts.append('<text x="{x}" y="49" font-size="16" fill="#6b7280">{t}</text>'
                     .format(x=round(pad + 16 + text_width(main, 24) + 12, 1), t=esc(second)))
    px = W - pad
    for label, c, f in ((bp["unit"]["format"], "#4b5563", "#f9fafb"),
                        (REGION[bp["app"]["region"]][lang], "#4b5563", "#f9fafb"),
                        (loop[lang] + (" loop" if lang == "en" else ""), color, light)):
        w = text_width(label, 12) + 20
        px -= w
        parts.append(pill(px, 28, label, c, f)[1])
        px -= 8
    y = 82
    lines = wrap(clean(tx(bp["behavior"], lang)), W - 2 * pad, 15, 3)
    parts.append(text_block(lines, pad, y, 15, "#374151"))
    y += block_height(lines, 15) + 26
    # three columns
    lw, rw, gap = 236, 236, 30
    mx = pad + lw + gap
    mw = W - 2 * pad - lw - rw - 2 * gap
    rx = mx + mw + gap
    top = y
    for key, x in (("say", pad), ("does", mx), ("get", rx)):
        parts.append('<text x="{x}" y="{y}" font-size="11" font-weight="700" fill="#6b7280" letter-spacing="1">{t}</text>'
                     .format(x=x, y=top, t=esc(UI[key][lang])))
    box_top = top + 12
    ask = wrap("“" + clean(tx(bp["example"]["ask"], lang)) + "”" if lang == "en"
               else "「" + clean(tx(bp["example"]["ask"], lang)) + "」", lw - 28, 13, 9)
    got = wrap(clean(tx(bp["example"]["result"], lang)), rw - 28, 13, 10)
    stages = bp["stages"]
    per_row = 4 if len(stages) > 3 else len(stages)
    bw = (mw - (per_row - 1) * 12) / per_row
    bh, row_gap = 54, 18
    rows = (len(stages) + per_row - 1) // per_row
    mid_h = rows * bh + (rows - 1) * row_gap
    col_h = max(block_height(ask, 13) + 30, block_height(got, 13) + 30, mid_h)
    parts.append('<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="#f3f4f6"/>'
                 .format(x=pad, y=box_top, w=lw, h=round(col_h, 1)))
    parts.append(text_block(ask, pad + 14, box_top + 26, 13, "#111827"))
    parts.append('<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{f}" stroke="{c}" stroke-width="1"/>'
                 .format(x=rx, y=box_top, w=rw, h=round(col_h, 1), f=light, c=color))
    parts.append(text_block(got, rx + 14, box_top + 26, 13, "#111827"))
    # arrows between the columns
    ay = round(box_top + col_h / 2, 1)
    for ax in (pad + lw + 6, mx + mw + 6):
        parts.append('<path d="M{a} {y} h{len}" stroke="{c}" stroke-width="2" marker-end="url(#arrow)"/>'
                     .format(a=ax, y=ay, len=gap - 16, c=color))
    # stage boxes, centred in the column height
    sy = box_top + (col_h - mid_h) / 2
    for i, stage in enumerate(stages):
        row, col = divmod(i, per_row)
        x = mx + col * (bw + 12)
        yy = sy + row * (bh + row_gap)
        parts.append('<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#ffffff" stroke="{c}" stroke-width="1.5"/>'
                     .format(x=round(x, 1), y=round(yy, 1), w=round(bw, 1), h=bh, c=color))
        parts.append('<circle cx="{x}" cy="{y}" r="9" fill="{c}"/><text x="{x}" y="{ty}" font-size="11" font-weight="700" fill="#ffffff" text-anchor="middle">{n}</text>'
                     .format(x=round(x + 2, 1), y=round(yy + 2, 1), ty=round(yy + 6, 1), c=color, n=i + 1))
        label = stage_label(stage, lang)
        size = 13
        while text_width(label, size) > bw - 10 and size > 9:
            size -= 0.5
        needs = " · ".join(stage.get("needs") or [])
        ly = yy + (25 if needs else 32)
        parts.append('<text x="{x}" y="{y}" font-size="{s}" font-weight="600" fill="#111827" text-anchor="middle">{t}</text>'
                     .format(x=round(x + bw / 2, 1), y=round(ly, 1), s=size, t=esc(label)))
        if needs:
            nsize = 10
            while text_width(needs, nsize) > bw - 8 and nsize > 7.5:
                nsize -= 0.5
            parts.append('<text x="{x}" y="{y}" font-size="{s}" fill="#6b7280" text-anchor="middle">{t}</text>'
                         .format(x=round(x + bw / 2, 1), y=round(yy + 42, 1), s=nsize, t=esc(needs)))
        if col < per_row - 1 and i < len(stages) - 1:
            parts.append('<path d="M{a} {y} h6" stroke="{c}" stroke-width="1.5" marker-end="url(#arrow-s)"/>'
                         .format(a=round(x + bw + 1, 1), y=round(yy + bh / 2, 1), c=color))
        elif i < len(stages) - 1:  # wrap to the next row
            x0 = round(x + bw / 2, 1)
            y0 = round(yy + bh, 1)
            x1 = round(mx + bw / 2, 1)
            parts.append('<path d="M{x0} {y0} v{h} H{x1} v{h2}" fill="none" stroke="{c}" stroke-width="1.5" stroke-dasharray="3 3" marker-end="url(#arrow-s)"/>'
                         .format(x0=x0, y0=y0, h=row_gap / 2, x1=x1, h2=row_gap / 2 - 5, c=color))
    y = box_top + col_h + 20
    # feedback strip
    fb = "{}: {}".format(UI["feedback"][lang], clean(tx(bp["feedback"]["signal"], lang)))
    tunes = [clean(tx(t, lang)) for t in bp["feedback"].get("tunes") or []]
    fb_lines = wrap(fb, W - 2 * pad - 50, 13, 2)
    tune_lines = wrap("{}: {}".format(UI["tunes"][lang], ("、" if lang == "zh" else " · ").join(tunes)),
                      W - 2 * pad - 28, 12.5, 2) if tunes else []
    fh = block_height(fb_lines, 13) + (block_height(tune_lines, 12.5) + 8 if tune_lines else 0) + 24
    parts.append('<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#ffffff" stroke="{c}" stroke-width="1.2" stroke-dasharray="5 4"/>'
                 .format(x=pad, y=y, w=W - 2 * pad, h=round(fh, 1), c=color))
    parts.append('<path d="M{x} {y} a6.5 6.5 0 1 1 -3.2 -5.6" fill="none" stroke="{c}" stroke-width="1.8" marker-end="url(#arrow-s)"/>'
                 .format(x=pad + 27, y=y + 19, c=color))
    parts.append(text_block(fb_lines, pad + 36, y + 22, 13, color, "600"))
    if tune_lines:
        parts.append(text_block(tune_lines, pad + 14, round(y + 22 + block_height(fb_lines, 13) + 10, 1), 12.5, "#4b5563"))
    y += fh + 22
    # footer
    sep = "　·　" if lang == "zh" else "  ·  "
    foot = "{}: {}{}{}: {}".format(UI["rhythm"][lang], tx(bp["rhythm"]["default"], lang), sep,
                                   UI["unit"][lang], unit_line(bp, lang))
    parts.append(text_block([foot], pad, y, 12.5, "#374151", "600"))
    y += 20
    stay = wrap("{}: {}".format(UI["stays"][lang], clean(tx(bp["stays_in_app"], lang))), W - 2 * pad, 12, 2)
    parts.append(text_block(stay, pad, y, 12, "#6b7280"))
    y += block_height(stay, 12) + 22
    H = int(y)
    title = ("Workflow: how a personal agent rebuilds {} for one person" if lang == "en"
             else "工作流：personal agent 怎样为一个人重建{}").format(main)
    desc = " → ".join(stage_label(s, lang) for s in stages)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
            'aria-labelledby="t d" font-family="{font}">'
            '<title id="t">{title}</title><desc id="d">{desc}</desc>'
            '<defs><marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
            '<path d="M0 0 L10 5 L0 10 z" fill="{c}"/></marker>'
            '<marker id="arrow-s" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto">'
            '<path d="M0 0 L10 5 L0 10 z" fill="{c}"/></marker></defs>'
            '<rect x="1" y="1" width="{w2}" height="{h2}" rx="16" fill="#ffffff" stroke="#e5e7eb" stroke-width="2"/>'
            '{body}</svg>\n').format(W=W, H=H, font=FONT, title=esc(title), desc=esc(desc), c=color,
                                     w2=W - 2, h2=H - 2, body="".join(parts))


def overview_svg(bps, lang):
    W, pad = 1000, 28
    parts = []
    head = ("30 apps, rebuilt as 30 workflows your personal agent runs" if lang == "en"
            else "30 个 App，重建成 personal agent 自己跑的 30 条工作流")
    sub = ("The agent does not operate the app. It rebuilds the app's loop for one person."
           if lang == "en" else "Agent 不去操作 App，而是为你一个人把它的循环重建出来。")
    parts.append('<text x="{x}" y="50" font-size="25" font-weight="700" fill="#111827">{t}</text>'.format(x=pad, t=esc(head)))
    parts.append('<text x="{x}" y="78" font-size="15" fill="#4b5563">{t}</text>'.format(x=pad, t=esc(sub)))
    steps = (["You name an app", "Fit gate", "Blueprint", "Your own skill", "First unit, same turn", "Your rating tunes the next"]
             if lang == "en" else ["你说一个 App", "适配判断", "行为蓝图", "生成你的 Skill", "当场交付第一份", "你的评分调整下一份"])
    widths = [text_width(s, 13) + 28 for s in steps]
    gap = (W - 2 * pad - sum(widths)) / (len(steps) - 1)
    x, y = pad, 100
    for i, step in enumerate(steps):
        last = i == len(steps) - 1
        parts.append('<rect x="{x}" y="{y}" width="{w}" height="34" rx="17" fill="{f}" stroke="#111827" stroke-width="1.2"/>'
                     '<text x="{tx}" y="{ty}" font-size="13" font-weight="600" fill="{c}" text-anchor="middle">{t}</text>'
                     .format(x=round(x, 1), y=y, w=round(widths[i], 1), f="#111827" if i in (0, 4) else "#ffffff",
                             c="#ffffff" if i in (0, 4) else "#111827", tx=round(x + widths[i] / 2, 1), ty=y + 22, t=esc(step)))
        if not last:
            parts.append('<path d="M{a} {y} h{l}" stroke="#111827" stroke-width="1.5" marker-end="url(#arrow)"/>'
                         .format(a=round(x + widths[i] + 4, 1), y=y + 17, l=round(gap - 12, 1)))
        x += widths[i] + gap
    parts.append('<path d="M{x1} 140 v14 H{x0} v-12" fill="none" stroke="#111827" stroke-width="1.2" stroke-dasharray="4 4" marker-end="url(#arrow)"/>'
                 .format(x1=round(W - pad - widths[-1] / 2, 1), x0=round(pad + widths[0] + gap + widths[1] + gap + widths[2] + gap + widths[3] / 2, 1)))
    cw, cgap = 180, 11
    top = 176
    tallest = 0
    for ci, key in enumerate(ORDER):
        loop = LOOPS[key]
        group = [bp for bp in bps if bp["loop"] == key]
        cx = pad + ci * (cw + cgap)
        say = wrap(loop["say"][lang], cw - 24, 11.5, 2)
        parts.append('<rect x="{x}" y="{y}" width="{w}" height="64" rx="12" fill="{c}"/>'.format(x=cx, y=top, w=cw, c=loop["color"]))
        parts.append('<text x="{x}" y="{y}" font-size="15" font-weight="700" fill="#ffffff">{t}</text>'
                     .format(x=cx + 12, y=top + 24, t=esc("{} · {}".format(loop[lang], len(group)))))
        parts.append(text_block(say, cx + 12, top + 42, 11.5, "#ffffff", gap=1.3))
        yy = top + 74
        for bp in group:
            main, second = names(bp, lang)
            label = main
            if second and text_width(main + "  " + second, 12.5) <= cw - 20:
                label = main
            parts.append('<rect x="{x}" y="{y}" width="{w}" height="28" rx="8" fill="{f}" stroke="{c}" stroke-width="1"/>'
                         .format(x=cx, y=yy, w=cw, f=loop["light"], c=loop["color"]))
            parts.append('<text x="{x}" y="{y}" font-size="12.5" font-weight="600" fill="#111827">{t}</text>'
                         .format(x=cx + 10, y=yy + 18.5, t=esc(label)))
            if second and text_width(main + "  " + second, 12.5) <= cw - 20:
                parts.append('<text x="{x}" y="{y}" font-size="11.5" fill="#6b7280" text-anchor="end">{t}</text>'
                             .format(x=cx + cw - 10, y=yy + 18.5, t=esc(second)))
            yy += 34
        tallest = max(tallest, yy)
    note = ("Left out on purpose: 39 apps whose value is other people, live inventory, payments or a device, or that already have an official connector. WeChat is one."
            if lang == "en" else "有意不收：39 个价值在别人、实时库存、支付或设备上的 App，以及已经有官方连接器的 App。微信就在其中。")
    lines = wrap(note, W - 2 * pad, 12.5, 2)
    parts.append(text_block(lines, pad, tallest + 22, 12.5, "#6b7280"))
    H = int(tallest + 22 + block_height(lines, 12.5) + 22)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
            'aria-labelledby="t" font-family="{font}"><title id="t">{title}</title>'
            '<defs><marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
            '<path d="M0 0 L10 5 L0 10 z" fill="#111827"/></marker></defs>'
            '<rect x="1" y="1" width="{w2}" height="{h2}" rx="16" fill="#ffffff" stroke="#e5e7eb" stroke-width="2"/>{body}</svg>\n'
            ).format(W=W, H=H, font=FONT, title=esc(head), w2=W - 2, h2=H - 2, body="".join(parts))


# ---------------------------------------------------------------- README block

def readme_block(bps, lang):
    zh = lang == "zh"
    suffix = ".zh" if zh else ""
    out = []
    out.append("每张图是一条完整的工作流：你说什么、agent 按哪几步做、你拿到什么、它根据什么反馈调整。点图进入这个 App 的详细页。" if zh else
               "Each picture is one complete workflow: what you say, the steps your agent takes, what you get, and the feedback it learns from. Click a picture for that app's page.")
    for key in ORDER:
        loop = LOOPS[key]
        group = [bp for bp in bps if bp["loop"] == key]
        out.append("")
        out.append("### {}：{}（{} 个）".format(loop["zh"], loop["say"]["zh"], len(group)) if zh
                   else "### {} loop: {} ({} apps)".format(loop["en"], loop["say"]["en"], len(group)))
        for bp in group:
            main, second = names(bp, lang)
            steps = " → ".join(stage_label(s, lang) for s in bp["stages"])
            out.append("")
            out.append("#### {}{}".format(main, (" " + second) if second else ""))
            out.append("")
            alt = ("{} 的工作流：{}".format(main, steps) if zh
                   else "Workflow for {} as a personal agent skill: {}".format(main, steps))
            page = "docs/apps/{}{}.md".format(bp["id"], suffix)
            out.append('<a href="{}"><img src="docs/flows/{}{}.svg" alt="{}" width="100%"></a>'.format(page, bp["id"], suffix, esc(alt)))
            out.append("")
            out.append("{}：{}。{}：`anyapp.py scaffold {} --out SKILLS_DIR{}`".format(
                "步骤", steps, "生成", bp["id"], " --lang zh") if zh else
                "Steps: {}. Generate it: `anyapp.py scaffold {} --out SKILLS_DIR`".format(steps, bp["id"]))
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
:root{--ink:#111827;--mute:#6b7280;--line:#e5e7eb;--bg:#f9fafb}
*{box-sizing:border-box}body{margin:0;font-family:%s;color:var(--ink);background:var(--bg);line-height:1.6}
a{color:#1d4ed8}header,main,footer{max-width:1040px;margin:0 auto;padding:0 20px}
header{padding-top:28px}h1{font-size:1.9rem;line-height:1.25;margin:.2em 0}h2{margin-top:2em}
.lead{font-size:1.1rem;color:#374151}.nav{font-size:.95rem;color:var(--mute)}.nav a{margin-right:14px}
.controls{display:flex;flex-wrap:wrap;gap:8px;margin:18px 0;align-items:center}
.controls input{flex:1 1 240px;padding:10px 12px;border:1px solid var(--line);border-radius:10px;font-size:1rem}
.chip{border:1px solid var(--line);background:#fff;border-radius:999px;padding:6px 14px;cursor:pointer;font-size:.9rem}
.chip[aria-pressed=true]{background:var(--ink);color:#fff;border-color:var(--ink)}
.card{background:#fff;border:1px solid var(--line);border-radius:16px;padding:18px;margin:16px 0}
.card h3{margin:0 0 4px;font-size:1.2rem}.card h3 small{color:var(--mute);font-weight:400;margin-left:8px}
.card p{margin:.3em 0 .8em;color:#374151}.card img,.flow{width:100%%;height:auto;display:block}
.tag{display:inline-block;font-size:.78rem;border-radius:999px;padding:2px 10px;margin-right:6px;border:1px solid currentColor}
ol.steps li{margin:.5em 0}code{background:#f3f4f6;padding:1px 5px;border-radius:5px;font-size:.92em}
pre{background:#111827;color:#f9fafb;padding:14px;border-radius:12px;overflow:auto}pre code{background:none;color:inherit}
table{border-collapse:collapse;width:100%%}td,th{border-bottom:1px solid var(--line);padding:8px;text-align:left;vertical-align:top}
footer{color:var(--mute);font-size:.9rem;padding:40px 20px}.hidden{display:none}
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
<p class="nav"><a href="{home}">{home_label}</a><a href="{repo}">GitHub</a><a href="{alternate}">{other}</a></p>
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
    b = []
    b.append("<h1>{}</h1>".format(esc(L("Turn any app into a skill your personal agent runs", "把任何 App 变成 personal agent 自己跑的 Skill"))))
    b.append('<p class="lead">{}</p>'.format(esc(L(
        "AnyApp to Personal Agents is an open-source agent skill. Your agent does not tap through the app. It rebuilds what the app is for, for one person: it researches, writes, renders, remembers and delivers on a rhythm. Below are 30 widely used apps, each drawn as the workflow the agent runs.",
        "AnyApp to Personal Agents 是一个开源的 Agent Skill。Agent 不去点 App，而是为你一个人把这个 App 的用处重建出来：查资料、写、渲染、记住你、按节奏交付。下面是 30 个高使用量的 App，每个都画成了 agent 实际跑的工作流。"))))
    b.append('<p><strong>{}</strong>{}</p>'.format(esc(L("Core goal: ", "核心目标：")), esc(GOAL[lang])))
    b.append('<img class="flow" src="{}overview{}.svg" alt="{}" width="1000">'.format(pre, ".zh" if zh else "", esc(L("Overview of the 30 apps by loop", "30 个 App 按循环分组的总览"))))
    b.append('<div class="controls"><input id="q" type="search" placeholder="{}" aria-label="{}">'.format(
        L("Search: podcast, 喜马拉雅, flashcards, receipts…", "搜索：播客、背单词、Kindle、记账…"), L("Search apps", "搜索 App")))
    b.append('<button class="chip" data-loop="all" aria-pressed="true">{}</button>'.format(L("All loops", "全部循环")))
    for key in ORDER:
        b.append('<button class="chip" data-loop="{}" aria-pressed="false">{}</button>'.format(key, esc(LOOPS[key][lang])))
    b.append('<button class="chip" data-region="all" aria-pressed="true">{}</button>'.format(L("All regions", "全部地区")))
    for key in ("CN", "US", "GLOBAL"):
        b.append('<button class="chip" data-region="{}" aria-pressed="false">{}</button>'.format(key, esc(REGION[key][lang])))
    b.append('</div><p class="nav"><span id="count">{}</span> {}</p>'.format(len(bps), L("workflows shown", "条工作流")))
    for key in ORDER:
        for bp in [x for x in bps if x["loop"] == key]:
            main, second = names(bp, lang)
            app = bp["app"]
            hay = " ".join([app["name"], app.get("name_local") or "", " ".join(app.get("aliases") or []), app.get("category", ""),
                            tx(bp["job"], "en"), tx(bp["job"], "zh"), tx(bp["behavior"], "en"), tx(bp["behavior"], "zh"),
                            tx(bp["unit"]["name"], "en"), tx(bp["unit"]["name"], "zh"), bp["loop"], LOOPS[bp["loop"]]["zh"]]).lower()
            b.append('<article class="card" id="{id}" data-loop="{loop}" data-region="{region}" data-text="{hay}">'
                     '<h3><a href="apps/{id}.html">{main}</a><small>{second}</small></h3><p>{behavior}</p>'
                     '<a href="apps/{id}.html"><img loading="lazy" src="{pre}flows/{id}{suffix}.svg" alt="{alt}" width="1000"></a></article>'
                     .format(id=bp["id"], loop=bp["loop"], region=app["region"], hay=esc(hay), main=esc(main), second=esc(second),
                             behavior=esc(clean(tx(bp["behavior"], lang)) + L(".", "。")), pre=pre, suffix=".zh" if zh else "",
                             alt=esc(L("Workflow for {}: ", "{} 的工作流：").format(main) + " → ".join(stage_label(s, lang) for s in bp["stages"]))))
    b.append("<h2>{}</h2><pre><code>git clone {}\n# {}</code></pre>".format(
        L("How do I install it?", "怎么安装"), REPO,
        L("copy skills/anyapp-to-personalagents into your agent's skills folder, then say: turn Ximalaya into my own station",
          "把 skills/anyapp-to-personalagents 放进 agent 的 skills 目录，然后说：把喜马拉雅变成我自己的电台")))
    b.append('<p><a href="{}#readme">{}</a></p>'.format(REPO, L("Full instructions for OpenClaw, Hermes Agent, Claude Code and Codex are in the README.", "OpenClaw、Hermes Agent、Claude Code、Codex 的完整安装说明见 README。")))
    items = faq_items(bps)
    b.append("<h2>{}</h2>".format(L("FAQ", "常见问题")))
    for q_en, a_en, q_zh, a_zh in items:
        b.append("<h3>{}</h3><p>{}</p>".format(esc(q_zh if zh else q_en), esc(a_zh if zh else a_en)))
    b.append('<p><a href="{}/blob/main/{}">{}</a></p>'.format(REPO, "CHANGELOG.zh-CN.md" if zh else "CHANGELOG.md",
                                                              L("What changed in each version", "每个版本改了什么")))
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
            "- [Citation file]({}/blob/main/CITATION.cff)".format(REPO), ""]
    return "\n".join(out)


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
            wanted.update({DOCS / "apps" / "{}{}.md".format(bp["id"], suffix): app_md(bp, bps, lang) for bp in bps})
            wanted[DOCS / "llms.txt"] = llms_txt(bps)
            stale += [str(p.relative_to(ROOT)) for p, text in wanted.items()
                      if not p.is_file() or p.read_text(encoding="utf-8") != text]
            readme = ROOT / ("README.zh-CN.md" if lang == "zh" else "README.md")
            if "<!-- flows:start -->\n" + readme_block(bps, lang) + "<!-- flows:end -->" not in readme.read_text(encoding="utf-8"):
                stale.append(readme.name)
        print(json.dumps({"ok": not stale, "stale": stale}))
        raise SystemExit(1 if stale else 0)
    for sub in ("flows", "apps", "zh/apps"):
        (DOCS / sub).mkdir(parents=True, exist_ok=True)
    urls = []
    for lang in ("en", "zh"):
        suffix = ".zh" if lang == "zh" else ""
        for bp in bps:
            (DOCS / "flows" / "{}{}.svg".format(bp["id"], suffix)).write_text(flow_svg(bp, lang), encoding="utf-8")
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
    (DOCS / "robots.txt").write_text("User-agent: *\nAllow: /\n\nSitemap: {}/sitemap.xml\n".format(BASE), encoding="utf-8")
    items = "".join("<url><loc>{}/{}</loc><lastmod>{}</lastmod></url>\n".format(BASE, u, args.date) for u in sorted(urls))
    (DOCS / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + items + "</urlset>\n", encoding="utf-8")
    patched = [name for name, lang in (("README.md", "en"), ("README.zh-CN.md", "zh"))
               if patch_readme(ROOT / name, readme_block(bps, lang))]
    print(json.dumps({"ok": True, "apps": len(bps), "pages": len(urls), "readme_patched": patched}))


if __name__ == "__main__":
    main()
