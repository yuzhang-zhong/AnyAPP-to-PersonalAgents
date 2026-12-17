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
import posixpath
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "skills" / "anyapp-to-personalagents" / "catalog"
DOCS = ROOT / "docs"
REPO = "https://github.com/yuzhang-zhong/AnyAPP-to-PersonalAgents"
RAW = "https://raw.githubusercontent.com/yuzhang-zhong/AnyAPP-to-PersonalAgents/main"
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
    "alert": "快讯", "captions": "上字幕", "card": "做卡片", "care": "求助指引", "day": "看行程",
    "digest": "提炼", "draw": "出画面", "easy": "轻松跑", "heads-up": "提前提醒", "picture": "配图",
    "prep": "准备面试", "quiz": "出小测", "rank": "排序", "shop": "购物清单", "sort": "分类",
    "steelman": "最强反方", "trending": "看热榜", "watched": "记看过",
}
UI = {
    "say": {"en": "YOU SAY", "zh": "你说"}, "get": {"en": "YOU GET", "zh": "你得到"},
    "does": {"en": "HOW YOUR AGENT RUNS IT", "zh": "AGENT 怎么做"},
    "feedback": {"en": "IT LEARNS FROM", "zh": "它从哪里学"}, "tunes": {"en": "It tunes", "zh": "会调整"},
    "rhythm": {"en": "Rhythm", "zh": "节奏"}, "unit": {"en": "One unit", "zh": "一份产出"},
    "stays": {"en": "Stays in the app", "zh": "留在 App 里"},
    "engine": {"en": "ENGINE", "zh": "引擎"}, "you": {"en": "you", "zh": "你"},
    "react": {"en": "you react", "zh": "你的反馈"}, "memory": {"en": "memory", "zh": "记忆"},
    "steers": {"en": "steers the next brief", "zh": "决定下一份"},
    "from": {"en": "Borrowed from", "zh": "借鉴自"},
    "tunes_short": {"en": "Your rating tunes it", "zh": "你的评分会调整它"},
    "legend_gate": {"en": "you confirm", "zh": "你来确认"},
    "legend_back": {"en": "goes back and redoes", "zh": "退回重做"},
    "legend_loop": {"en": "feedback to the engine", "zh": "反馈回到引擎"},
    "legend_when": {"en": "only sometimes", "zh": "有时才做"},
    "legend_repeat": {"en": "repeats until done", "zh": "重复到够为止"},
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


def _runtime():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "anyapp_runtime", ROOT / "skills" / "anyapp-to-personalagents" / "scripts" / "runtime" / "app.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


RUNTIME = _runtime()
ENGINE_SHORT = {
    "feed": {"en": "Recommender", "zh": "推荐系统"},
    "coach": {"en": "Knowledge tracing", "zh": "掌握度追踪"},
    "studio": {"en": "Style bandit", "zh": "风格老虎机"},
    "ledger": {"en": "Anomaly alerts", "zh": "异常提醒"},
    "guide": {"en": "Learning to rank", "zh": "排序学习"},
}
ENGINE_FROM = {
    "feed": {"en": "YouTube · TikTok · Toutiao", "zh": "YouTube · 抖音 · 今日头条"},
    "coach": {"en": "Duolingo · Anki", "zh": "多邻国 · Anki"},
    "studio": {"en": "CapCut · ad testing", "zh": "剪映 · 广告创意测试"},
    "ledger": {"en": "bank and budget apps", "zh": "银行 · 记账 App"},
    "guide": {"en": "Airbnb · Booking", "zh": "Airbnb · Booking"},
}


def engine_of(bp, lang):
    return RUNTIME.describe_engine(bp["loop"], lang)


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


INK, INK2, MUTE, FAINT = "#1b1a17", "#3d3a34", "#625e56", "#6b675f"   # text: every grey passes 4.5:1 on PAPER
DECO = "#a29d92"                                                    # strokes only, never text
LINE, RULE, PAPER = "#e3ddd1", "#cdc6b8", "#f4f1ea"
SERIF = "'Iowan Old Style',Charter,'Source Serif 4','Source Serif Pro',Georgia,Caladea,'Times New Roman',serif"
NEEDS = {"web": {"en": "web search", "zh": "联网搜索"}, "files": {"en": "your files", "zh": "你的文件"},
         "tts": {"en": "speech engine", "zh": "语音合成"}, "ffmpeg": {"en": "ffmpeg", "zh": "ffmpeg"},
         "vision": {"en": "reads images", "zh": "看图"}, "image": {"en": "draws images", "zh": "出图"}}
FORMAT_ZH = {"audio": "音频", "video": "视频", "text": "文字", "page": "页面", "file": "文件", "cards": "卡片"}
MONO = "ui-monospace,'SF Mono',SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace"


ICONS = json.loads((Path(__file__).resolve().parent / "icons.json").read_text(encoding="utf-8"))


def icon_mark(bp, lang):
    """The letter on a monogram tile: the first character of the name the reader sees."""
    main, _ = names(bp, lang)
    return main[:1].upper()


def icon_svg(bp, lang, x, y, size):
    """The app's icon as a rounded tile: a Simple Icons or Arcticons mark where one exists, else a Tabler pictogram of its job."""
    spec = ICONS[bp["id"]]
    r = round(size * 0.23, 1)
    out = ['<rect x="{}" y="{}" width="{}" height="{}" rx="{}" fill="#{}"/>'.format(x, y, size, size, r, spec["hex"])]
    if spec.get("path"):
        inner = size * 0.58
        k = inner / 24
        off = (size - inner) / 2
        out.append('<path transform="translate({:.2f} {:.2f}) scale({:.4f})" d="{}" fill="#ffffff"/>'.format(
            x + off, y + off, k, spec["path"]))
    elif spec.get("body"):
        # A line icon (Arcticons, CC BY-SA 4.0, or Tabler, MIT): white strokes about 3.5% of the tile wide.
        inner = size * (0.66 if spec["source"] == "arcticons" else 0.56)
        k = inner / spec["size"]
        off = (size - inner) / 2
        out.append('<g transform="translate({:.2f} {:.2f}) scale({:.4f})" stroke-width="{:.2f}">{}</g>'.format(
            x + off, y + off, k, max(1.1, size * 0.036) / k, spec["body"]))
    else:
        mark = icon_mark(bp, lang)
        cjk = wide(mark)
        fs = round(size * (0.5 if cjk else 0.56), 1)
        out.append('<text x="{:.1f}" y="{:.1f}" font-size="{}" font-weight="600" fill="#ffffff" text-anchor="middle"{}>{}</text>'.format(
            x + size / 2, y + size / 2 + fs * 0.36, fs, "" if cjk else ' font-family="{}"'.format(SERIF), esc(mark)))
    return "".join(out)


def icon_file(bp, lang):
    """A standalone 64 px icon for the pages."""
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64" role="img" '
            'aria-label="{}" font-family="{}">{}</svg>\n').format(esc(names(bp, lang)[0]), FONT, icon_svg(bp, lang, 0, 0, 64))


def fit_size(text, size, width, floor):
    while text_width(text, size) > width and size > floor:
        size -= 0.5
    return size


def caps(x, y, text, fill=None, size=11, anchor="start", weight="600"):
    """Small tracked capitals, the only label style the diagrams use."""
    return ('<text x="{x}" y="{y}" font-size="{s}" font-weight="{w}" fill="{f}" letter-spacing="1.9"{a}>{t}</text>'
            .format(x=x, y=y, s=size, w=weight, f=fill or MUTE, a=' text-anchor="end"' if anchor == "end" else "",
                    t=esc(text.upper())))


def title_text(x, y, text, size, zh, fill=INK):
    """App names and headlines: a book serif for Latin text, the system sans for Chinese."""
    family = FONT if any(wide(ch) for ch in text) else SERIF
    return ('<text x="{x}" y="{y}" font-size="{s}" font-family="{f}" font-weight="{w}" fill="{c}" letter-spacing="-0.2">{t}</text>'
            .format(x=x, y=y, s=size, f=family, w="600" if family == FONT else "500", c=fill, t=esc(text)))


def hair(x0, x1, y, color=LINE):
    return '<path d="M{a} {y} H{b}" stroke="{c}" stroke-width="1"/>'.format(a=x0, b=x1, y=round(y, 1), c=color)


def frame(W, H, title, desc, body, label="t d"):
    ids = label.split()
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
            'aria-labelledby="{lb}" font-family="{font}">'
            '<title id="{t}">{title}</title>{desc}'
            '<rect width="{W}" height="{H}" rx="16" fill="{paper}"/>'
            '{body}</svg>\n').format(W=W, H=H, lb=label, font=FONT, t=ids[0], title=esc(title),
                                     desc=('<desc id="{}">{}</desc>'.format(ids[1], esc(desc)) if len(ids) > 1 else ""),
                                     paper=PAPER, body=body)


def track(parts, x0, x1, y, labels, notes, label_size=14, note_size=12, note_lines=3, numbers=True, floor=11,
          gates=(), backs=(), back_size=11.5, xs=None):
    """Steps on one hairline: a dot per step (a ring where the person confirms), the label below, an optional
    note under it, and dashed arcs above for the stages that send work back."""
    n = len(labels)
    cw = (x1 - x0) / n
    size = min(fit_size(label, label_size, cw - 16, floor) for label in labels)
    if n > 1:
        last = max(text_width(labels[-1], size), max((text_width(w, 12.5) for w in wrap(notes[-1], cw - 18, note_size, note_lines)), default=0) if notes and notes[-1] else 0)
        cw = (x1 - x0 - last) / (n - 1)
    pos = [round(x0 + i * cw, 1) for i in range(n)]
    if xs is not None:
        xs.extend(p + 3.2 for p in pos)
    parts.append(hair(x0, round(x0 + (n - 1) * cw + 3, 1), y, RULE))
    for k, (a, b, text) in enumerate(backs):
        xa, xb = pos[a] + 3.2, pos[b] + 3.2
        top = y - 22 - 6 * k
        r = min(8, (xa - xb) / 4)
        parts.append('<path d="M{xa} {y0} V{t1} Q{xa} {t} {xa1} {t} H{xb1} Q{xb} {t} {xb} {t1} V{y1}" fill="none" stroke="{c}" '
                     'stroke-width="1.15" stroke-dasharray="3 2.5"/>'.format(
                         xa=xa, y0=round(y - 7, 1), t1=round(top + r, 1), t=round(top, 1), xa1=round(xa - r, 1),
                         xb1=round(xb + r, 1), xb=xb, y1=round(y - 9.5, 1), c=INK2))
        parts.append(arrow_head(xb, round(y - 6.5, 1), "down", INK2, 3))
        if text:
            mid = (xa + xb) / 2
            room = min(max(xa - xb + 140, 200), 2 * (mid - x0 + 6), 2 * (x1 - mid + 6))
            line = (wrap(text, room, back_size, 1) or [text])[0]
            parts.append('<text x="{:.1f}" y="{:.1f}" font-size="{}" font-style="italic" fill="{}" text-anchor="middle">{}</text>'.format(
                (xa + xb) / 2, top - 6, back_size, INK2, esc(line)))
    bottom = y
    for i, label in enumerate(labels):
        x = pos[i]
        if numbers:
            parts.append('<text x="{x}" y="{y}" font-size="10.5" font-family="{mono}" fill="{c}" letter-spacing="0.6">{n:02d}</text>'
                         .format(x=x, y=round(y - 12, 1), mono=MONO, c=FAINT, n=i + 1))
        if i in gates:
            parts.append('<circle cx="{x}" cy="{y}" r="6.2" fill="{p}" stroke="{c}" stroke-width="1.4"/>'
                         '<circle cx="{x}" cy="{y}" r="2.4" fill="{c}"/>'.format(x=round(x + 3.2, 1), y=y, c=INK, p=PAPER))
        else:
            parts.append('<circle cx="{x}" cy="{y}" r="3.2" fill="{c}"/>'.format(x=round(x + 3.2, 1), y=y, c=INK))
        rows, own = [label], size
        if text_width(label, size) > cw - 7:
            if " " in label:
                rows = label.split(" ", 1)
            else:
                own = fit_size(label, size, cw - 7, 9.5)
        ly = round(y + size + 13, 1)
        parts.append(text_block(rows, x, ly, own, INK, "500", gap=1.2))
        ly = round(ly + (len(rows) - 1) * size * 1.2, 1)
        bottom = max(bottom, ly)
        if notes and notes[i]:
            lines = wrap(notes[i], cw - 18, note_size, note_lines)
            parts.append(text_block(lines, x, round(ly + note_size + 8, 1), note_size, MUTE, gap=1.4))
            bottom = max(bottom, ly + 8 + block_height(lines, note_size, 1.4) + note_size)
    return bottom


def graph_shape(bp):
    """Where each stage sits: its column (how many stages must finish first) and whether it hangs under the spine."""
    stages = bp["stages"]
    ids = [s["id"] for s in stages]
    level = {}
    for i, s in enumerate(stages):
        level[s["id"]] = 1 + max((level.get(a, 0) for a in RUNTIME.stage_after(stages, i)), default=0)
    cols = {}
    for s in stages:
        cols.setdefault(level[s["id"]], []).append(s["id"])
    backed = {b["to"] for s in stages for b in RUNTIME.stage_backs(s)} | {s["id"] for s in stages if s.get("back")}
    for col in cols.values():          # the spine takes stages that run every time and stages a back edge touches
        col.sort(key=lambda sid: (bool(stages[ids.index(sid)].get("when")), sid not in backed, ids.index(sid)))
    order = [cols[k] for k in sorted(cols)]
    row = {sid: j for col in order for j, sid in enumerate(col)}
    col_of = {sid: k for k, col in enumerate(order) for sid in col}
    return order, col_of, row


def graph_rows(bp):
    order, _, _ = graph_shape(bp)
    return max(len(c) for c in order)


def dag(parts, bp, lang, x0, x1, y, label_size=14, notes=None, note_size=11.5, note_lines=3, floor=11,
        back_size=11.5, anchors=None, row_gap=None):
    """The stages as a graph. Columns run left to right; stages that can run at the same time stack in one column.
    A ring is a stage where the person confirms, a hollow dashed dot runs only sometimes, a small turn arrow repeats,
    and dashed arcs above go back and redo. Returns the lowest y used."""
    stages = bp["stages"]
    ids = [s["id"] for s in stages]
    by = {s["id"]: s for s in stages}
    order, col_of, row = graph_shape(bp)
    labels = {s["id"]: stage_label(s, lang) for s in stages}
    n = len(order)
    cw = (x1 - x0) / max(n, 1)
    size = min(fit_size(labels[sid], label_size, cw - 16, floor) for col in order for sid in col)
    if n > 1:
        last = max(text_width(labels[sid], size) for sid in order[-1])
        if notes:
            last = max([last] + [text_width(w, note_size) for sid in order[-1]
                                 for w in wrap(notes.get(sid, ""), cw - 18, note_size, note_lines)])
        cw = min((x1 - x0 - last) / (n - 1), (x1 - x0) / max(n - 1, 1))
    colx = [round(x0 + k * cw, 1) for k in range(n)]

    def label_rows(sid):
        text = labels[sid]
        if text_width(text, size) > cw - 16 and " " in text:
            return text.split(" ", 1), size
        if text_width(text, size) > cw - 9:
            return [text], fit_size(text, size, cw - 9, 9.5)
        return [text], size

    def block(sid):
        rows, own = label_rows(sid)
        h = 13 + own + (len(rows) - 1) * own * 1.2
        if notes and notes.get(sid):
            h += 8 + block_height(wrap(notes[sid], cw - 18, note_size, note_lines), note_size, 1.4) + note_size * 0.2
        return h

    pos = {}
    for k, col in enumerate(order):
        yy = y
        for j, sid in enumerate(col):
            pos[sid] = (round(colx[k] + 3.2, 1), round(yy, 1))
            yy += row_gap if row_gap else block(sid) + 20
    sometimes = {sid for sid in ids if by[sid].get("when")}

    def edge(a, b, dashed):
        (xa, ya), (xb, yb) = pos[a], pos[b]
        dash = ' stroke-dasharray="2.5 2.5"' if dashed else ""
        between = [sid for sid, (px, py) in pos.items() if xa + 1 < px < xb - 1 and abs(py - ya) < 0.5]
        if abs(ya - yb) < 0.5 and not between:
            d = "M{} {} H{}".format(xa, ya, xb)
        elif abs(ya - yb) < 0.5:
            dip = round(ya + 9, 1)
            d = "M{xa} {ya} C{xa} {d} {xa} {d} {c1} {d} H{c2} C{xb} {d} {xb} {d} {xb} {yb}".format(
                xa=xa, ya=ya, d=dip, c1=round(xa + 8, 1), c2=round(xb - 8, 1), xb=xb, yb=yb)
        else:
            xm = round(xb - 11, 1)
            r = min(7.0, abs(yb - ya) / 2)
            sg = 1 if yb > ya else -1
            d = "M{xa} {ya} H{h1} Q{xm} {ya} {xm} {v1} V{v2} Q{xm} {yb} {h2} {yb} H{xb}".format(
                xa=xa, ya=ya, h1=round(xm - r, 1), xm=xm, v1=round(ya + sg * r, 1), v2=round(yb - sg * r, 1),
                yb=yb, h2=round(xm + r, 1), xb=xb)
        parts.append('<path d="{}" fill="none" stroke="{}" stroke-width="1"{}/>'.format(d, RULE, dash))

    for i, s in enumerate(stages):
        for a in RUNTIME.stage_after(stages, i):
            edge(a, s["id"], s["id"] in sometimes or a in sometimes)
    # a stage that runs only sometimes and sits on the spine gets a plain bypass underneath
    for sid in sometimes:
        if row[sid]:
            continue
        ins = RUNTIME.stage_after(stages, ids.index(sid))
        outs = [t for t in ids if sid in RUNTIME.stage_after(stages, ids.index(t))]
        if (len(ins) == 1 and len(outs) == 1 and row[ins[0]] == 0 and row[outs[0]] == 0
                and ins[0] not in RUNTIME.stage_after(stages, ids.index(outs[0]))):
            (xa, ya), (xb, yb) = pos[ins[0]], pos[outs[0]]
            dip = round(ya + 9, 1)
            parts.append('<path d="M{xa} {ya} C{xa} {d} {xa} {d} {c1} {d} H{c2} C{xb} {d} {xb} {d} {xb} {yb}" fill="none" '
                         'stroke="{c}" stroke-width="1"/>'.format(xa=xa, ya=ya, d=dip, c1=round(xa + 8, 1),
                                                                 c2=round(xb - 8, 1), xb=xb, yb=yb, c=RULE))
    backs = [(sid, b["to"], clean(tx(b.get("when"), lang))) for sid in ids for b in RUNTIME.stage_backs(by[sid])]
    backs.sort(key=lambda e: pos[e[0]][0] - pos[e[1]][0])
    for k, (a, b, text) in enumerate(backs):
        (xa, ya), (xb, yb) = pos[a], pos[b]
        if abs(xa - xb) < 1:
            xa += 6
        top = min(ya, yb, y) - 22 - (back_size * 2 + 2 if back_size else 7) * k
        r = min(8, (xa - xb) / 4)
        parts.append('<path d="M{xa} {y0} V{t1} Q{xa} {t} {xa1} {t} H{xb1} Q{xb} {t} {xb} {t1} V{y1}" fill="none" stroke="{c}" '
                     'stroke-width="1.15" stroke-dasharray="3 2.5"/>'.format(
                         xa=xa, y0=round(ya - 7, 1), t1=round(top + r, 1), t=round(top, 1), xa1=round(xa - r, 1),
                         xb1=round(xb + r, 1), xb=xb, y1=round(yb - 9.5, 1), c=INK2))
        parts.append(arrow_head(xb, round(yb - 6.5, 1), "down", INK2, 3))
        if text and back_size:
            mid = (xa + xb) / 2
            room = min(max(xa - xb + 120, 180), 2 * (mid - x0 + 6), 2 * (x1 - mid + 6))
            line = (wrap(text, room, back_size, 1) or [text])[0]
            w = text_width(line, back_size)
            parts.append('<rect x="{:.1f}" y="{:.1f}" width="{:.1f}" height="{:.1f}" fill="{}"/>'.format(
                mid - w / 2 - 4, top - 5 - back_size, w + 8, back_size + 3, PAPER))
            parts.append('<text x="{:.1f}" y="{:.1f}" font-size="{}" font-style="italic" fill="{}" text-anchor="middle">{}</text>'.format(
                mid, top - 5, back_size, INK2, esc(line)))
    bottom = y
    for sid in ids:
        x, yy = pos[sid]
        s = by[sid]
        if s.get("repeat"):
            cx, cy = round(x + 9, 1), round(yy - 9, 1)
            parts.append('<path d="M{} {} A6 6 0 1 0 {} {}" fill="none" stroke="{}" stroke-width="1.2"/>'.format(
                round(cx - 6, 1), cy, round(cx, 1), round(cy + 6, 1), INK2))
            parts.append(arrow_head(round(cx - 6, 1), round(cy + 2.5, 1), "down", INK2, 2.6))
        if s.get("gate"):
            dash = ' stroke-dasharray="2 1.6"' if sid in sometimes else ""
            parts.append('<circle cx="{x}" cy="{y}" r="6.2" fill="{p}" stroke="{c}" stroke-width="1.4"{d}/>'
                         '<circle cx="{x}" cy="{y}" r="2.4" fill="{c}"/>'.format(x=x, y=yy, c=INK, p=PAPER, d=dash))
        elif sid in sometimes:
            parts.append('<circle cx="{}" cy="{}" r="4.2" fill="{}" stroke="{}" stroke-width="1.2" stroke-dasharray="2 1.6"/>'.format(
                x, yy, PAPER, INK))
        else:
            parts.append('<circle cx="{}" cy="{}" r="3.2" fill="{}"/>'.format(x, yy, INK))
        rows, own = label_rows(sid)
        lx = round(x - 3.2, 1)
        ly = round(yy + own + 13, 1)
        parts.append(text_block(rows, lx, ly, own, INK if sid not in sometimes else INK2, "500", gap=1.2))
        ly = round(ly + (len(rows) - 1) * own * 1.2, 1)
        bottom = max(bottom, ly)
        if notes and notes.get(sid):
            lines = wrap(notes[sid], cw - 18, note_size, note_lines)
            parts.append(text_block(lines, lx, round(ly + note_size + 8, 1), note_size, MUTE, gap=1.4))
            bottom = max(bottom, ly + 8 + block_height(lines, note_size, 1.4) + note_size)
    if anchors is not None:
        anchors.update(pos)
    return bottom


def graph_ends(bp):
    """Stages nothing waits on, split into the ones that make the unit and the ones that run only sometimes."""
    stages = bp["stages"]
    ids = [s["id"] for s in stages]
    fed = {a for i in range(len(stages)) for a in RUNTIME.stage_after(stages, i)}
    ends = [sid for sid in ids if sid not in fed]
    return [e for e in ends if not stages[ids.index(e)].get("when")], [e for e in ends if stages[ids.index(e)].get("when")]


def gate_back(bp, lang):
    """Indexes of the stages where the person confirms, and the back edges as (from, to, when)."""
    ids = [s["id"] for s in bp["stages"]]
    gates = {i for i, s in enumerate(bp["stages"]) if s.get("gate")}
    backs = [(i, ids.index(b["to"]), clean(tx(b["when"], lang)))
             for i, s in enumerate(bp["stages"]) for b in RUNTIME.stage_backs(s)]
    return gates, backs


def step_marks(stage, bp, lang, html_mode):
    """The gate and back edge of one stage, as a line under its step."""
    zh = lang == "zh"
    labels = {s["id"]: stage_label(s, lang) for s in bp["stages"]}
    bits = []
    gate = stage.get("gate")
    if gate:
        kind = gate["kind"]
        head = (("你来确认" if kind == "taste" else "每次先问你") if zh
                else ("You confirm" if kind == "taste" else "Asks you first, every time"))
        bits.append((head, clean(tx(gate["ask"], lang))))
    if stage.get("when"):
        bits.append(("有时才做" if zh else "Only when", clean(tx(stage["when"], lang))))
    if stage.get("repeat"):
        head = ("重复，最多 {} 轮" if zh else "Repeats, up to {} rounds").format(stage["repeat"].get("max"))
        bits.append((head, ("直到" if zh else "until ") + clean(tx(stage["repeat"]["until"], lang))))
    for back in RUNTIME.stage_backs(stage):
        head = ("退回「{}」" if zh else "Goes back to {}").format(labels[back["to"]])
        bits.append((head, clean(tx(back["when"], lang))))
    if not bits:
        return ""
    sep = "：" if zh else ": "
    if html_mode:
        return "".join('<br><small class="mark"><strong>{}</strong>{}{}</small>'.format(esc(h), sep, esc(t)) for h, t in bits)
    return "\n".join("   - **{}**{}{}".format(h, sep, t) for h, t in bits)


def gate_line(bp, lang):
    zh = lang == "zh"
    asks = [clean(tx(s["gate"]["ask"], lang)) for s in bp["stages"] if s.get("gate")]
    if not zh:
        asks = [a.rstrip(".;") for a in asks]
    return ("　·　" if zh else "  ·  ").join(asks)


def _seed(text):
    h = 2166136261
    for ch in text:
        h = ((h ^ ord(ch)) * 16777619) & 0xFFFFFFFF
    return h


def _rand(seed):
    state = [seed or 1]

    def nxt():
        state[0] = (state[0] * 1103515245 + 12345) & 0x7FFFFFFF
        return state[0] / 0x7FFFFFFF
    return nxt


def glyph(fmt, key, x, y, w, h):
    """A small ink drawing of what one unit is: a waveform, a filmstrip, a page, a note, a deck or a file."""
    r = _rand(_seed(key))
    out = []
    ink, soft, paper = INK, RULE, "#fbfaf6"
    if fmt == "audio":
        n, gap = 24, 2.2
        bw = (w - gap * (n - 1)) / n
        import math
        phase = r() * 6
        for i in range(n):
            t = i / (n - 1)
            amp = 0.25 + 0.75 * abs(math.sin(phase + t * 5.2)) * (0.55 + 0.45 * r()) * math.sin(math.pi * (0.08 + 0.84 * t))
            bh = max(4, h * amp)
            out.append('<rect x="{:.1f}" y="{:.1f}" width="{:.1f}" height="{:.1f}" rx="{:.1f}" fill="{}"/>'.format(
                x + i * (bw + gap), y + (h - bh) / 2, bw, bh, bw / 2, ink if i % 7 != 3 else soft))
    elif fmt == "video":
        out.append('<rect x="{}" y="{}" width="{}" height="{}" rx="6" fill="{}"/>'.format(x, y + 4, w, h - 8, ink))
        for i in range(9):
            hx = x + 7 + i * (w - 14) / 8.5
            for hy in (y + 9, y + h - 13):
                out.append('<rect x="{:.1f}" y="{}" width="5" height="4" rx="1" fill="{}"/>'.format(hx, hy, paper))
        fw = (w - 20) / 3
        for i in range(3):
            fx = x + 6 + i * (fw + 4)
            out.append('<rect x="{:.1f}" y="{}" width="{:.1f}" height="{}" rx="2" fill="{}"/>'.format(fx, y + 17, fw, h - 34, "#e9e4d9" if i != 1 else paper))
        cx, cy = x + w / 2, y + h / 2
        out.append('<path d="M{:.1f} {:.1f} L{:.1f} {:.1f} L{:.1f} {:.1f} Z" fill="{}"/>'.format(cx - 5, cy - 7, cx + 8, cy, cx - 5, cy + 7, ink))
    elif fmt in ("page", "file"):
        pw, ph = h * 0.78, h
        px = x + w - pw - 4
        out.append('<rect x="{:.1f}" y="{:.1f}" width="{:.1f}" height="{:.1f}" rx="3" fill="#e9e4d9"/>'.format(px - 14, y + 6, pw, ph - 6))
        if fmt == "file":
            f = 12
            out.append('<path d="M{a:.1f} {b:.1f} H{c:.1f} L{d:.1f} {e:.1f} V{g:.1f} H{a:.1f} Z" fill="{p}" stroke="{i}" stroke-width="1.2"/>'.format(
                a=px, b=y, c=px + pw - f, d=px + pw, e=y + f, g=y + ph, p=paper, i=ink))
            out.append('<path d="M{:.1f} {:.1f} V{:.1f} H{:.1f}" fill="none" stroke="{}" stroke-width="1.2"/>'.format(px + pw - f, y, y + f, px + pw, ink))
        else:
            out.append('<rect x="{:.1f}" y="{:.1f}" width="{:.1f}" height="{:.1f}" rx="3" fill="{}" stroke="{}" stroke-width="1.2"/>'.format(px, y, pw, ph, paper, ink))
            out.append('<rect x="{:.1f}" y="{:.1f}" width="{:.1f}" height="{:.1f}" rx="1.5" fill="#e9e4d9"/>'.format(px + 8, y + 10, pw - 16, ph * 0.26))
        ly = y + (ph * 0.26 + 20 if fmt == "page" else 22)
        out.append('<rect x="{:.1f}" y="{:.1f}" width="{:.1f}" height="2.6" rx="1.3" fill="{}"/>'.format(px + 8, ly, (pw - 16) * 0.7, ink))
        ly += 9
        while ly < y + ph - 9:
            out.append('<rect x="{:.1f}" y="{:.1f}" width="{:.1f}" height="2" rx="1" fill="{}"/>'.format(px + 8, ly, (pw - 16) * (0.55 + 0.45 * r()), soft))
            ly += 6.5
    elif fmt == "cards":
        cw, ch = h * 0.72, h * 0.92
        cx = x + w - cw / 2 - 18
        for k, ang in enumerate((-12, -4, 6)):
            fill = paper if k == 2 else "#e9e4d9"
            out.append('<g transform="rotate({} {:.1f} {:.1f})"><rect x="{:.1f}" y="{:.1f}" width="{:.1f}" height="{:.1f}" rx="5" fill="{}" stroke="{}" stroke-width="1.2"/></g>'.format(
                ang, cx, y + ch, cx - cw / 2, y + 4, cw, ch, fill, ink if k == 2 else soft))
        out.append('<g transform="rotate(6 {:.1f} {:.1f})"><rect x="{:.1f}" y="{:.1f}" width="{:.1f}" height="3" rx="1.5" fill="{}"/>'
                   '<rect x="{:.1f}" y="{:.1f}" width="{:.1f}" height="2" rx="1" fill="{}"/></g>'.format(
                       cx, y + ch, cx - cw / 2 + 9, y + ch / 2 - 2, cw - 18, ink, cx - cw / 2 + 15, y + ch / 2 + 7, cw - 30, soft))
    else:
        rows = 7
        lh = h / rows
        out.append('<rect x="{:.1f}" y="{:.1f}" width="3" height="{:.1f}" rx="1.5" fill="{}"/>'.format(x + 14, y + 2, h - 6, ink))
        for i in range(rows):
            lw = (w - 28) * ((0.92 if i == 0 else 0.5 + 0.48 * r()) if i < rows - 1 else 0.38)
            out.append('<rect x="{:.1f}" y="{:.1f}" width="{:.1f}" height="{}" rx="1.2" fill="{}"/>'.format(
                x + 26, y + 3 + i * lh, lw, 3 if i == 0 else 2.2, ink if i == 0 else soft))
    return "".join(out)



def arrow_head(x, y, direction, color=INK, size=5):
    """A small filled triangle pointing right, left, up or down, its tip at x, y."""
    dx, dy = {"right": (-1, 0), "left": (1, 0), "up": (0, 1), "down": (0, -1)}[direction]
    bx, by = x + dx * size * 1.6, y + dy * size * 1.6
    px, py = -dy * size, dx * size
    return '<path d="M{:.1f} {:.1f} L{:.1f} {:.1f} L{:.1f} {:.1f} Z" fill="{}"/>'.format(
        x, y, bx + px, by + py, bx - px, by - py, color)


def loop_diagram(parts, bp, lang, x0, x1, y):
    """The workflow as a graph: engine, stages with their gates and back edges, unit, you, and the feedback edge."""
    zh = lang == "zh"
    stages = bp["stages"]
    ew, eh = 136, 52
    parts.append('<rect x="{}" y="{}" width="{}" height="{}" rx="10" fill="none" stroke="{}" stroke-width="1.3"/>'
                 .format(x0, round(y - eh / 2, 1), ew, eh, INK))
    parts.append(caps(x0 + 13, round(y - 7, 1), UI["engine"][lang], MUTE, size=9.5))
    name = ENGINE_SHORT[bp["loop"]][lang]
    parts.append(title_text(x0 + 13, round(y + 15, 1), name, fit_size(name, 16, ew - 24, 11), zh))
    ux = x1 - 140
    sx0, sx1 = x0 + ew + 30, ux - 36
    parts.append('<path d="M{} {} H{}" stroke="{}" stroke-width="1"/>'.format(x0 + ew, y, sx0 - 9, RULE))
    parts.append(arrow_head(sx0 - 8, y, "right", DECO, 3.5))
    notes = {s["id"]: clean(tx(s["gate"]["ask"], lang)) for s in stages if s.get("gate")}
    for s in stages:
        if s.get("repeat"):
            add = ("最多 {} 轮" if zh else "up to {} rounds").format(s["repeat"].get("max"))
            notes[s["id"]] = (notes[s["id"]] + ("；" if zh else "; ") + add) if s["id"] in notes else add
        if s.get("when"):
            add = "有时才做" if zh else "only sometimes"
            notes[s["id"]] = (notes[s["id"]] + ("；" if zh else "; ") + add) if s["id"] in notes else add
    anchors = {}
    bottom = dag(parts, bp, lang, sx0, sx1, y, label_size=14, notes=notes, note_size=11.5, note_lines=3, floor=12.5,
                 back_size=11.5, anchors=anchors)
    makers, _ = graph_ends(bp)
    for i, s in enumerate(stages):
        if not RUNTIME.stage_after(stages, i) and abs(anchors[s["id"]][1] - y) > 0.5:
            rx, ry = anchors[s["id"]]
            xm = sx0 - 22
            parts.append('<path d="M{} {} Q{} {} {} {} V{} Q{} {} {} {} H{}" fill="none" stroke="{}" stroke-width="1"{}/>'.format(
                xm - 7, y, xm, y, xm, y + 7, ry - 7, xm, ry, xm + 7, ry, rx, RULE,
                ' stroke-dasharray="2.5 2.5"' if s.get("when") else ""))
    gw, gh = 68, 42
    gx = ux
    for sid in makers:
        ex_, ey_ = anchors[sid]
        if abs(ey_ - y) < 0.5:
            parts.append('<path d="M{} {} H{}" stroke="{}" stroke-width="1"/>'.format(ex_, y, gx - 8, RULE))
        else:
            xm = gx - 22
            parts.append('<path d="M{} {} H{} Q{} {} {} {} V{} Q{} {} {} {} H{}" fill="none" stroke="{}" stroke-width="1"/>'.format(
                ex_, ey_, xm - 7, xm, ey_, xm, ey_ - 7, y + 7, xm, y, xm + 7, y, gx - 8, RULE))
    parts.append(arrow_head(gx - 6, y, "right", DECO, 3.5))
    parts.append(glyph(bp["unit"]["format"], bp["id"], gx, round(y - gh / 2, 1), gw, gh))
    unit = tx(bp["unit"]["name"], lang)
    for k, line in enumerate(wrap(unit, 104, 12.5, 2)):
        parts.append('<text x="{:.1f}" y="{:.1f}" font-size="12.5" font-weight="500" fill="{}" text-anchor="middle">{}</text>'.format(
            gx + gw / 2, y + gh / 2 + 19 + k * 16, INK2, esc(line)))
    yx = x1 - 14
    parts.append('<path d="M{} {} H{}" stroke="{}" stroke-width="1"/>'.format(gx + gw + 6, y, yx - 20, RULE))
    parts.append(arrow_head(yx - 17, y, "right", DECO, 3.5))
    parts.append('<circle cx="{}" cy="{}" r="14" fill="{}"/>'.format(yx, y, INK))
    parts.append('<text x="{}" y="{}" font-size="{}" font-weight="600" fill="{}" text-anchor="middle">{}</text>'.format(
        yx, round(y + 4.5, 1), 12 if zh else 11, PAPER, UI["you"][lang]))
    bottom = max(bottom, y + gh / 2 + 19 + 16)
    ay = round(bottom + 30, 1)
    ex = x0 + ew / 2
    r = 12
    parts.append('<path d="M{yx} {a} V{b} Q{yx} {ay} {c} {ay} H{d} Q{ex} {ay} {ex} {e} V{f}" fill="none" stroke="{ink}" '
                 'stroke-width="1.3"/>'.format(yx=yx, a=y + 14, b=ay - r, ay=ay, c=yx - r, d=ex + r, ex=ex, e=ay - r,
                                              f=round(y + eh / 2 + 7, 1), ink=INK))
    parts.append(arrow_head(ex, round(y + eh / 2 + 1, 1), "up", INK, 4.2))
    tunes = [clean(tx(t, lang)) for t in bp["feedback"].get("tunes") or []][:2]
    label = "{}{}{}".format(UI["tunes_short"][lang], "：" if zh else ": ", ("、" if zh else ", ").join(tunes))
    span = yx - ex - 60
    line = (wrap(label, span, 12, 1) or [label])[0]
    w = text_width(line, 12)
    mid = ex + (yx - ex) / 2
    parts.append('<rect x="{:.1f}" y="{:.1f}" width="{:.1f}" height="18" fill="{}"/>'.format(mid - w / 2 - 10, ay - 9, w + 20, PAPER))
    parts.append('<text x="{:.1f}" y="{:.1f}" font-size="12" fill="{}" text-anchor="middle">{}</text>'.format(mid, ay + 4, INK2, esc(line)))
    # legend
    ly = ay + 34
    lx = x0
    parts.append('<circle cx="{}" cy="{}" r="5.2" fill="{}" stroke="{}" stroke-width="1.3"/><circle cx="{}" cy="{}" r="2" fill="{}"/>'.format(
        lx + 5, ly - 4, PAPER, INK, lx + 5, ly - 4, INK))
    t1 = UI["legend_gate"][lang]
    parts.append('<text x="{}" y="{}" font-size="11.5" fill="{}">{}</text>'.format(lx + 17, ly, MUTE, esc(t1)))
    lx2 = lx + 17 + text_width(t1, 11.5) + 26
    parts.append('<path d="M{} {} h22" stroke="{}" stroke-width="1.15" stroke-dasharray="3 2.5"/>'.format(lx2, ly - 4, INK2))
    t2 = UI["legend_back"][lang]
    parts.append('<text x="{}" y="{}" font-size="11.5" fill="{}">{}</text>'.format(lx2 + 30, ly, MUTE, esc(t2)))
    lx3 = lx2 + 30 + text_width(t2, 11.5) + 26
    parts.append('<path d="M{} {} h22" stroke="{}" stroke-width="1.3"/>'.format(lx3, ly - 4, INK))
    t3 = UI["legend_loop"][lang]
    parts.append('<text x="{}" y="{}" font-size="11.5" fill="{}">{}</text>'.format(lx3 + 30, ly, MUTE, esc(t3)))
    lx4 = lx3 + 30 + text_width(t3, 11.5) + 26
    if any(st.get("when") for st in stages):
        parts.append('<circle cx="{}" cy="{}" r="4.2" fill="{}" stroke="{}" stroke-width="1.2" stroke-dasharray="2 1.6"/>'.format(
            lx4 + 5, ly - 4, PAPER, INK))
        t4 = UI["legend_when"][lang]
        parts.append('<text x="{}" y="{}" font-size="11.5" fill="{}">{}</text>'.format(lx4 + 17, ly, MUTE, esc(t4)))
        lx4 += 17 + text_width(t4, 11.5) + 26
    if any(st.get("repeat") for st in stages):
        cx, cy = lx4 + 6, ly - 4
        parts.append('<path d="M{} {} A6 6 0 1 0 {} {}" fill="none" stroke="{}" stroke-width="1.2"/>'.format(cx - 6, cy, cx, cy + 6, INK2))
        parts.append(arrow_head(cx - 6, cy + 2.5, "down", INK2, 2.6))
        parts.append('<text x="{}" y="{}" font-size="11.5" fill="{}">{}</text>'.format(lx4 + 18, ly, MUTE, esc(UI["legend_repeat"][lang])))
    return ly + 6


def engine_strip(parts, bp, lang, x0, x1, y):
    """What the engine is, where it comes from, and its steps in a row."""
    zh = lang == "zh"
    eng = engine_of(bp, lang)
    parts.append(caps(x0, round(y, 1), UI["engine"][lang]))
    head = eng["name"]
    parts.append(title_text(x0, round(y + 34, 1), head, 22, zh))
    src = "{}{}{}".format(UI["from"][lang], "：" if zh else " ", eng["from"])
    src_lines = wrap(src, x1 - x0, 13, 2)
    parts.append(text_block(src_lines, x0, round(y + 58, 1), 13, MUTE, gap=1.45))
    steps = eng["steps"]
    n = len(steps)
    gap = 26
    cw = (x1 - x0 - gap * (n - 1)) / n
    yy = y + 58 + block_height(src_lines, 13, 1.45) + 26
    tallest = 0
    for i, step in enumerate(steps):
        x = round(x0 + i * (cw + gap), 1)
        text = step["text"]
        if "：" in text:
            title, body = text.split("：", 1)
        elif ": " in text:
            title, body = text.split(": ", 1)
        else:
            title, body = step["id"], text
        parts.append('<text x="{}" y="{}" font-size="10.5" font-family="{}" fill="{}">{:02d}</text>'.format(x, round(yy, 1), MONO, FAINT, i + 1))
        parts.append('<text x="{}" y="{}" font-size="13.5" font-weight="600" fill="{}">{}</text>'.format(round(x + 24, 1), round(yy, 1), INK, esc(title)))
        lines = wrap(body[:1].upper() + body[1:] if not zh else body, cw, 12.5, 4)
        parts.append(text_block(lines, x, round(yy + 22, 1), 12.5, INK2, gap=1.45))
        tallest = max(tallest, 22 + block_height(lines, 12.5, 1.45))
    learns = wrap(("它从这些学习：" if zh else "It learns from: ") + eng["learns"].replace("`", ""), x1 - x0, 12.5, 2)
    parts.append(text_block(learns, x0, round(yy + tallest + 20, 1), 12.5, MUTE, gap=1.45))
    return yy + tallest + 20 + block_height(learns, 12.5, 1.45)


def native_title(bp, lang):
    if not bp.get("native"):
        return ENGINE_SHORT[bp["loop"]][lang]
    return "{}{}{}".format(tx(bp["native"]["name"], lang), " · " if lang != "zh" else "　·　", ENGINE_SHORT[bp["loop"]][lang])


def native_lines(bp, lang, width):
    if not bp.get("native"):
        return []
    return wrap(clean(tx(bp["native"]["does"], lang)), width, 12.5, 4) + [""] + wrap(clean(tx(bp["native"]["here"], lang)), width, 12.5, 4)


def flow_svg(bp, lang):
    """One app as a workflow graph: header with icon, the graph, then what you say, what you get and the engine."""
    zh = lang == "zh"
    W, pad = 1000, 48
    parts = []
    main, second = names(bp, lang)
    head = [LOOPS[bp["loop"]][lang] + ("" if zh else " loop"), ENGINE_SHORT[bp["loop"]][lang]]
    if bp.get("native"):
        head = [LOOPS[bp["loop"]][lang] + ("" if zh else " loop"), tx(bp["native"]["name"], lang)]
    parts.append(caps(pad, 56, "  ·  ".join(head), INK2))
    tail = [REGION[bp["app"]["region"]][lang]]
    if zh and second:
        tail.insert(0, second)
    parts.append(caps(W - pad, 56, "  ·  ".join(tail), FAINT, anchor="end", weight="500"))
    parts.append(icon_svg(bp, lang, pad, 78, 56))
    tx0 = pad + 74
    parts.append(title_text(tx0, 112, main, fit_size(main, 38, 760, 26), zh))
    line = "{}{}{}".format(unit_line(bp, lang), "　·　" if zh else "  ·  ", tx(bp["rhythm"]["default"], lang))
    parts.append('<text x="{}" y="134" font-size="14" fill="{}">{}</text>'.format(tx0, MUTE, esc(line[:1].upper() + line[1:] if not zh else line)))
    lines = wrap(clean(tx(bp["behavior"], lang)), W - 2 * pad, 16, 2)
    parts.append(text_block(lines, pad, 178, 16, INK2, gap=1.5))
    y = 178 + block_height(lines, 16, 1.5) + 18
    parts.append(hair(pad, W - pad, y))
    gates, backs = gate_back(bp, lang)
    y = loop_diagram(parts, bp, lang, pad, W - pad, round(y + 96, 1)) + 26
    parts.append(hair(pad, W - pad, y))
    y += 36
    gap = 36
    cw = (W - 2 * pad - 2 * gap) / 3
    ask = clean(tx(bp["example"]["ask"], lang))
    ask = ("「" + ask + "」") if zh else ("“" + ask + "”")
    eng = engine_of(bp, lang)
    steps = " → ".join(st["text"].split("：", 1)[0] if "：" in st["text"] else st["text"].split(": ", 1)[0] for st in eng["steps"])
    cols = [
        (UI["say"][lang], wrap(ask, cw, 16 if not zh else 15, 6), 16 if not zh else 15, INK, None, True),
        (UI["get"][lang], wrap(clean(tx(bp["example"]["result"], lang)), cw, 14, 7), 14, INK2, None, False),
        (UI["engine"][lang], wrap(native_title(bp, lang), cw, 15, 2), 15, INK,
         native_lines(bp, lang, cw) + [""] + wrap(steps, cw, 12.5, 2), False),
    ]
    tallest = 0
    for i, (head, body, size, fill, extra, serif) in enumerate(cols):
        x = round(pad + i * (cw + gap), 1)
        parts.append(caps(x, round(y, 1), head))
        block = text_block(body, x, round(y + 30, 1), size, fill, "600" if i == 2 else "400", gap=1.5)
        if serif and not zh:
            block = '<g font-family="{}" font-style="italic">{}</g>'.format(SERIF, block)
        parts.append(block)
        h = 30 + block_height(body, size, 1.5)
        if extra:
            parts.append(text_block(extra, x, round(y + h + 14, 1), 12.5, MUTE, gap=1.5))
            h += 14 + block_height(extra, 12.5, 1.5)
        tallest = max(tallest, h)
    H = int(y + tallest + 40)
    body = "".join(parts)
    title = ("Workflow: how a personal agent rebuilds {} for one person" if not zh
             else "工作流：personal agent 怎样为一个人重建{}").format(main)
    desc = " → ".join(stage_label(s, lang) for s in bp["stages"])
    return frame(W, H, title, desc, body)


def card_svg(bp, lang):
    """A small card for the README gallery: icon, app, the app's own ranking idea, and the workflow in its real shape."""
    zh = lang == "zh"
    W, H, pad = 480, 300, 28
    parts = []
    main, second = names(bp, lang)
    native = tx(bp["native"]["name"], lang) if bp.get("native") else ENGINE_SHORT[bp["loop"]][lang]
    tail = [REGION[bp["app"]["region"]][lang]]
    if zh and second:
        tail.insert(0, second)
    right = "  ·  ".join(tail)
    room = W - 2 * pad - text_width(right, 10.5) - 24
    parts.append(caps(pad, 40, (wrap(native, room, 10.5, 1) or [native])[0], INK2, size=10.5))
    parts.append(caps(W - pad, 40, right, FAINT, anchor="end", weight="500", size=10.5))
    parts.append(icon_svg(bp, lang, pad, 58, 46))
    tx0 = pad + 60
    parts.append(title_text(tx0, 88, main, fit_size(main, 30, W - tx0 - pad, 20), zh))
    unit = tx(bp["unit"]["name"], lang)
    rhythm = tx(bp["rhythm"]["default"], lang)
    sub = "{}{}{}".format(unit[:1].upper() + unit[1:] if not zh else unit, "　·　" if zh else "  ·  ", rhythm)
    parts.append(text_block(wrap(sub, W - tx0 - pad, 13, 1), tx0, 108, 13, MUTE))
    two = graph_rows(bp) > 1
    nback = sum(len(RUNTIME.stage_backs(st)) for st in bp["stages"])
    dag(parts, bp, lang, pad, W - pad, (172 if two else 186) + (12 if nback > 1 else 0), label_size=12.5, floor=11, back_size=10.5, row_gap=40)
    ask = gate_line(bp, lang)
    if ask:
        parts.append('<circle cx="{}" cy="270" r="4.6" fill="{}" stroke="{}" stroke-width="1.2"/><circle cx="{}" cy="270" r="1.8" fill="{}"/>'.format(
            pad + 5, PAPER, INK, pad + 5, INK))
        line = (wrap(ask, W - 2 * pad - 18, 12, 1) or [ask])[0]
        parts.append('<text x="{}" y="274" font-size="12" fill="{}">{}</text>'.format(pad + 17, INK2, esc(line)))
    title = ("{}: one component of a personal agent" if not zh else "{}：personal agent 的一个组件").format(main)
    desc = " → ".join(stage_label(s, lang) for s in bp["stages"])
    return frame(W, H, title, desc, "".join(parts))


def overview_svg(bps, lang):
    """The hero: one line on what happens, the five steps, and all 30 apps by loop."""
    zh = lang == "zh"
    W, pad = 1000, 52
    parts = []
    parts.append(caps(pad, 64, ("Agent Skill  ·  Open source  ·  MIT" if not zh else "Agent Skill  ·  开源  ·  MIT"), INK2))
    parts.append(caps(W - pad, 64, ("30 apps  ·  5 loops" if not zh else "30 个 App  ·  5 种循环"), FAINT, anchor="end", weight="500"))
    head = ("Turn any app into a component of your personal agent." if not zh
            else "把任何 App 变成你的 personal agent 的一个组件。")
    sub = ("Name an app and your agent makes its own version for you, from public sources and your own files." if not zh
           else "说出一个 App，你的 agent 用公开资料和你自己的文件，为你做一个自己的版本。")
    parts.append(title_text(pad, 122, head, fit_size(head, 40, W - 2 * pad, 26) if zh else fit_size(head, 42, (W - 2 * pad) / 0.94, 28), zh))
    parts.append('<text x="{x}" y="158" font-size="16.5" fill="{m}">{t}</text>'.format(x=pad, m=MUTE, t=esc(sub)))
    steps = (["Name an app", "Blueprint", "Your own skill", "You confirm", "It learns"] if not zh
             else ["说一个 App", "行为蓝图", "你的 Skill", "你来确认", "它会学习"])
    notes = (["“Turn Ximalaya into my station”", "stages, checks and the steps that go back", "SKILL.md, engine, memory",
              "only where your taste matters", "from your ratings and every redo"] if not zh
             else ["「把喜马拉雅变成我的电台」", "步骤、确认点和会退回的环节", "SKILL.md、引擎、记忆",
                   "只在需要你判断的地方", "从你的评分和每次返工里学"])
    bottom = track(parts, pad, W - pad, 236, steps, notes, label_size=15, note_size=12.5, note_lines=2, numbers=False,
                   gates={3}, backs=[(4, 1, "a redo becomes a lesson" if not zh else "返工变成经验")], back_size=11.5)
    y = bottom + 36
    parts.append(hair(pad, W - pad, y))
    y += 42
    gap = 24
    cw = (W - 2 * pad - 4 * gap) / 5
    tallest = y
    for ci, key in enumerate(ORDER):
        loop = LOOPS[key]
        group = [bp for bp in bps if bp["loop"] == key]
        x = round(pad + ci * (cw + gap), 1)
        parts.append(title_text(x, round(y, 1), loop[lang] + ("" if zh else " loop"), 19 if not zh else 17, zh))
        parts.append('<text x="{x}" y="{y}" font-size="11.5" font-family="{mono}" fill="{f}" text-anchor="end">{n:02d}</text>'
                     .format(x=round(x + cw, 1), y=round(y, 1), mono=MONO, f=FAINT, n=len(group)))
        eng = ENGINE_SHORT[key][lang]
        parts.append('<text x="{x}" y="{y}" font-size="12.5" font-family="{serif}" font-style="italic" fill="{c}">{t}</text>'
                     .format(x=x, y=round(y + 22, 1), serif=SERIF if not zh else FONT, c=INK2, t=esc(eng)))
        say = wrap(loop["say"][lang], cw, 12, 2)
        parts.append(text_block(say, x, round(y + 44, 1), 12, MUTE, gap=1.45))
        yy = y + 44 + block_height(say, 12, 1.45) + 14
        parts.append(hair(x, round(x + cw, 1), yy, RULE))
        yy += 24
        for bp in group:
            main, _ = names(bp, lang)
            ms = fit_size(main, 13.5, cw - 28, 11)
            parts.append(icon_svg(bp, lang, x, round(yy - 15, 1), 20))
            parts.append('<text x="{x}" y="{y}" font-size="{s}" font-weight="500" fill="{ink}">{t}</text>'
                         .format(x=round(x + 28, 1), y=round(yy, 1), s=ms, ink=INK, t=esc(main)))
            yy += 30
        tallest = max(tallest, yy)
    note = ("Left out on purpose: {} apps whose value is other people, live stock or payments, or that already have an official connector, WeChat among them."
            .format(excluded_count()) if not zh else
            "有意不收：{} 个价值在别人、实时库存或支付上的 App，以及已经有官方连接器的 App，微信就在其中。".format(excluded_count()))
    lines = wrap(note, W - 2 * pad, 12, 2)
    parts.append(hair(pad, W - pad, tallest + 2))
    parts.append(text_block(lines, pad, round(tallest + 30, 1), 12, FAINT))
    H = int(tallest + 30 + block_height(lines, 12) + 38)
    return frame(W, H, head, sub, "".join(parts))



# ---------------------------------------------------------------- README block

def readme_block(bps, lang):
    """The README gallery: one small card per app, three to a row, grouped by loop."""
    zh = lang == "zh"
    suffix = ".zh" if zh else ""
    out = [("每张卡片是一个 App 变成的工作流。叠在同一列的步骤同时进行；圆环是你来确认的地方，空心虚点是有时才做的步骤，回转箭头是会重复的步骤，虚线是退回重做。点卡片看完整的图。"
            if zh else
            "Each card is one app drawn as the workflow your agent runs. Steps stacked in one column run at the same "
            "time. A ring is where you confirm, a hollow dot runs only sometimes, a curled arrow repeats, and a dashed "
            "arc sends work back. Click a card for the full graph.")]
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
:root{--ink:#1b1a17;--ink2:#3d3a34;--mute:#625e56;--faint:#6b675f;--line:#e3ddd1;--bg:#fbfaf6;--paper:#f4f1ea}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%%}
body{margin:0;font-family:%s;color:var(--ink);background:var(--bg);line-height:1.7;font-size:16px;-webkit-font-smoothing:antialiased}
a{color:var(--ink);text-decoration:underline;text-decoration-color:var(--faint);text-underline-offset:3px}a:hover{text-decoration-color:var(--ink)}
header,main,footer{max-width:1080px;margin:0 auto;padding:0 28px}
header{padding-top:26px;padding-bottom:18px;display:flex;justify-content:space-between;align-items:baseline;font-size:.9rem;border-bottom:1px solid var(--line)}
header .brand{font-family:%s;font-size:1.12rem;color:var(--ink);text-decoration:none}.nav a{margin-left:22px;color:var(--mute);text-decoration:none}.nav a:hover{color:var(--ink)}
.eyebrow{font-size:.72rem;letter-spacing:.18em;text-transform:uppercase;color:var(--ink2);font-weight:600;margin:72px 0 18px}
h1,h2,.serif{font-family:%s;font-weight:500;letter-spacing:-.012em}
h1{font-size:clamp(2.3rem,5.4vw,3.7rem);line-height:1.06;margin:0 0 22px;max-width:880px}
h2{font-size:clamp(1.6rem,3vw,2.1rem);line-height:1.15;margin:88px 0 14px}h3{font-weight:600}
.lead{font-size:1.18rem;color:var(--ink2);max-width:720px;line-height:1.6}.goal{color:var(--mute);max-width:720px;font-size:.98rem}
.cta{display:flex;flex-wrap:wrap;gap:12px;margin:30px 0 8px}
.btn{display:inline-block;padding:11px 20px;border-radius:999px;border:1px solid var(--ink);background:transparent;color:var(--ink);font-weight:500;font-size:.94rem;text-decoration:none}
.btn.dark{background:var(--ink);color:var(--bg)}.btn:hover{background:var(--ink);color:var(--bg)}
.hero{width:100%%;height:auto;display:block;margin:52px 0 0;border-radius:16px}
.section-note{color:var(--mute);max-width:720px}
.controls{display:flex;flex-wrap:wrap;gap:8px;margin:26px 0 8px;align-items:center}
.controls input{flex:1 1 100%%;padding:12px 2px;border:0;border-bottom:1px solid var(--ink);font-size:1.05rem;background:transparent;margin-bottom:10px;outline:none;font-family:inherit}
.controls input:focus-visible{outline:2px solid var(--ink);outline-offset:4px}
.chip{border:1px solid var(--line);background:transparent;border-radius:999px;padding:5px 13px;cursor:pointer;font-size:.84rem;color:var(--ink2);font-family:inherit}
.chip:hover{border-color:var(--ink)}.chip[aria-pressed=true]{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.count{font-size:.84rem;color:var(--mute);margin:6px 0 0}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:22px 20px;margin-top:22px}
.card a{text-decoration:none}.card img{width:100%%;height:auto;display:block;border-radius:16px;transition:transform .2s ease,box-shadow .2s ease}
.card a:hover img{transform:translateY(-3px);box-shadow:0 10px 30px -18px rgba(27,26,23,.45)}.card p{margin:12px 4px 0;color:var(--mute);font-size:.9rem;line-height:1.55}
.flow{width:100%%;height:auto;display:block;border-radius:16px;margin:26px 0}
.app-icon{display:block;border-radius:13px;margin:8px 0 18px}
.steps small.mark{color:var(--ink2)}
.tag{display:inline-block;font-size:.72rem;letter-spacing:.16em;text-transform:uppercase;color:var(--mute);margin-right:16px;font-weight:600}
ol.steps li{margin:.55em 0}code{background:var(--paper);padding:1px 6px;border-radius:5px;font-size:.88em}
pre{background:var(--ink);color:#f4f1ea;padding:18px 20px;border-radius:14px;overflow:auto;font-size:.88rem;line-height:1.6}pre code{background:none;color:inherit}
table{border-collapse:collapse;width:100%%;font-size:.95rem}td,th{border-bottom:1px solid var(--line);padding:12px 8px;text-align:left;vertical-align:top}
details{border-top:1px solid var(--line);padding:18px 0}details:last-of-type{border-bottom:1px solid var(--line)}
summary{cursor:pointer;font-family:%s;font-size:1.15rem;list-style:none}summary::-webkit-details-marker{display:none}
summary::after{content:"+";float:right;color:var(--mute)}details[open] summary::after{content:"\\2212"}details p{color:var(--ink2);margin:.7em 0 0;max-width:760px}
footer{color:var(--mute);font-size:.84rem;padding:44px 28px 56px;border-top:1px solid var(--line);margin-top:96px}.hidden{display:none}
""" % (FONT, SERIF, SERIF, SERIF)

JS = """
const q=document.getElementById('q'),cards=[...document.querySelectorAll('.card')],chips=[...document.querySelectorAll('.chip')];
let loop='all',region='all';
function apply(){const t=q.value.trim().toLowerCase();let n=0;cards.forEach(c=>{const ok=(loop==='all'||c.dataset.loop===loop)&&(region==='all'||c.dataset.region===region)&&(!t||c.dataset.text.includes(t));c.classList.toggle('hidden',!ok);if(ok)n++});document.getElementById('count').textContent=n}
chips.forEach(b=>b.addEventListener('click',()=>{if(b.dataset.loop!==undefined){loop=b.dataset.loop}else{region=b.dataset.region}chips.forEach(x=>{if((x.dataset.loop!==undefined)===(b.dataset.loop!==undefined))x.setAttribute('aria-pressed',x===b)});apply()}));
q.addEventListener('input',apply);
"""


TRY_TEXT = {
    "en": {"run": "Run", "ok": "Looks right", "edit": "Change it", "no": "Don't do it", "making": "making the unit",
           "consent": "This one sends, shares or cancels, so it asks every time.",
           "alwaysWhy": "This rule asks every time.",
           "streakSkip": "You approved it 3 times in a row, so it stops asking.",
           "streakAsk": "{n} approvals in a row so far; it stops at 3.",
           "spot": "It trusts this choice now, but every tenth run it checks anyway.",
           "trusted": "You change this about {p}% of the time, so it goes ahead and tells you what it assumed.",
           "learning": "It has {n} of the {m} answers it needs before it can stop asking.",
           "changes": "You still change this about {p}% of the time, so it keeps asking.",
           "lessonsNow": "Lessons in this run's brief:", "lesson": "{t}: avoid what made {f} send it back ({n} times lately)",
           "backAsk": "Did a later step find a problem? Send the work back (optional):", "back": "{f} sends it back to {t}",
           "deliver": "Deliver", "delivered": "Delivered: {u}.",
           "assumedHead": "It went ahead without asking here and says so:", "assumedTail": "(it used your usual answer)",
           "wrong": "That was wrong", "wrongLog": "you said the assumption was wrong", "noAssumed": "It asked at every gate this time.",
           "next": "Next run", "gate": "Where it stops", "answers": "Answers", "chance": "Chance you change it",
           "nextRun": "Next run", "willAsk": "asks", "willSkip": "goes ahead", "tasteKind": "your taste",
           "consentKind": "sends or cancels", "noLessons": "No lessons yet. Send the same thing back twice in 30 runs to make one.",
           "running": "Running 30 people × 100 runs…", "rule": "Rule", "qPer": "Questions per run", "mPer": "Runs that went wrong",
           "ruleAdaptive": "2.25: asks while you still change it", "ruleStreak": "2.23: stops after 3 approvals",
           "ruleAlways": "Always asks",
           "autoNote": "Each simulated person has a real chance of changing each choice, and their taste shifts now and then. "
                       "Same people for every rule."},
    "zh": {"run": "第", "ok": "可以", "edit": "要改", "no": "别做", "making": "正在做这一份",
           "consent": "这一步会发送、分享或退订，所以每次都问。", "alwaysWhy": "这条规则每次都问。",
           "streakSkip": "你连续通过了 3 次，它就不再问。", "streakAsk": "已经连续通过 {n} 次，到 3 次就不问。",
           "spot": "它已经信任这个选择，但每 10 次会抽查一次。",
           "trusted": "你改动这里的概率约 {p}%，它就直接做，并告诉你它按什么做的。",
           "learning": "它要先攒够 {m} 次回答才能不问，现在有 {n} 次。",
           "changes": "你改动这里的概率还有约 {p}%，所以继续问。",
           "lessonsNow": "这次任务单里的经验：", "lesson": "{t}：避开让「{f}」退回的问题（最近 {n} 次）",
           "backAsk": "后面的步骤发现问题了吗？可以退回重做（可选）：", "back": "「{f}」退回「{t}」",
           "deliver": "交付", "delivered": "已交付：{u}。",
           "assumedHead": "这些地方它没问就做了，交付时会说明：", "assumedTail": "（按你平时的选择）",
           "wrong": "这里做错了", "wrongLog": "你说这次的假设不对", "noAssumed": "这次每个确认点都问了你。",
           "next": "下一次", "gate": "停下来的地方", "answers": "回答次数", "chance": "你会改的概率",
           "nextRun": "下一次", "willAsk": "会问", "willSkip": "直接做", "tasteKind": "看你口味",
           "consentKind": "发送或退订", "noLessons": "还没有经验。30 次里退回同一处两次，就会形成一条。",
           "running": "正在模拟 30 个人，每人 100 次……", "rule": "规则", "qPer": "每次要回答的问题", "mPer": "做错的比例",
           "ruleAdaptive": "2.25：你还会改就问", "ruleStreak": "2.23：连续通过 3 次就不问", "ruleAlways": "每次都问",
           "autoNote": "每个模拟的人对每个选择都有真实的改动概率，口味偶尔会变。三条规则用的是同一批人。"},
}

TRY_CSS = """
.try{display:grid;grid-template-columns:minmax(0,1.25fr) minmax(0,1fr);gap:28px;margin-top:26px}
@media(max-width:820px){.try{grid-template-columns:1fr}}
.panel{background:var(--paper);border-radius:16px;padding:22px 24px}
.pick{display:flex;flex-wrap:wrap;gap:12px;margin:22px 0 0}.pick select{font:inherit;padding:8px 10px;border-radius:10px;border:1px solid var(--line);background:var(--bg)}
.tk{font-size:.74rem;letter-spacing:.14em;text-transform:uppercase;color:var(--ink2);font-weight:600;margin:0 0 10px}
.tq{font-family:%s;font-size:1.45rem;line-height:1.3;margin:0 0 8px}.tw{color:var(--mute);font-size:.92rem}
.tb{font:inherit;font-size:.92rem;margin:8px 8px 0 0;padding:9px 16px;border-radius:999px;border:1px solid var(--ink);background:transparent;cursor:pointer;color:var(--ink)}
.tb.dark{background:var(--ink);color:var(--bg)}.tb.wide{display:block;text-align:left;border-radius:12px;border-color:var(--line)}.tb.on{border-color:var(--ink)}
.tb:disabled{opacity:.45;cursor:default}.tas{margin:6px 0;font-size:.92rem}.tas .tb{margin-left:10px;padding:4px 12px;font-size:.84rem}
.tlog{font-size:.82rem;color:var(--faint)}#know table td,#auto table td{padding:8px 6px}tr.me td{font-weight:600}
""" % SERIF


def try_page(bps, lang):
    """A page where the reader plays the person and watches the agent learn when to ask."""
    zh = lang == "zh"
    L = (lambda en, cn: cn if zh else en)
    apps = {}
    for bp in bps:
        main, _ = names(bp, lang)
        stages = []
        for st in bp["stages"]:
            row = {"id": st["id"], "label": stage_label(st, lang)}
            if st.get("gate"):
                row["gate"] = {"kind": st["gate"]["kind"], "ask": clean(tx(st["gate"]["ask"], lang))}
            backs = [{"to": b["to"], "when": clean(tx(b["when"], lang))} for b in RUNTIME.stage_backs(st)]
            if backs:
                row["backs"] = backs
            stages.append(row)
        apps[bp["id"]] = {"name": main, "unit": tx(bp["unit"]["name"], lang), "stages": stages}
    data = {"t": TRY_TEXT[lang], "apps": apps,
            "policy": {k: RUNTIME.GATE_POLICY[k] for k in ("decay", "prior", "max_off", "min_answers", "spot_every")},
            "lesson": {"runs": RUNTIME.LESSON_POLICY["runs"], "min": RUNTIME.LESSON_POLICY["min"]}}
    options = "".join('<option value="{}"{}>{}</option>'.format(bp["id"], " selected" if bp["id"] == "ximalaya" else "",
                                                                esc(names(bp, lang)[0])) for bp in bps)
    rules = "".join('<option value="{}">{}</option>'.format(k, esc(TRY_TEXT[lang][n]))
                    for k, n in (("adaptive", "ruleAdaptive"), ("streak3", "ruleStreak"), ("always", "ruleAlways")))
    b = ['<p class="eyebrow">{}</p>'.format(L("Try it", "体验")),
         "<h1>{}</h1>".format(esc(L("You play the person. Watch the agent learn when to ask.",
                                    "你来当用户，看 agent 学会什么时候该问。"))),
         '<p class="lead">{}</p>'.format(esc(L(
             "Pick an app. Each run, the agent stops where your taste matters. Answer a few times and it stops asking "
             "about the things you never change, tells you what it assumed instead, and starts asking again the moment "
             "you say it got one wrong. Send the same thing back twice and it becomes a lesson.",
             "选一个 App。每一次，agent 会在需要你判断的地方停下来。你回答几次之后，它对你从来不改的地方就不再问，"
             "改成告诉你它按什么做的；你一说做错了，它马上重新开始问。同一处退回两次，就变成一条经验。"))),
         '<div class="pick"><label>{} <select id="app">{}</select></label><label>{} <select id="rule">{}</select></label></div>'.format(
             L("App", "App"), options, L("Rule", "规则"), rules),
         '<div class="try"><section class="panel" id="stage" aria-live="polite"></section>'
         '<section class="panel"><p class="tk">{}</p><div id="know"></div></section></div>'.format(L("What it knows about you", "它对你的了解")),
         "<h2>{}</h2>".format(esc(L("Now let 30 people try it", "再让 30 个人试一试"))),
         '<p class="section-note">{}</p>'.format(esc(L(
             "This runs 30 simulated people through 100 runs each of the app you picked, under all three rules, in your browser.",
             "在你的浏览器里，让 30 个模拟的人把你选的 App 各跑 100 次，三条规则都跑一遍。"))),
         '<button class="btn dark" id="go">{}</button><div id="auto" class="panel" style="margin-top:18px"></div>'.format(
             L("Run the simulation", "开始模拟")),
         '<p class="section-note">{} <a href="{}">{}</a></p>'.format(
             esc(L("The full simulation, with all 30 apps and the four-part score, is in", "包含全部 30 个 App 和四项总分的完整模拟见")),
             REPO + L("/blob/main/docs/simulation.md", "/blob/main/docs/simulation.zh-CN.md"), L("docs/simulation.md", "docs/simulation.zh-CN.md")),
         '<script type="application/json" id="data">{}</script>'.format(json.dumps(data, ensure_ascii=False).replace("</", "<\\/")),
         "<script>{}</script>".format((Path(__file__).resolve().parent / "try.js").read_text(encoding="utf-8"))]
    return "<style>{}</style>".format(TRY_CSS) + "\n".join(b)


def try_html(bps, lang):
    zh = lang == "zh"
    canon = BASE + ("/zh/try.html" if zh else "/try.html")
    alt = BASE + ("/try.html" if zh else "/zh/try.html")
    title = ("体验：你来当用户，看 agent 学会什么时候该问 · AnyApp to Personal Agents" if zh
             else "Try it: play the person and watch the agent learn when to ask · AnyApp to Personal Agents")
    desc = ("选一个 App，回答 agent 的确认问题，看它怎样学会少问、做错时怎样重新开始问，再在浏览器里让 30 个人各跑 100 次。" if zh
            else "Pick an app, answer the agent's questions and watch it learn to ask less, ask again when it gets one wrong, then run 30 people through 100 runs in your browser.")
    return page_shell(lang, title, desc, canon, alt, try_page(bps, lang), depth=1 if zh else 0)


def rich(text):
    return re.sub(r"`([^`]*)`", r"<code>\1</code>", esc(text))


def source_links(value, lang, html_mode=False):
    if not value:
        return ""
    urls = [part.strip() for part in re.split(r"\s*;\s*(?=https?://)", value)
            if urlsplit(part.strip()).scheme in ("http", "https") and urlsplit(part.strip()).netloc]
    if not urls:
        label = "来源：未披露" if lang == "zh" and value == "not disclosed" else (
            "source: " + value if lang == "en" else "来源：" + value)
        return (" " + esc(label)) if html_mode else ("（{}）".format(label) if lang == "zh" else " ({})".format(label))
    labels = [("来源" if lang == "zh" else "source") + (" {}".format(i) if len(urls) > 1 else "")
              for i in range(1, len(urls) + 1)]
    if html_mode:
        return " " + " · ".join('<a rel="nofollow noopener" href="{}">{}</a>'.format(esc(url), esc(label))
                                 for url, label in zip(urls, labels))
    return " (" + " · ".join("[{}]({})".format(label, url) for url, label in zip(urls, labels)) + ")"


def page_shell(lang, title, description, canonical, alternate, body, jsonld=None, depth=0):
    up = "../" * depth
    home = up if lang == "en" else up + "zh/"
    trylink = up + ("zh/try.html" if lang == "zh" else "try.html")
    guidelink = up + ("zh/guide.html" if lang == "zh" else "guide.html")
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
<span class="nav"><a href="{home}">{home_label}</a><a href="{guidelink}">{guide_label}</a><a href="{trylink}">{try_label}</a><a href="{repo}">GitHub</a><a href="{alternate}">{other}</a></span>
</header>
<main>
{body}
</main>
<footer>{foot}</footer>
</body>
</html>
""".format(hl="zh-CN" if lang == "zh" else "en", ohl="en" if lang == "zh" else "zh-CN", title=esc(title),
           desc=esc(description), canonical=canonical, alternate=alternate, css=CSS, ld=ld, home=home or "./", trylink=trylink, try_label="体验" if lang == "zh" else "Try it",
           home_label="浏览 30 个 App" if lang == "zh" else "Explore 30 apps", guidelink=guidelink, guide_label="指南" if lang == "zh" else "Guide", repo=REPO, other=other, body=body,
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
    b.append('<img class="app-icon" src="{}icons/{}.svg" alt="" width="56" height="56">'.format("../../" if zh else "../", bp["id"]))
    b.append("<h1>{}</h1>".format(esc(L("Turn {} into a component of your personal agent", "把{}变成你的 personal agent 的一个组件").format(main + (" (" + second + ")" if second and zh else "")))))
    b.append('<p class="lead"><strong>{}</strong> {}</p>'.format(
        esc(L("With the open-source AnyApp to Personal Agents skill, your agent does not operate {}. It rebuilds what the app is for:", "用开源的 AnyApp to Personal Agents，agent 不去操作{}，而是把它的用处重建出来：").format(main)),
        esc(behavior + L(".", "。"))))
    b.append('<p><span class="tag">{loop}</span><span class="tag">{region}</span><span class="tag">{fmt}</span></p>'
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
        extra += step_marks(stage, bp, lang, html_mode=True)
        b.append("<li><strong>{}</strong>{} {}{}</li>".format(
            esc(stage_label(stage, lang)), (" <small>(" + esc(", ".join(needs)) + ")</small>") if needs else "",
            rich(tx(stage["do"], lang)), extra))
    b.append("</ol>")
    b.append("<h2>{}</h2><ul>{}</ul>".format(L("What does it ask you, once?", "它只问一次的问题"),
             "".join("<li>{}</li>".format(esc(clean(tx(q, lang)))) for q in bp["ask_once"])))
    b.append("<h2>{}</h2><p>{}</p><p>{}</p>".format(
        L("How does it learn what you like?", "它怎么越用越懂你"), esc(clean(tx(bp["feedback"]["signal"], lang))),
        esc(L("It tunes: ", "会调整：") + L(", ", "、").join(clean(tx(t, lang)) for t in bp["feedback"].get("tunes") or []) + L(".", "。"))))
    eng = engine_of(bp, lang)
    b.append("<h2>{}</h2><p><strong>{}</strong>{}{}</p><ol>{}</ol><p>{}</p>".format(
        L("Which algorithm runs the loop?", "循环背后是什么算法"), esc(eng["name"]), L(". ", "。"),
        esc(L("The same method as {}, cut down to one person.", "和{}是同一种方法，只是缩小到一个人。").format(eng["from"])),
        "".join("<li>{}</li>".format(esc(st["text"])) for st in eng["steps"]),
        rich(L("It learns from: ", "学习来源：") + eng["learns"])))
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
        source_links(app.get("usage_source"), lang, html_mode=True),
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
    full = main + (" ({})".format(second) if second and zh else "")
    o = []
    o.append('<img src="../icons/{}.svg" alt="" width="56" height="56">'.format(bp["id"]))
    o.append("")
    o.append("# " + L("Turn {} into a component of your personal agent", "把{}变成你的 personal agent 的一个组件").format(full))
    o.append("")
    o.append("**{}** {}{}".format(
        L("With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate {}. It rebuilds what the app is for:",
          "用开源的 [AnyApp to Personal Agents](../../README.zh-CN.md)，agent 不去操作{}，而是把它的用处重建出来：").format(main),
        clean(tx(bp["behavior"], lang)), L(".", "。")))
    o.append("")
    o.append("[{}]({}{}.md) · [{}](../../{}#{}) · [{}]({}/{}apps/{}.html) · {} `{}` · {} `{}`".format(
        L("简体中文", "English"), bp["id"], "" if zh else ".zh", L("All 30 workflows", "全部 30 条工作流"),
        "README.zh-CN.md" if zh else "README.md", L("30-apps-30-workflows", "30-个-app30-条工作流"),
        L("Web page", "网页"), BASE, "zh/" if zh else "", bp["id"],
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
        mark = step_marks(stage, bp, lang, html_mode=False)
        if mark:
            o.append(mark)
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
    eng = engine_of(bp, lang)
    o.append("## " + L("Which algorithm runs the loop?", "循环背后是什么算法"))
    o.append("")
    o.append("**{}**{}{}".format(eng["name"], L(". ", "。"), L("The same method as {}, cut down to one person.",
                                                           "和{}是同一种方法，只是缩小到一个人。").format(eng["from"])))
    o.append("")
    o.extend("{}. {}".format(i, st["text"]) for i, st in enumerate(eng["steps"], 1))
    o.append("")
    o.append(L("It learns from: ", "学习来源：") + eng["learns"])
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
    o.append(L("Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:",
               "装好这个 Skill（[安装说明](../../README.zh-CN.md#安装)），把上面那句话说给你的 agent。也可以自己生成独立的 Skill："))
    o.append("")
    o.append("```bash\npython3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold {} --out SKILLS_DIR{}\n```".format(bp["id"], " --lang zh" if zh else ""))
    o.append("")
    o.append(L("Full blueprint: ", "完整蓝图：") + "[`catalog/{0}.json`](../../skills/anyapp-to-personalagents/catalog/{0}.json)".format(bp["id"]))
    o.append("")
    app = bp["app"]
    o.append("## " + L("Why is {} in the list?", "为什么收录{}").format(main))
    o.append("")
    o.append("- **{}** {}{}".format(L("Use:", "使用情况："), tx(app["usage"], lang),
             source_links(app.get("usage_source"), lang)))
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


GOAL = {"en": "A personal agent with this one skill installed can take any app you name and hand you that app's "
              "result, made for you, in the same conversation. It works from public sources and your own files, so "
              "it never needs your account in the app.",
        "zh": "任何 personal agent 装上这一个 Skill，就能接过你点名的任何 App，在同一次对话里把这个 App 能给你的东西，"
              "按你的情况重新做出来。它只用公开来源和你自己的文件，用不着你在 App 里的账号。"}


def faq_items(bps):
    """Questions people and search engines ask, answered the same way on the site and in llms.txt."""
    n, out = len(bps), excluded_count()
    return [
        ("What is AnyApp to Personal Agents?",
         "An open-source agent skill, MIT licensed, that turns an app into a component of a personal agent, for one "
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


def guide_page(bps, lang, today):
    """The long page: what the skill is, all 30 cards, the engines, the simulation, install and FAQ."""
    zh = lang == "zh"
    L = (lambda en, cn: cn if zh else en)
    canonical = "{}/{}guide.html".format(BASE, "zh/" if zh else "")
    alternate = "{}/{}guide.html".format(BASE, "" if zh else "zh/")
    title = L("Guide to AnyApp to Personal Agents: how 30 apps become components of your personal agent",
              "AnyApp to Personal Agents 指南：30 个 App 怎样变成 personal agent 的组件")
    desc = L("An open-source agent skill that turns any app into a component of your personal agent. 30 worked examples with workflow diagrams: Ximalaya, Duolingo, Bilibili, Kindle, Keep and more.",
             "开源 Agent Skill，把任何 App 变成你的 personal agent 的一个组件。30 个带工作流图的例子：喜马拉雅、多邻国、哔哩哔哩、Kindle、Keep 等。")
    pre = "../" if zh else ""
    sx = ".zh" if zh else ""
    b = []
    b.append('<p class="eyebrow">{}</p>'.format(esc(L("Agent Skill · Open source · MIT · {} apps".format(len(bps)),
                                                       "Agent Skill · 开源 · MIT · {} 个 App".format(len(bps))))))
    b.append("<h1>{}</h1>".format(esc(L("Turn any app into a component of your personal agent.",
                                        "把任何 App 变成你的 personal agent 的一个组件。"))))
    b.append('<p class="lead">{}</p>'.format(esc(L(
        "AnyApp to Personal Agents is an open-source agent skill. Name an app and your agent makes its own version for you. It does the research, writes, records or renders, remembers what you liked and delivers on your schedule.",
        "AnyApp to Personal Agents 是一个开源的 Agent Skill。说出一个 App，你的 agent 就为你做一个自己的版本：查资料、写稿、配音或出图，记住你喜欢什么，按你定的时间送到。"))))
    b.append('<p class="goal">{}</p>'.format(esc(GOAL[lang])))
    b.append('<p class="cta"><a class="btn dark" href="{readme}">{install}</a><a class="btn" href="{repo}">GitHub</a>'
             '<a class="btn" href="#apps">{see}</a><a class="btn" href="{alt}">{other}</a></p>'.format(
                 repo=REPO, readme=L(REPO + "#install", REPO + "/blob/main/README.zh-CN.md#安装"), install=L("Install the skill", "安装 Skill"), see=L("See the 30 apps", "看 30 个 App"),
                 alt=alternate, other=L("简体中文", "English")))
    b.append('<img class="hero" src="{}overview{}.svg" alt="{}" width="1000">'.format(pre, sx, esc(L(
        "How it works: name an app, a blueprint, your own skill, you confirm where taste matters, and it learns from every redo. The 30 apps sorted into five loops.",
        "怎么运作：说出 App、蓝图、你自己的 Skill、在需要你判断的地方由你确认、每次返工它都会学。30 个 App 按五种循环分组。"))))
    b.append('<h2 id="apps">{}</h2>'.format(esc(L("30 apps, 30 workflows", "30 个 App，30 条工作流"))))
    b.append('<p class="section-note">{}</p>'.format(esc(L("Each card is the workflow your agent runs, in its own shape. Steps stacked in a column run at the same time; a ring is where you confirm, a hollow dot runs only sometimes, a curled arrow repeats, a dashed arc sends work back. Open one for the steps and how it learns.",
                                      "每张卡就是 agent 实际跑的工作流，形状各不相同。叠在同一列的步骤同时进行；圆环是你确认的地方，空心虚点是有时才做的步骤，回转箭头会重复，虚线是退回重做。点开看具体步骤和它怎么越用越懂你。"))))
    b.append('<div class="controls"><input id="q" type="search" placeholder="{}" aria-label="{}">'.format(
        L("Search: podcast, flashcards, receipts, Kindle…", "搜索：播客、背单词、Kindle、记账…"), L("Search apps", "搜索 App")))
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
                     '<a href="apps/{id}.html"><img loading="lazy" src="{pre}cards/{id}{sx}.svg" alt="{alt}" width="480" height="300"></a>'
                     '<p>{behavior}</p></article>'
                     .format(id=bp["id"], loop=bp["loop"], region=app["region"], hay=esc(hay), pre=pre, sx=sx,
                             behavior=esc(clean(tx(bp["behavior"], lang)) + L(".", "。")),
                             alt=esc(L("{}: ", "{}：").format(main + (" (" + second + ")" if second else "")) + " → ".join(stage_label(s, lang) for s in bp["stages"]))))
    b.append("</div>")
    b.append('<h2 id="graph">{}</h2>'.format(esc(L("Every workflow is a graph, tuned after the app's own algorithm", "每条工作流都是一张图，按 App 自己的算法调好"))))
    b.append('<p class="section-note">{}</p>'.format(esc(L(
        "Sources feed an engine, the engine writes a brief, the stages make one unit, you react, and your reaction "
        "steers the next brief. Each loop's engine comes from large platforms, and each app sets it the way the app "
        "itself ranks things: news goes stale in half a day for Toutiao, a series keeps its pull on Bilibili, words "
        "come back on Duolingo's half-life schedule. The agent stops where you confirm, and a send-back that keeps "
        "happening becomes a lesson in the next brief. `anyapp.py graph APP` prints any of the 30 as a graph.",
        "素材进入引擎，引擎写出任务单，各个步骤做出一份成品，你给出反馈，反馈决定下一份任务单。"
        "每种循环的引擎来自大平台，每个 App 再按它自己的排序方式调参：今日头条的新闻半天就算旧，B 站的合集会拉着你看下去，多邻国按半衰期安排单词复习。"
        "该你确认的地方 agent 会停下来；反复出现的退回会写进下一份任务单。`anyapp.py graph APP` 能把 30 个里的任何一个打印成图。")).replace("`anyapp.py graph APP`", "<code>anyapp.py graph APP</code>")))
    b.append('<table class="engines"><tr><th>{}</th><th>{}</th><th>{}</th><th>{}</th></tr>{}</table>'.format(
        L("Loop", "循环"), L("Engine", "引擎"), L("Borrowed from", "借鉴自"), L("What it learns from", "从哪里学"),
        "".join("<tr><td>{}</td><td><strong>{}</strong></td><td>{}</td><td>{}</td></tr>".format(
            esc(LOOPS[k][lang]), esc(RUNTIME.describe_engine(k, lang)["name"]), esc(RUNTIME.describe_engine(k, lang)["from"]),
            rich(RUNTIME.describe_engine(k, lang)["learns"])) for k in ORDER)))
    sim = json.loads((DOCS / "simulation.json").read_text(encoding="utf-8")) if (DOCS / "simulation.json").is_file() else None
    by = {r["policy"]: r for r in (sim or {}).get("results", [])}
    if "current" in by and "v224" in by and "reward" in by["current"]:
        now, old = by["current"], by["v224"]
        b.append('<h2 id="simulation">{}</h2>'.format(esc(L("What {:,} simulated rounds showed".format(sim["rounds_per_policy"]),
                                                            "{} 万轮模拟的结果".format(sim["rounds_per_policy"] // 10000)))))
        b.append('<p class="section-note">{}</p>'.format(esc(L(
            "Simulated people with their own tastes, memory and patience ran all 30 workflows. The score has four parts: "
            "the workflow runs normally, it keeps improving over time, the engine's picks fit the person, and what it "
            "makes fits how people take things in (the right length, in chunks they can follow). This version scores "
            "{:.3f}, against {:.3f} for 2.24. The gain comes from each app's own algorithm (the engine part: {:.3f} against "
            "{:.3f}) and from asking a little longer before a check goes quiet.".format(
                now["reward"], old["reward"], now["algo_fit"], old["algo_fit"]),
            "模拟的人有各自的口味、记性和耐心，把 30 条工作流都跑了一遍。总分有四项：工作流正常运行、长期越用越好、"
            "引擎选的东西合这个人、做出来的东西符合人的认知习惯（长短合适、分成看得懂的小块）。这一版得 {:.3f}，2.24 版是 {:.3f}；"
            "提升来自每个 App 自己的算法（算法适配 {:.3f} 对 {:.3f}），以及确认点多问一会儿再停。".format(now["reward"], old["reward"], now["algo_fit"], old["algo_fit"])))))
        b.append('<img class="flow" src="{}simulation{}.svg" alt="{}" width="880">'.format(pre, sx, esc(L(
            "Bar chart of the four-part score for 2.25, 2.25 without each app's own algorithm, 2.25 asking as 2.24 did, 2.24 and always asking.",
            "四项总分柱状图：2.25、去掉 App 自己算法的 2.25、按 2.24 规则问的 2.25、2.24、每次都问。"))))
        b.append('<p class="cta"><a class="btn dark" href="{}">{}</a><a class="btn" href="{}">{}</a></p>'.format(
            "try.html", L("Try it yourself", "自己体验一下"),
            REPO + L("/blob/main/docs/simulation.md", "/blob/main/docs/simulation.zh-CN.md"), L("How the simulation works", "模拟是怎么做的")))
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


# -------------------------------------------------------------------- explorer
# The front page works like a tool: pick an app on the right, its workflow graph
# fills the canvas. Every app is rendered into the HTML, so it reads with no script.

X_CSS = """
:root{--ink:#1b1a17;--ink2:#3d3a34;--mute:#625e56;--line:#e3ddd1;--bg:#fbfaf6;--paper:#f4f1ea;--side:340px}
*{box-sizing:border-box}html,body{height:100%}
body{margin:0;font-family:FONT;color:var(--ink);background:var(--bg);font-size:15px;line-height:1.6;-webkit-font-smoothing:antialiased;display:flex;flex-direction:column}
a{color:var(--ink);text-decoration:underline;text-decoration-color:#b9b2a5;text-underline-offset:3px}a:hover{text-decoration-color:var(--ink)}
.serif{font-family:SERIF;font-weight:500;letter-spacing:-.012em}
.bar{display:flex;align-items:center;gap:18px;padding:14px 24px;border-bottom:1px solid var(--line);background:var(--bg);flex:none}
.bar h1{font-family:SERIF;font-weight:500;font-size:1.22rem;margin:0;white-space:nowrap}
.bar .tagline{margin:0;color:var(--mute);font-size:.9rem;flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.bar nav{display:flex;gap:6px;flex:none}
.bar nav a{font-size:.86rem;text-decoration:none;color:var(--ink2);padding:6px 12px;border-radius:999px;border:1px solid transparent}
.bar nav a:hover{border-color:var(--line)}.bar nav a.gh{border-color:var(--ink)}
.wrap{flex:1;display:flex;min-height:0}
.stage{flex:1;overflow:auto;min-width:0}
.side{width:var(--side);flex:none;border-left:1px solid var(--line);display:flex;flex-direction:column;min-height:0;background:var(--bg)}
.app{display:none;max-width:1060px;margin:0 auto;padding:26px 32px 56px}
.app.on{display:block}html:not(.js) .stage:has(.app:target) .app.on:not(:target){display:none}html:not(.js) .app:target{display:block}
.head{display:flex;gap:16px;align-items:center}
.head img{border-radius:12px;flex:none}
.kicker{margin:0;font-size:.72rem;letter-spacing:.16em;text-transform:uppercase;color:var(--mute);font-weight:600}
.kicker i{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:8px;vertical-align:1px;font-style:normal}
.head h2{font-family:SERIF;font-weight:500;font-size:2rem;line-height:1.1;margin:2px 0 0;letter-spacing:-.012em}
.head h2 span{color:var(--mute);font-size:1.2rem;margin-left:10px}
.what{font-size:1.08rem;color:var(--ink2);margin:16px 0 0;max-width:760px}
.canvas{margin:22px 0 0;border-radius:16px;overflow:hidden;border:1px solid var(--line)}
.canvas img{display:block;width:100%;height:auto}
.cols{display:grid;grid-template-columns:1.1fr 1fr;gap:12px 40px;margin-top:30px}
.cols h3{font-size:.72rem;letter-spacing:.16em;text-transform:uppercase;color:var(--mute);font-weight:600;margin:0 0 10px}
.cols section+section{margin-top:26px}
ol.st{margin:0;padding:0;list-style:none;counter-reset:s}
ol.st li{counter-increment:s;padding:9px 0 9px 34px;border-top:1px solid var(--line);position:relative}
ol.st li:last-child{border-bottom:1px solid var(--line)}
ol.st li::before{content:counter(s);position:absolute;left:0;top:9px;width:22px;height:22px;border-radius:50%;background:var(--paper);font-size:.76rem;text-align:center;line-height:22px;color:var(--ink2)}
ol.st li.gate::before{background:transparent;box-shadow:inset 0 0 0 1.5px var(--ink)}
ol.st b{font-weight:600}ol.st small{display:block;color:var(--mute);font-size:.84rem;line-height:1.5;margin-top:2px}
.algo b{font-family:SERIF;font-weight:500;font-size:1.15rem}.algo p{margin:.35em 0;color:var(--ink2)}
.knobs{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}
.knobs span{font-size:.78rem;background:var(--paper);border-radius:6px;padding:2px 8px;color:var(--ink2)}
.say p{margin:.3em 0;color:var(--ink2)}.say strong{color:var(--ink)}
.links{display:flex;flex-wrap:wrap;gap:10px;margin-top:30px}
.btn{display:inline-block;padding:9px 18px;border-radius:999px;border:1px solid var(--ink);color:var(--ink);font-size:.88rem;text-decoration:none}
.btn.dark{background:var(--ink);color:var(--bg)}.btn:hover{background:var(--ink);color:var(--bg)}
.find{padding:16px 18px 10px;border-bottom:1px solid var(--line);flex:none}
.find input{width:100%;padding:9px 12px;border:1px solid var(--line);border-radius:10px;font:inherit;background:#fff;outline:none}
.find input:focus{border-color:var(--ink)}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:10px}
.chip{border:1px solid var(--line);background:transparent;border-radius:999px;padding:3px 11px;cursor:pointer;font:inherit;font-size:.8rem;color:var(--ink2)}
.chip:hover{border-color:var(--ink)}.chip[aria-pressed=true]{background:var(--ink);color:var(--bg);border-color:var(--ink)}
.chip i{display:inline-block;width:7px;height:7px;border-radius:50%;margin-right:6px;vertical-align:1px}
.count{font-size:.78rem;color:var(--mute);margin:8px 0 0}
.list{flex:1;overflow:auto;margin:0;padding:6px 8px 10px;list-style:none}
.pick{display:flex;gap:12px;align-items:center;padding:8px 10px;border-radius:10px;text-decoration:none;color:var(--ink)}
.pick:hover{background:var(--paper)}.pick[aria-current=true]{background:var(--paper);box-shadow:inset 3px 0 0 var(--ink)}
.pick img{border-radius:8px;flex:none}.pick span{min-width:0}
.pick b{display:block;font-weight:500;font-size:.93rem;line-height:1.3}
.pick small{display:block;color:var(--mute);font-size:.78rem;line-height:1.35;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.legend{flex:none;border-top:1px solid var(--line);padding:12px 18px 14px;font-size:.78rem;color:var(--mute);line-height:1.55}
.legend p{margin:0}.legend p+p{margin-top:6px}
.hidden{display:none}
@media (max-width:900px){body{height:auto;display:block}.bar{flex-wrap:wrap}.bar .tagline{flex-basis:100%;order:3;white-space:normal}
.wrap{flex-direction:column-reverse}.side{width:auto;border-left:0;border-bottom:1px solid var(--line)}.list{max-height:46vh}
.app{padding:22px 18px 44px}.cols{grid-template-columns:1fr}.head h2{font-size:1.6rem}}
""".replace("FONT", FONT).replace("SERIF", SERIF)

X_JS = """
document.documentElement.classList.add('js');
const S=document.querySelector('.stage'),A={},P=[...document.querySelectorAll('.pick')],q=document.getElementById('q'),C=[...document.querySelectorAll('.chip')];
document.querySelectorAll('.app').forEach(s=>A[s.id]=s);const first=Object.keys(A)[0],base=document.title;let loop='all';
function show(id,mark){if(!A[id])id=first;for(const k in A)A[k].classList.toggle('on',k===id);
P.forEach(a=>a.setAttribute('aria-current',a.dataset.id===id?'true':'false'));
document.title=A[id].dataset.name+' · '+base;if(mark&&location.hash!=='#'+id)history.replaceState(null,'','#'+id);S.scrollTop=0;
const cur=P.find(a=>a.dataset.id===id);if(cur)cur.scrollIntoView({block:'nearest'})}
P.forEach(a=>a.addEventListener('click',e=>{e.preventDefault();show(a.dataset.id,true)}));
addEventListener('hashchange',()=>show(location.hash.slice(1)));
function filt(){const t=q.value.trim().toLowerCase();let n=0;P.forEach(a=>{const ok=(loop==='all'||a.dataset.loop===loop)&&(!t||a.dataset.text.includes(t));a.parentNode.classList.toggle('hidden',!ok);if(ok)n++});document.getElementById('n').textContent=n}
q.addEventListener('input',filt);
q.addEventListener('keydown',e=>{if(e.key==='Enter'){const v=P.find(a=>!a.parentNode.classList.contains('hidden'));if(v)show(v.dataset.id,true)}});
C.forEach(b=>b.addEventListener('click',()=>{loop=b.dataset.loop;C.forEach(x=>x.setAttribute('aria-pressed',x===b));filt()}));
document.querySelector('.list').addEventListener('keydown',e=>{if(!(e.key==='ArrowDown'||e.key==='ArrowUp'))return;const v=P.filter(a=>!a.parentNode.classList.contains('hidden'));
const i=v.findIndex(a=>a.getAttribute('aria-current')==='true');const j=e.key==='ArrowDown'?Math.min(v.length-1,i+1):Math.max(0,i-1);if(v[j]){e.preventDefault();show(v[j].dataset.id,true);v[j].focus()}});
show(location.hash.slice(1),false);
"""


def explorer_page(bps, lang, today):
    zh = lang == "zh"
    L = (lambda en, cn: cn if zh else en)
    pre = "../" if zh else ""
    sx = ".zh" if zh else ""
    canonical = "{}/{}".format(BASE, "zh/" if zh else "")
    alternate = "{}/{}".format(BASE, "" if zh else "zh/")
    title = L("AnyApp to Personal Agents: turn any app into a component of your personal agent",
              "AnyApp to Personal Agents：把任何 App 变成你的 personal agent 的一个组件")
    desc = L("Pick an app and see the workflow your personal agent runs instead: the steps, where it asks you, where it goes back, and the app's own recommendation algorithm cut down to one person. 30 apps, open source.",
             "选一个 App，看你的 personal agent 替它跑的工作流：分哪几步、在哪里问你、什么时候退回重做，以及按这个 App 自己的推荐算法调好的引擎。30 个 App，开源。")
    order = [bp for key in ORDER for bp in bps if bp["loop"] == key]
    sections, picks = [], []
    for n, bp in enumerate(order):
        main, second = names(bp, lang)
        loop = LOOPS[bp["loop"]]
        native = bp.get("native") or {}
        eng = engine_of(bp, lang)
        steps = []
        for stage in bp["stages"]:
            marks = []
            gate = stage.get("gate")
            if gate:
                marks.append(L("You confirm", "你来确认") if gate["kind"] == "taste" else L("Asks you every time", "每次先问你"))
            if stage.get("when"):
                marks.append(L("only sometimes", "有时才做"))
            if stage.get("repeat"):
                marks.append(L("repeats", "会重复"))
            for back in RUNTIME.stage_backs(stage):
                to = next((s for s in bp["stages"] if s["id"] == back["to"]), None)
                marks.append(L("can go back to {}", "可退回「{}」").format(stage_label(to, lang) if to else back["to"]))
            steps.append('<li{}><b>{}</b>{}</li>'.format(
                ' class="gate"' if gate else "", esc(stage_label(stage, lang)),
                "<small>{}</small>".format(esc(L(" · ", " · ").join(marks))) if marks else ""))
        knobs = "".join("<span>{} {}</span>".format(esc(k.replace("_", " ")), esc(v)) for k, v in (native.get("settings") or {}).items())
        algo = ""
        if native:
            algo = ('<section class="algo"><h3>{}</h3><b>{}</b><p>{}</p><p>{}</p><div class="knobs">{}</div></section>'
                    .format(L("The app's own algorithm", "App 自己的算法"), esc(tx(native["name"], lang)),
                            esc(clean(tx(native["does"], lang)) + L(".", "。")), esc(clean(tx(native["here"], lang)) + L(".", "。")), knobs))
        algo += ('<section class="algo"><h3>{}</h3><b>{}</b><p>{}</p></section>'
                 .format(L("Engine", "引擎"), esc(eng["name"]), esc(L("The same method as {}, cut down to one person.", "和{}是同一种方法，只是缩小到一个人。").format(eng["from"]))))
        say = ('<section class="say"><h3>{}</h3><p><strong>{}</strong> {}</p><p><strong>{}</strong> {}</p></section>'
               .format(L("In practice", "实际用起来"), L("You say:", "你说："), esc(clean(tx(bp["example"]["ask"], lang))),
                       L("You get:", "你拿到："), esc(clean(tx(bp["example"]["result"], lang)))))
        sections.append(
            '<article class="app{on}" id="{id}" data-name="{name}">'
            '<div class="head"><img src="{pre}icons/{id}.svg" alt="" width="52" height="52">'
            '<div><p class="kicker"><i style="background:{color}"></i>{loop} · {region} · {unit}</p><h2>{full}</h2></div></div>'
            '<p class="what">{behavior}</p>'
            '<figure class="canvas"><img src="{pre}flows/{id}{sx}.svg" alt="{alt}" width="1000" loading="{lazy}"></figure>'
            '<div class="cols"><div><section><h3>{steps_t}</h3><ol class="st">{steps}</ol></section></div><div>{algo}{say}</div></div>'
            '<p class="links"><a class="btn dark" href="apps/{id}.html">{open}</a><a class="btn" href="try.html#{id}">{try_}</a>'
            '<a class="btn" href="{repo}/blob/main/skills/anyapp-to-personalagents/catalog/{id}.json">{json}</a></p></article>'
            .format(on=" on" if n == 0 else "", id=bp["id"], name=esc(main), pre=pre, color=loop["color"],
                    loop=esc(loop[lang] + L(" loop", "循环")), region=esc(REGION[bp["app"]["region"]][lang]), unit=esc(unit_line(bp, lang)),
                    full=esc(main) + (" <span>{}</span>".format(esc(second)) if second else ""),
                    behavior=esc(clean(tx(bp["behavior"], lang)) + L(".", "。")), sx=sx, lazy="eager" if n == 0 else "lazy",
                    alt=esc(L("Workflow graph for {}: ", "{} 的工作流图：").format(main) + " → ".join(stage_label(s, lang) for s in bp["stages"])),
                    steps_t=L("Steps", "步骤"), steps="".join(steps), algo=algo, say=say,
                    open=L("Full page", "完整页面"), try_=L("Try this one", "体验这一个"), repo=REPO, json=L("Blueprint JSON", "蓝图 JSON")))
        app = bp["app"]
        hay = " ".join([app["name"], app.get("name_local") or "", " ".join(app.get("aliases") or []), app.get("category", ""),
                        tx(bp["behavior"], "en"), tx(bp["behavior"], "zh"), tx(bp["unit"]["name"], "en"), tx(bp["unit"]["name"], "zh"),
                        bp["loop"], LOOPS[bp["loop"]]["zh"]]).lower()
        picks.append('<li><a class="pick" href="#{id}" data-id="{id}" data-loop="{loop}" data-text="{hay}" aria-current="{cur}">'
                     '<img src="{pre}icons/{id}.svg" alt="" width="34" height="34" loading="lazy"><span><b>{name}</b><small>{unit}</small></span></a></li>'
                     .format(id=bp["id"], loop=bp["loop"], hay=esc(hay), cur="true" if n == 0 else "false", pre=pre,
                             name=esc(main), unit=esc(clean(tx(bp["unit"]["name"], lang)))))
    chips = ['<button class="chip" data-loop="all" aria-pressed="true">{}</button>'.format(L("All", "全部"))]
    chips += ['<button class="chip" data-loop="{}" aria-pressed="false"><i style="background:{}"></i>{}</button>'.format(
        k, LOOPS[k]["color"], esc(LOOPS[k][lang])) for k in ORDER]
    nav = ('<a href="guide.html">{}</a><a href="try.html">{}</a><a href="{}">{}</a><a class="gh" href="{}">GitHub</a>'
           .format(L("Guide", "指南"), L("Try it", "体验"), alternate, L("中文", "English"), REPO))
    legend = L("Ring: you confirm. Hollow dot: runs only sometimes. Curled arrow: repeats. Dashed arc: sends work back to an earlier step.",
               "圆环：你来确认。空心点：有时才做。回转箭头：会重复。虚线弧：退回前面的步骤重做。")
    install = L('Install: <code>git clone</code> the repo and copy <code>skills/anyapp-to-personalagents</code> into your agent\'s skills folder. <a href="guide.html">Read the guide</a>.',
                '安装：<code>git clone</code> 仓库，把 <code>skills/anyapp-to-personalagents</code> 放进 agent 的 skills 目录。<a href="guide.html">看指南</a>。')
    ld = {"@context": "https://schema.org", "@type": "SoftwareSourceCode", "name": "AnyApp to Personal Agents",
          "alternateName": "AnyAPP-to-PersonalAgents", "description": desc, "codeRepository": REPO, "programmingLanguage": "Python",
          "dateModified": today, "softwareVersion": version(), "license": "https://opensource.org/licenses/MIT",
          "author": {"@type": "Person", "name": "Yuzhang Zhong", "url": "https://github.com/yuzhang-zhong"},
          "inLanguage": "zh-CN" if zh else "en", "url": canonical,
          "hasPart": [{"@type": "TechArticle", "name": names(bp, lang)[0], "url": "{}/{}apps/{}.html".format(BASE, "zh/" if zh else "", bp["id"])} for bp in order]}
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
<link rel="icon" href="{pre}icons/ximalaya.svg" type="image/svg+xml">
<meta property="og:type" content="website">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{canonical}">
<meta name="twitter:card" content="summary">
<style>{css}</style>
<script type="application/ld+json">{ld}</script>
</head>
<body>
<header class="bar"><h1>AnyApp to Personal Agents</h1><p class="tagline">{tagline}</p><nav>{nav}</nav></header>
<div class="wrap">
<main class="stage">
{sections}
</main>
<aside class="side" aria-label="{side}">
<div class="find"><input id="q" type="search" placeholder="{ph}" aria-label="{ph}"><div class="chips">{chips}</div><p class="count"><span id="n">{count}</span> {apps}</p></div>
<ul class="list">{picks}</ul>
<div class="legend"><p>{legend}</p><p>{install}</p></div>
</aside>
</div>
<script>{js}</script>
</body>
</html>
""".format(hl="zh-CN" if zh else "en", ohl="en" if zh else "zh-CN", title=esc(title), desc=esc(desc), canonical=canonical,
           alternate=alternate, pre=pre, css=X_CSS, ld=json.dumps(ld, ensure_ascii=False),
           tagline=esc(L("Turn any app into a component of your personal agent.", "把任何 App 变成你的 personal agent 的一个组件。")),
           nav=nav, sections="\n".join(sections), side=L("Apps", "App 列表"), ph=L("Search 30 apps", "搜索 30 个 App"),
           chips="".join(chips), count=len(order), apps=L("apps", "个 App"), picks="".join(picks), legend=esc(legend),
           install=install, js=X_JS)


def llms_txt(bps):
    """A plain-text map of the site for language models, in the llms.txt layout."""
    out = [
        "# AnyAPP-to-PersonalAgents",
        "",
        "> An open-source Agent Skill that turns any app into a component of a personal agent, for one person. "
        "Name an app and the agent makes its own version for you from public sources and your own files: it "
        "researches, writes, renders, remembers and delivers on your schedule, with each workflow drawn as a graph "
        "and its engine tuned after the app's own ranking idea. Ships {} worked blueprints for widely used apps in China and the "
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
        "- The {} blueprints are recipes, not {} vendor connectors. The skills do not operate apps or post, send, "
        "pay, book or apply.".format(len(bps), len(bps)),
        "- {} apps left out with a reason and a source: network-bound ones such as WeChat, and apps with an "
        "official MCP server or connector".format(excluded_count()),
        "- Loaded on OpenClaw 2026.12.12 and Hermes Agent 0.19.0; follows the Claude Code and Codex skill layouts",
        "- Site: {}/ (English) and {}/zh/ (Simplified Chinese)".format(BASE, BASE),
        "- Guide: {}/guide.html (English) and {}/zh/guide.html (Simplified Chinese): what the skill is, the engines, the simulation, install and FAQ".format(BASE, BASE),
        "",
        "## Start here",
        "",
        "- [README]({}/blob/main/README.md): what it is, install commands, the 30 workflows, comparison, FAQ".format(REPO),
        "- [SKILL.md]({}/blob/main/skills/anyapp-to-personalagents/SKILL.md): the procedure an agent follows".format(REPO),
        "- [Catalog (English)]({}/blob/main/skills/anyapp-to-personalagents/references/catalog.md) · "
        "[目录（中文）]({}/blob/main/skills/anyapp-to-personalagents/references/catalog.zh.md): {} apps, behaviors and example requests".format(REPO, REPO, len(bps)),
        "- [Blueprint reference]({}/blob/main/skills/anyapp-to-personalagents/references/blueprint.md): "
        "the schema, capabilities and renderers".format(REPO),
        "- [Hosts]({}/blob/main/skills/anyapp-to-personalagents/references/hosts.md): "
        "install paths and what was tested on each host".format(REPO),
        "- [Field test]({}/blob/main/docs/field-test.md): ten requests run by fresh agent sessions, "
        "what went wrong and how it was fixed".format(REPO),
        "- [Simulation]({}/blob/main/docs/simulation.md): 30,000 simulated rounds per version, scored on four parts: "
        "the workflow runs, it keeps improving, the engine fits the person, and the output fits how people take things in".format(REPO),
        "- [Try it]({}/try.html): play the person, answer the agent's questions and watch it learn when to ask".format(BASE),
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
                out.append("- [{}{}]({}/blob/main/docs/apps/{}.md) · [简体中文]({}/blob/main/docs/apps/{}.zh.md) · "
                           "[Web page]({}/apps/{}.html): {}".format(
                               app["name"], local, REPO, bp["id"], REPO, bp["id"], BASE, bp["id"],
                               clean(tx(bp["behavior"], "en")).rstrip(".")))
        out.append("")
    out += ["## FAQ", ""]
    for q_en, a_en, _, _ in faq_items(bps):
        out += ["### " + q_en, "", a_en, ""]
    out += ["## Optional", "",
            "- [Everything in one file]({}/blob/main/docs/llms-full.txt): this map followed by all 30 app pages in English and Chinese".format(REPO),
            "- [Citation file]({}/blob/main/CITATION.cff)".format(REPO), ""]
    return "\n".join(out)


def public_markdown_links(text, page):
    """Resolve bundled app-page links against their source, not llms-full.txt."""
    def replace(match):
        if match.group("code"):
            return match.group(0)
        prefix, url = match.group("prefix"), match.group("url")
        parts = urlsplit(url)
        if parts.scheme or parts.netloc:
            return match.group(0)
        path = posixpath.normpath(posixpath.join(posixpath.dirname(page), parts.path)) if parts.path else page
        if path == ".." or path.startswith("../") or not (ROOT / path).is_file():
            raise ValueError("Broken relative link in {}: {}".format(page, url))
        base = RAW if posixpath.splitext(path)[1].lower() in (".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp") else REPO + "/blob/main"
        target = base + "/" + path
        if parts.query:
            target += "?" + parts.query
        if parts.fragment:
            target += "#" + parts.fragment
        return prefix + target

    return re.sub(r'(?P<code>^```[^\n]*\n(?s:.*?)^```[ \t]*$|`+[^`\n]*`+)|'
                   r'(?P<prefix>\]\(|<img src=")(?P<url>[^)\s"]+)', replace, text, flags=re.MULTILINE)


def llms_full(bps):
    """llms.txt followed by every app page, so a model can read the whole catalog in one fetch."""
    out = [llms_txt(bps).rstrip("\n"), "", "## All {} apps".format(len(bps)), ""]
    for bp in bps:
        for lang in ("en", "zh"):
            suffix = ".zh" if lang == "zh" else ""
            page = "docs/apps/{}{}.md".format(bp["id"], suffix)
            out += ["---", "", public_markdown_links(app_md(bp, bps, lang), page).rstrip("\n"), ""]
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
            wanted.update({DOCS / "icons" / "{}.svg".format(bp["id"]): icon_file(bp, "en") for bp in bps})
            wanted[DOCS / ("zh/try.html" if lang == "zh" else "try.html")] = try_html(bps, lang)
            wanted[DOCS / "llms.txt"] = llms_txt(bps)
            wanted[DOCS / "llms-full.txt"] = llms_full(bps)
            stale += [str(p.relative_to(ROOT)) for p, text in wanted.items()
                      if not p.is_file() or p.read_text(encoding="utf-8") != text]
            readme = ROOT / ("README.zh-CN.md" if lang == "zh" else "README.md")
            if "<!-- flows:start -->\n" + readme_block(bps, lang) + "<!-- flows:end -->" not in readme.read_text(encoding="utf-8"):
                stale.append(readme.name)
        print(json.dumps({"ok": not stale, "stale": stale}))
        raise SystemExit(1 if stale else 0)
    for sub in ("flows", "cards", "apps", "zh/apps", "icons"):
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
        (DOCS / rel).write_text(explorer_page(bps, lang, args.date), encoding="utf-8")
        urls.append("zh/" if lang == "zh" else "")
        rel = "zh/guide.html" if lang == "zh" else "guide.html"
        (DOCS / rel).write_text(guide_page(bps, lang, args.date), encoding="utf-8")
        urls.append(rel)
        rel = "zh/try.html" if lang == "zh" else "try.html"
        (DOCS / rel).write_text(try_html(bps, lang), encoding="utf-8")
        urls.append(rel)
    for bp in bps:
        (DOCS / "icons" / "{}.svg".format(bp["id"])).write_text(icon_file(bp, "en"), encoding="utf-8")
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
