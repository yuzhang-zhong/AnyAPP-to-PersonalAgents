#!/usr/bin/env python3
"""AnyApp kit: the capability probe and the renderers a rebuilt app needs.

Standard library plus optional extras (Pillow, edge-tts, sherpa-onnx, ffmpeg).
Each command prints one JSON object. A missing tool never crashes a pipeline:
the result says ``"degraded": true`` with a reason and the command exits 0.

  caps  [--have web,image,...] [--save DIR]   what this machine and agent can do
  tts   --in SCRIPT --out FILE [--lang zh|en] [--voice V] [--voices A=v1,B=v2]
        speech from a text file or a speaker-tagged script ("A: ...", "B: ...")
        backends in order: edge-tts, sherpa-onnx, piper, say, espeak-ng, espeak
        none available: writes <out>.read-aloud.txt and carries on
  page  --in FILE.json|.md --out FILE.html [--audio FILE]   one self-contained page
  deck  --in CARDS.json|.tsv --out NAME        Anki TSV plus a printable sheet
  ics   --in EVENTS.json --out FILE.ics        calendar events
  cards --in CARDS.json|.md --out DIR          text cards as PNG (needs Pillow)
  video --images A.png B.png --out FILE.mp4 [--audio FILE]   slideshow (needs ffmpeg)
  feed  --in FEED.json --out feed.xml [--base-url URL]       RSS 2.0 for audio

Environment: ANYAPP_TTS_BACKENDS (comma list, or "none"), ANYAPP_NO_FFMPEG=1,
ANYAPP_NO_PILLOW=1, ANYAPP_FONT, ANYAPP_PIPER_MODEL, and for sherpa-onnx
ANYAPP_SHERPA_KIND (vits|matcha|kokoro), ANYAPP_SHERPA_MODEL, ANYAPP_SHERPA_TOKENS,
ANYAPP_SHERPA_DATA_DIR, ANYAPP_SHERPA_LEXICON, ANYAPP_SHERPA_VOCODER,
ANYAPP_SHERPA_VOICES, ANYAPP_SHERPA_SID.
"""
import argparse
import hashlib
import html
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape, quoteattr

TTS_ORDER = ("edge-tts", "sherpa-onnx", "piper", "say", "espeak-ng", "espeak")
DECLARABLE = ("web", "browser", "image", "vision", "schedule", "message", "ocr", "tts")
EDGE_VOICES = {"zh": ("zh-CN-XiaoxiaoNeural", "zh-CN-YunxiNeural"),
               "en": ("en-US-AriaNeural", "en-US-GuyNeural")}
FONT_PATHS = (
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/google-noto-cjk/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/truetype/arphic/uming.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/Library/Fonts/Arial Unicode.ttf",
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/simhei.ttf",
)
LATIN_FONTS = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "C:/Windows/Fonts/arial.ttf",
)
CJK = re.compile(r"[\u2e80-\u9fff\uf900-\ufaff\uff00-\uffef]")
SPEAKER = re.compile(r"^\s*\*{0,2}([A-Za-z\u4e00-\u9fff][\w\u4e00-\u9fff ]{0,15}?)\*{0,2}\s*[:：]\*{0,2}\s*(.+)$")


class Fail(Exception):
    """A user-facing error: printed as JSON on stderr, exit code 2."""


# ---------------------------------------------------------------- helpers

def which(name):
    if name in ("ffmpeg", "ffprobe") and os.environ.get("ANYAPP_NO_FFMPEG"):
        return None
    return shutil.which(name)


def pillow():
    """Return the PIL modules, or None when Pillow is missing or switched off."""
    if os.environ.get("ANYAPP_NO_PILLOW"):
        return None
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return None
    return Image, ImageDraw, ImageFont


def run(cmd, stdin=None, timeout=1800):
    """Run a program from an argument list. Never a shell."""
    return subprocess.run(cmd, input=stdin, capture_output=True, timeout=timeout, check=False)


def read_text(path):
    path = Path(path)
    if not path.is_file():
        raise Fail(f"no file at {path}")
    return path.read_text(encoding="utf-8")


def read_data(path):
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as exc:
        raise Fail(f"{path} is not valid JSON: {exc}")


def write_text(path, text, newline="\n"):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline=newline) as fh:
        fh.write(text)
    return str(path)


def find_font(need_cjk):
    override = os.environ.get("ANYAPP_FONT")
    paths = ([override] if override else []) + list(FONT_PATHS) + ([] if need_cjk else list(LATIN_FONTS))
    return next((p for p in paths if p and Path(p).is_file()), None)


def media_seconds(path):
    """Duration via ffprobe, or the wave header, or None."""
    path = Path(path)
    if which("ffprobe"):
        done = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                    "-of", "default=nw=1:nk=1", str(path)])
        try:
            return round(float(done.stdout.decode().strip()), 2)
        except ValueError:
            pass
    if path.suffix.lower() == ".wav":
        with wave.open(str(path), "rb") as wav:
            return round(wav.getnframes() / float(wav.getframerate()), 2)
    return None


# ---------------------------------------------------------------- caps

def tts_backends():
    """Speech backends usable right now, best first."""
    allowed = os.environ.get("ANYAPP_TTS_BACKENDS")
    if allowed is not None:
        allowed = [a.strip() for a in allowed.split(",") if a.strip()]
        if allowed == ["none"]:
            return []
    found = []
    try:
        import edge_tts  # noqa: F401
        found.append("edge-tts")
    except ImportError:
        pass
    if os.environ.get("ANYAPP_SHERPA_MODEL") and Path(os.environ["ANYAPP_SHERPA_MODEL"]).is_file():
        try:
            import sherpa_onnx  # noqa: F401
            found.append("sherpa-onnx")
        except ImportError:
            pass
    if shutil.which("piper") and os.environ.get("ANYAPP_PIPER_MODEL"):
        found.append("piper")
    if platform.system() == "Darwin" and shutil.which("say"):
        found.append("say")
    found += [name for name in ("espeak-ng", "espeak") if shutil.which(name)]
    return [b for b in found if allowed is None or b in allowed]


def probe(have=()):
    """What this machine can do, plus what the agent says it can do itself."""
    pil = pillow()
    backends = tts_backends()
    detail = {
        "python": platform.python_version(), "platform": platform.system(),
        "ffmpeg": which("ffmpeg"), "ffprobe": which("ffprobe"), "tts_backends": backends,
        "pillow": getattr(sys.modules.get("PIL"), "__version__", True) if pil else None,
        "cjk_font": find_font(True), "tesseract": shutil.which("tesseract"),
        "pandoc": shutil.which("pandoc"), "cron": shutil.which("crontab") or shutil.which("cron"),
    }
    caps = {"write": True, "files": True, "tts": bool(backends), "ffmpeg": bool(detail["ffmpeg"]),
            "image": bool(pil), "ocr": bool(detail["tesseract"]), "schedule": bool(detail["cron"]),
            "web": False, "browser": False, "vision": False, "message": False}
    declared = [h for h in have if h]
    unknown = [h for h in declared if h not in DECLARABLE]
    if unknown:
        raise Fail("--have accepts: " + ", ".join(DECLARABLE))
    for name in declared:
        caps[name] = True
    return {"caps": caps, "declared": declared, "detail": detail}


def cmd_caps(args):
    result = probe([h.strip() for h in (args.have or "").split(",")])
    if args.save:
        result["saved"] = write_text(Path(args.save) / "caps.json", json.dumps(result, indent=2) + "\n")
    return result


# ---------------------------------------------------------------- tts

def parse_script(path):
    """Segments [{speaker, text}] from JSON, or from text with optional "A: ..." tags."""
    raw = read_text(path)
    if Path(path).suffix.lower() == ".json":
        data = json.loads(raw)
        rows = data.get("segments", []) if isinstance(data, dict) else data
        return [{"speaker": r.get("speaker"), "text": str(r["text"]).strip()}
                for r in rows if isinstance(r, dict) and str(r.get("text", "")).strip()]
    body = re.sub(r"\A---\n.*?\n---\n", "", raw, flags=re.S)
    segments = []
    for line in body.splitlines():
        line = line.strip()
        if not line or line.startswith(("#", "```", "<!--", "---", ">")):
            continue
        match = SPEAKER.match(line)
        speaker, text = (match.group(1).strip(), match.group(2)) if match else (None, line)
        text = re.sub(r"[*_`]+", "", re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)).strip()
        if text:
            segments.append({"speaker": speaker, "text": text})
    return segments


def voice_for(speaker, order, lang, args):
    """Explicit --voices mapping, then --voice, then alternate defaults by speaker."""
    mapping = dict(pair.split("=", 1) for pair in (args.voices or "").split(",") if "=" in pair)
    if speaker in mapping:
        return mapping[speaker]
    if args.voice:
        return args.voice
    return order.index(speaker) % 2 if speaker in order else 0


def synth_edge(text, voice, lang, out, args):
    import asyncio
    import edge_tts
    name = voice if isinstance(voice, str) else EDGE_VOICES.get(lang, EDGE_VOICES["en"])[voice]
    path = out.with_suffix(".mp3")
    asyncio.run(edge_tts.Communicate(text, name).save(str(path)))
    return path


_SHERPA = {}


def sherpa_engine():
    if "tts" not in _SHERPA:
        import sherpa_onnx
        env = lambda key: os.environ.get("ANYAPP_SHERPA_" + key, "")  # noqa: E731
        kind = env("KIND") or "vits"
        model = sherpa_onnx.OfflineTtsModelConfig(provider="cpu", num_threads=2)
        if kind == "matcha":
            model.matcha = sherpa_onnx.OfflineTtsMatchaModelConfig(
                acoustic_model=env("MODEL"), vocoder=env("VOCODER"), lexicon=env("LEXICON"),
                tokens=env("TOKENS"), data_dir=env("DATA_DIR"))
        elif kind == "kokoro":
            model.kokoro = sherpa_onnx.OfflineTtsKokoroModelConfig(
                model=env("MODEL"), voices=env("VOICES"), tokens=env("TOKENS"), data_dir=env("DATA_DIR"))
        else:
            model.vits = sherpa_onnx.OfflineTtsVitsModelConfig(
                model=env("MODEL"), lexicon=env("LEXICON"), tokens=env("TOKENS"), data_dir=env("DATA_DIR"))
        _SHERPA["tts"] = sherpa_onnx.OfflineTts(sherpa_onnx.OfflineTtsConfig(model=model))
    return _SHERPA["tts"]


def synth_sherpa(text, voice, lang, out, args):
    import array
    sid = int(voice) if isinstance(voice, int) or str(voice).isdigit() else 0
    sid += int(os.environ.get("ANYAPP_SHERPA_SID", "0") or 0) if not isinstance(voice, str) else 0
    audio = sherpa_engine().generate(text, sid=sid, speed=args.rate)
    pcm = array.array("h", (max(-32768, min(32767, int(s * 32767))) for s in audio.samples))
    if sys.byteorder == "big":
        pcm.byteswap()
    path = out.with_suffix(".wav")
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(audio.sample_rate)
        wav.writeframes(pcm.tobytes())
    return path


def synth_cli(builder):
    def synth(text, voice, lang, out, args):
        path = out.with_suffix(".wav")
        cmd, stdin = builder(text, voice, lang, path)
        done = run(cmd, stdin=stdin)
        if done.returncode != 0 or not path.is_file() or path.stat().st_size < 64:
            raise RuntimeError(done.stderr.decode(errors="replace")[-300:] or "no audio written")
        return path
    return synth


def espeak_cmd(binary):
    def build(text, voice, lang, path):
        name = voice if isinstance(voice, str) else ({"zh": "cmn" if binary == "espeak-ng" else "zh"}.get(lang, "en"))
        return [binary, "-v", name, "-w", str(path), text], None
    return build


SYNTH = {
    "edge-tts": synth_edge,
    "sherpa-onnx": synth_sherpa,
    "piper": synth_cli(lambda text, voice, lang, path: (
        ["piper", "--model", os.environ.get("ANYAPP_PIPER_MODEL", ""), "--output_file", str(path)],
        text.encode("utf-8"))),
    "say": synth_cli(lambda text, voice, lang, path: (
        ["say"] + (["-v", voice] if isinstance(voice, str) else [])
        + ["-o", str(path), "--data-format=LEI16@22050", text], None)),
    "espeak-ng": synth_cli(espeak_cmd("espeak-ng")),
    "espeak": synth_cli(espeak_cmd("espeak")),
}


def join_audio(parts, out):
    """Join segment files into `out`. ffmpeg when present, else stdlib for wav/mp3."""
    out = Path(out)
    if which("ffmpeg"):
        with tempfile.TemporaryDirectory() as tmp:
            listing = Path(tmp) / "parts.txt"
            listing.write_text("".join("file '%s'\n" % str(p).replace("'", "'\\''") for p in parts),
                               encoding="utf-8")
            codec = {".mp3": ["-c:a", "libmp3lame", "-q:a", "4"], ".wav": ["-c:a", "pcm_s16le"],
                     ".m4a": ["-c:a", "aac", "-b:a", "128k"]}.get(out.suffix.lower(), [])
            done = run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
                        "-vn"] + codec + [str(out)])
        if done.returncode == 0 and out.is_file():
            return out
    kinds = {p.suffix.lower() for p in parts}
    if kinds == {".mp3"}:
        out = out.with_suffix(".mp3")
        with open(out, "wb") as fh:
            for part in parts:
                fh.write(part.read_bytes())
        return out
    if kinds != {".wav"}:
        raise RuntimeError("cannot join mixed audio without ffmpeg")
    out = out.with_suffix(".wav")
    with wave.open(str(out), "wb") as dst:
        for index, part in enumerate(parts):
            with wave.open(str(part), "rb") as src:
                if index == 0:
                    dst.setparams(src.getparams())
                dst.writeframes(src.readframes(src.getnframes()))
    return out


def cmd_tts(args):
    segments = parse_script(args.input)
    if not segments:
        raise Fail("the script has no speakable lines")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    chars = sum(len(s["text"]) for s in segments)
    lang = args.lang or ("zh" if CJK.search(" ".join(s["text"] for s in segments)) else "en")
    order = []
    for seg in segments:
        if seg["speaker"] and seg["speaker"] not in order:
            order.append(seg["speaker"])
    errors = {}
    for backend in tts_backends():
        with tempfile.TemporaryDirectory() as tmp:
            try:
                parts = [SYNTH[backend](seg["text"], voice_for(seg["speaker"], order, lang, args), lang,
                                        Path(tmp) / f"seg{index:04d}", args)
                         for index, seg in enumerate(segments)]
                final = join_audio(parts, out)
            except Exception as exc:  # a broken backend must not stop the pipeline
                errors[backend] = str(exc)[:300]
                continue
        return {"ok": True, "backend": backend, "out": str(final), "segments": len(segments),
                "chars": chars, "lang": lang, "speakers": order, "seconds": media_seconds(final),
                "tried": errors}
    lines = [(f"{s['speaker']}: " if s["speaker"] else "") + s["text"] for s in segments]
    fallback = write_text(str(out) + ".read-aloud.txt", "\n\n".join(lines) + "\n")
    return {"ok": True, "backend": None, "fallback": "text", "degraded": True, "out": fallback,
            "segments": len(segments), "chars": chars, "lang": lang, "speakers": order,
            "reason": "no speech backend available", "tried": errors}


# ---------------------------------------------------------------- page

PAGE_CSS = """
:root{color-scheme:light dark;--bg:#fbfaf7;--fg:#1c1b19;--mute:#6b6a66;--line:#e4e1da;--card:#fff;--acc:#2f6f5e}
@media(prefers-color-scheme:dark){:root{--bg:#141413;--fg:#ecebe7;--mute:#a09f9a;--line:#2e2d2a;--card:#1e1d1b;--acc:#7fc8b2}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);
font:17px/1.65 system-ui,-apple-system,"PingFang SC","Noto Sans CJK SC","Microsoft YaHei",sans-serif}
main{max-width:42rem;margin:0 auto;padding:1.5rem 1.1rem 4rem}h1{font-size:1.7rem;line-height:1.25;margin:.4rem 0}
h2{font-size:1.15rem;margin:2rem 0 .5rem;padding-top:1rem;border-top:1px solid var(--line)}
.sub,.foot{color:var(--mute)}.foot{font-size:.85rem;margin-top:3rem}audio{width:100%;margin:1rem 0}
ul{padding-left:1.2rem}li{margin:.3rem 0}.check{list-style:none;padding:0}
.check label{display:flex;gap:.6rem;align-items:flex-start;padding:.45rem 0;border-bottom:1px solid var(--line)}
.check input{margin-top:.4rem;width:1.1rem;height:1.1rem;accent-color:var(--acc)}
.check input:checked+span{color:var(--mute);text-decoration:line-through}
.cards{display:grid;gap:.8rem;grid-template-columns:repeat(auto-fill,minmax(15rem,1fr))}
.flip{background:var(--card);border:1px solid var(--line);border-radius:.8rem;padding:1rem;min-height:6.5rem;
text-align:left;font:inherit;color:inherit;cursor:pointer;width:100%}
.flip .back{display:none;color:var(--acc)}.flip.on .back{display:block}.flip.on .front{color:var(--mute);font-size:.9rem}
"""
PAGE_JS = """
document.querySelectorAll('.flip').forEach(function(b){b.addEventListener('click',function(){b.classList.toggle('on')})});
var key='anyapp-check-'+document.body.dataset.key,saved={};
try{saved=JSON.parse(localStorage.getItem(key)||'{}')}catch(e){}
document.querySelectorAll('.check input').forEach(function(c,i){c.checked=!!saved[i];
c.addEventListener('change',function(){saved[i]=c.checked;try{localStorage.setItem(key,JSON.stringify(saved))}catch(e){}})});
"""


def page_from_markdown(text):
    """A small, safe subset: # title, ## sections, lists, - [ ] checklist, Q:/A: cards."""
    doc = {"title": "", "sections": [], "cards": [], "checklist": []}
    section, question, para = None, None, []

    def flush():
        if para:
            target = section if section is not None else new_section("")
            target["body"] = (target.get("body", "") + "\n\n" + " ".join(para)).strip()
            para.clear()

    def new_section(heading):
        doc["sections"].append({"heading": heading, "body": "", "items": []})
        return doc["sections"][-1]

    for line in text.splitlines():
        stripped = line.strip()
        check = re.match(r"^[-*] \[[ xX]\] (.+)$", stripped)
        if not stripped:
            flush()
        elif stripped.startswith("# ") and not doc["title"]:
            doc["title"] = stripped[2:].strip()
        elif stripped.startswith("#"):
            flush()
            section = new_section(stripped.lstrip("#").strip())
        elif check:
            doc["checklist"].append(check.group(1))
        elif re.match(r"^[-*] ", stripped):
            flush()
            section = section if section is not None else new_section("")
            section["items"].append(stripped[2:].strip())
        elif re.match(r"^Q[:：]", stripped):
            question = stripped[2:].strip()
        elif re.match(r"^A[:：]", stripped) and question:
            doc["cards"].append({"front": question, "back": stripped[2:].strip()})
            question = None
        else:
            para.append(stripped)
    flush()
    return doc


def render_page(doc, audio=None):
    esc = html.escape
    title = str(doc.get("title") or "Untitled")
    parts = [f"<h1>{esc(title)}</h1>"]
    if doc.get("subtitle"):
        parts.append(f'<p class="sub">{esc(str(doc["subtitle"]))}</p>')
    audio = audio or doc.get("audio")
    if audio:
        parts.append(f'<audio controls preload="metadata" src="{esc(str(audio), quote=True)}"></audio>')
    for section in doc.get("sections") or []:
        if section.get("heading"):
            parts.append(f"<h2>{esc(str(section['heading']))}</h2>")
        for block in re.split(r"\n\s*\n", str(section.get("body") or "")):
            if block.strip():
                parts.append("<p>" + esc(block.strip()).replace("\n", "<br>") + "</p>")
        if section.get("items"):
            parts.append("<ul>" + "".join(f"<li>{esc(str(i))}</li>" for i in section["items"]) + "</ul>")
    if doc.get("cards"):
        parts.append('<div class="cards">' + "".join(
            f'<button class="flip" type="button"><div class="front">{esc(str(c.get("front", "")))}</div>'
            f'<div class="back">{esc(str(c.get("back", "")))}</div></button>'
            for c in doc["cards"]) + "</div>")
    if doc.get("checklist"):
        parts.append('<ul class="check">' + "".join(
            f'<li><label><input type="checkbox"><span>{esc(str(item))}</span></label></li>'
            for item in doc["checklist"]) + "</ul>")
    if doc.get("footer"):
        parts.append(f'<p class="foot">{esc(str(doc["footer"]))}</p>')
    key = hashlib.sha256(title.encode("utf-8")).hexdigest()[:12]
    lang = esc(str(doc.get("lang") or ("zh" if CJK.search(title) else "en")), quote=True)
    return (f'<!doctype html>\n<html lang="{lang}"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{esc(title)}</title><style>{PAGE_CSS}</style></head>"
            f'<body data-key="{key}"><main>\n' + "\n".join(parts)
            + f"\n</main><script>{PAGE_JS}</script></body></html>\n")


def cmd_page(args):
    source = Path(args.input)
    doc = read_data(source) if source.suffix.lower() == ".json" else page_from_markdown(read_text(source))
    if not isinstance(doc, dict):
        raise Fail("page input must be a JSON object or markdown")
    out = write_text(args.out, render_page(doc, args.audio))
    return {"ok": True, "out": out, "sections": len(doc.get("sections") or []),
            "cards": len(doc.get("cards") or []), "checklist": len(doc.get("checklist") or []),
            "audio": args.audio or doc.get("audio")}


# ---------------------------------------------------------------- deck

def load_cards(path):
    path = Path(path)
    if path.suffix.lower() == ".json":
        data = read_data(path)
        rows = data.get("cards", []) if isinstance(data, dict) else data
    else:
        rows = []
        for line in read_text(path).splitlines():
            cells = line.split("\t")
            if line.strip() and not line.startswith("#") and len(cells) >= 2:
                rows.append({"front": cells[0], "back": cells[1], "tag": cells[2] if len(cells) > 2 else ""})
    cards = [{"front": str(r.get("front", "")).strip(), "back": str(r.get("back", "")).strip(),
              "tag": str(r.get("tag") or "").strip()} for r in rows if isinstance(r, dict)]
    return [c for c in cards if c["front"] and c["back"]]


def cmd_deck(args):
    cards = load_cards(args.input)
    if not cards:
        raise Fail("no cards with both a front and a back")
    base = Path(args.out)
    base = base.with_suffix("") if base.suffix.lower() in (".tsv", ".html") else base
    clean = lambda s: re.sub(r"[\t\r\n]+", " ", s)  # noqa: E731
    tsv = "#separator:tab\n#html:false\n#tags column:3\n" + "".join(
        f"{clean(c['front'])}\t{clean(c['back'])}\t{clean(c['tag']).replace(' ', '_')}\n" for c in cards)
    rows = "".join(f"<tr><td>{html.escape(c['front'])}</td><td>{html.escape(c['back'])}</td></tr>" for c in cards)
    sheet = ('<!doctype html>\n<html><head><meta charset="utf-8"><title>Cards</title><style>'
             "body{font:15px/1.5 system-ui,sans-serif;margin:2rem}table{border-collapse:collapse;width:100%}"
             "td{border:1px solid #999;padding:.6rem;vertical-align:top;width:50%}"
             "tr{page-break-inside:avoid}</style></head><body><table>" + rows + "</table></body></html>\n")
    return {"ok": True, "cards": len(cards), "tsv": write_text(str(base) + ".tsv", tsv),
            "sheet": write_text(str(base) + ".html", sheet),
            "import_hint": "Anki: File > Import, pick the .tsv; the header lines set tab separation and tags."}


# ---------------------------------------------------------------- ics

def ics_text(value):
    return (str(value).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
            .replace("\r\n", "\\n").replace("\n", "\\n"))


def ics_fold(line):
    """Fold at 75 octets as RFC 5545 asks, never inside a UTF-8 character."""
    out, current = [], ""
    for char in line:
        if len((current + char).encode("utf-8")) > (75 if not out else 74):
            out.append(current)
            current = ""
        current += char
    out.append(current)
    return "\r\n ".join(out)


def ics_when(value):
    """Return (is_date_only, datetime) for 'YYYY-MM-DD' or an ISO date-time."""
    text = str(value)
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
            return True, datetime.fromisoformat(text)
        return False, datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise Fail(f"bad event time {value!r}: use YYYY-MM-DD or YYYY-MM-DDTHH:MM")


def ics_stamp(moment, name, tz=None):
    if moment.tzinfo is not None:
        return f"{name}:{moment.astimezone(timezone.utc):%Y%m%dT%H%M%SZ}"
    return f"{name};TZID={tz}:{moment:%Y%m%dT%H%M%S}" if tz else f"{name}:{moment:%Y%m%dT%H%M%S}"


def cmd_ics(args):
    data = read_data(args.input)
    events = data.get("events", []) if isinstance(data, dict) else data
    if not events:
        raise Fail("no events")
    stamp = args.stamp or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//anyapp-to-personalagents//kit//EN",
             "CALSCALE:GREGORIAN"]
    for index, event in enumerate(events):
        title = event.get("title") or event.get("summary")
        if not title or not event.get("start"):
            raise Fail(f"event {index + 1} needs a title and a start")
        all_day, start = ics_when(event["start"])
        uid = hashlib.sha256(f"{title}|{event['start']}|{index}".encode("utf-8")).hexdigest()[:20]
        lines += ["BEGIN:VEVENT", f"UID:{uid}@anyapp", f"DTSTAMP:{stamp}"]
        if all_day:
            end = ics_when(event["end"])[1] if event.get("end") else start + timedelta(days=1)
            lines += [f"DTSTART;VALUE=DATE:{start:%Y%m%d}", f"DTEND;VALUE=DATE:{end:%Y%m%d}"]
        else:
            end = (ics_when(event["end"])[1] if event.get("end")
                   else start + timedelta(minutes=float(event.get("minutes", 30))))
            lines += [ics_stamp(start, "DTSTART", event.get("tz")), ics_stamp(end, "DTEND", event.get("tz"))]
        lines.append("SUMMARY:" + ics_text(title))
        for field, name in (("description", "DESCRIPTION"), ("location", "LOCATION")):
            if event.get(field):
                lines.append(f"{name}:" + ics_text(event[field]))
        if event.get("rrule"):
            lines.append("RRULE:" + re.sub(r"[\r\n]", "", str(event["rrule"])))
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    out = write_text(args.out, "\r\n".join(ics_fold(line) for line in lines) + "\r\n", newline="")
    return {"ok": True, "out": out, "events": len(events)}


# ---------------------------------------------------------------- cards (PNG)

def wrap_text(draw, text, font, width):
    """Wrap by measured width: word by word for Latin, character by character for CJK."""
    lines = []
    for paragraph in str(text).split("\n"):
        tokens = re.findall(r"[\u2e80-\u9fff\uf900-\ufaff\uff00-\uffef]|[^\s\u2e80-\u9fff\uf900-\ufaff\uff00-\uffef]+|\s+",
                            paragraph)
        line = ""
        for token in tokens:
            if draw.textlength(line + token, font=font) <= width or not line.strip():
                line += token
            else:
                lines.append(line.rstrip())
                line = token.lstrip()
        lines.append(line.rstrip())
    return lines


def load_card_texts(path):
    path = Path(path)
    if path.suffix.lower() == ".json":
        data = read_data(path)
        rows = data.get("cards", []) if isinstance(data, dict) else data
        return [{"title": str(r.get("title") or r.get("front") or ""),
                 "body": str(r.get("body") or r.get("back") or ""),
                 "footer": str(r.get("footer") or "")} for r in rows if isinstance(r, dict)]
    cards = []
    for chunk in re.split(r"^\s*---\s*$", read_text(path), flags=re.M):
        lines = [line for line in chunk.strip().splitlines()]
        if lines:
            cards.append({"title": lines[0].lstrip("# ").strip(), "body": "\n".join(lines[1:]).strip(),
                          "footer": ""})
    return cards


def cmd_cards(args):
    cards = load_card_texts(args.input)
    if not cards:
        raise Fail("no cards to draw")
    pil = pillow()
    if not pil:
        return {"ok": True, "degraded": True, "reason": "Pillow is not installed", "files": [],
                "hint": "pip install Pillow, or deliver the cards as a page with `kit.py page`"}
    need_cjk = bool(CJK.search(json.dumps(cards, ensure_ascii=False)))
    font_path = find_font(need_cjk)
    if not font_path:
        return {"ok": True, "degraded": True, "files": [],
                "reason": "no CJK font found" if need_cjk else "no usable font found",
                "hint": "set ANYAPP_FONT to a .ttf/.ttc file"}
    Image, ImageDraw, ImageFont = pil
    width, height, pad = args.width, args.height, round(args.width * 0.09)
    fonts = {"title": ImageFont.truetype(font_path, round(width * 0.068)),
             "body": ImageFont.truetype(font_path, round(width * 0.042)),
             "footer": ImageFont.truetype(font_path, round(width * 0.03))}
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    files = []
    for index, card in enumerate(cards, 1):
        image = Image.new("RGB", (width, height), args.background)
        draw = ImageDraw.Draw(image)
        y = pad
        for part, fill, gap in (("title", args.ink, 0.6), ("body", args.ink, 0.45)):
            size = fonts[part].size
            for line in wrap_text(draw, card[part], fonts[part], width - 2 * pad) if card[part] else []:
                if y + size > height - 2 * pad:
                    break
                draw.text((pad, y), line, font=fonts[part], fill=fill)
                y += round(size * (1.3 if part == "title" else 1.55))
            y += round(size * gap)
        footer = card["footer"] or f"{index}/{len(cards)}"
        draw.text((pad, height - pad - fonts["footer"].size), footer, font=fonts["footer"], fill=args.accent)
        path = outdir / f"card-{index:02d}.png"
        image.save(path)
        files.append(str(path))
    return {"ok": True, "files": files, "font": font_path, "size": [width, height]}


# ---------------------------------------------------------------- video

def cmd_video(args):
    images = [Path(p) for p in args.images]
    missing = [str(p) for p in images if not p.is_file()]
    if missing or (args.audio and not Path(args.audio).is_file()):
        raise Fail("missing input: " + ", ".join(missing or [args.audio]))
    if not which("ffmpeg"):
        return {"ok": True, "degraded": True, "reason": "ffmpeg not found", "out": None,
                "hint": "deliver the images and the audio separately, or install ffmpeg"}
    total = media_seconds(args.audio) if args.audio else None
    each = args.seconds or (total / len(images) if total else 3.0)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        listing = Path(tmp) / "frames.txt"
        rows = []
        for image in images + images[-1:]:  # the concat demuxer needs the last file twice
            rows.append("file '%s'\nduration %.3f\n" % (str(image.resolve()).replace("'", "'\\''"), each))
        listing.write_text("".join(rows), encoding="utf-8")
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(listing)]
        if args.audio:
            cmd += ["-i", str(args.audio)]
        cmd += ["-vf", f"scale={args.width}:-2:flags=lanczos,format=yuv420p", "-r", "30",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "23"]
        cmd += ["-c:a", "aac", "-b:a", "128k", "-shortest"] if args.audio else ["-t", f"{each * len(images):.3f}"]
        done = run(cmd + ["-movflags", "+faststart", str(out)])
    if done.returncode != 0 or not out.is_file():
        return {"ok": False, "degraded": True, "out": None,
                "reason": "ffmpeg failed: " + done.stderr.decode(errors="replace")[-300:]}
    return {"ok": True, "out": str(out), "images": len(images), "seconds_per_image": round(each, 2),
            "seconds": media_seconds(out)}


# ---------------------------------------------------------------- feed

def cmd_feed(args):
    data = read_data(args.input)
    if not isinstance(data, dict) or not data.get("title"):
        raise Fail("feed input needs a title and items")
    out = Path(args.out)
    base = (args.base_url or data.get("link") or "").rstrip("/")
    items = []
    for item in data.get("items") or []:
        name = item.get("file") or ""
        url = item.get("url") or (f"{base}/{name}" if base and name else name)
        local = out.parent / name if name else None
        size = item.get("bytes") or (local.stat().st_size if local and local.is_file() else 0)
        when = item.get("date")
        stamp = datetime.fromisoformat(str(when)) if when else datetime.now(timezone.utc)
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=timezone.utc)
        kind = {".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".wav": "audio/wav"}.get(
            Path(name or url).suffix.lower(), "audio/mpeg")
        guid = item.get("id") or hashlib.sha256(f"{item.get('title')}|{url}".encode("utf-8")).hexdigest()[:16]
        items.append(
            f"<item><title>{xml_escape(str(item.get('title', '')))}</title>"
            f"<description>{xml_escape(str(item.get('description', '')))}</description>"
            f"<guid isPermaLink=\"false\">{xml_escape(str(guid))}</guid>"
            f"<pubDate>{format_datetime(stamp)}</pubDate>"
            f"<enclosure url={quoteattr(str(url))} length=\"{int(size)}\" type=\"{kind}\"/></item>")
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>'
           f"<title>{xml_escape(str(data['title']))}</title>"
           f"<link>{xml_escape(base or 'about:blank')}</link>"
           f"<description>{xml_escape(str(data.get('description', '')))}</description>"
           f"<language>{xml_escape(str(data.get('language', 'en')))}</language>\n"
           + "\n".join(items) + "\n</channel></rss>\n")
    return {"ok": True, "out": write_text(out, xml), "items": len(items), "base_url": base or None}


# ---------------------------------------------------------------- CLI

class JsonParser(argparse.ArgumentParser):
    def error(self, message):
        sys.stderr.write(json.dumps({"error": message, "usage": self.format_usage().strip()}) + "\n")
        sys.exit(2)


def build_parser():
    parser = JsonParser(prog="kit.py", description=__doc__,
                        formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")

    def add(name, fn, text, needs_io=True):
        sp = sub.add_parser(name, help=text, description=text)
        sp.set_defaults(fn=fn)
        if needs_io:
            sp.add_argument("--in", dest="input", required=True, metavar="FILE", help="input file")
            sp.add_argument("--out", required=True, metavar="PATH", help="where to write")
        return sp

    sp = add("caps", cmd_caps, "probe what this machine and agent can do", needs_io=False)
    sp.add_argument("--have", metavar="A,B", help="capabilities the agent has itself: " + ", ".join(DECLARABLE))
    sp.add_argument("--save", metavar="DIR", help="also write DIR/caps.json for app.py")
    sp = add("tts", cmd_tts, "speech from a text file or a speaker-tagged script")
    sp.add_argument("--lang", choices=("zh", "en"), help="default: guessed from the text")
    sp.add_argument("--voice", help="one voice for every line")
    sp.add_argument("--voices", metavar="A=V1,B=V2", help="a voice per speaker tag")
    sp.add_argument("--rate", type=float, default=1.0, help="speed where the backend supports it")
    add("page", cmd_page, "one self-contained HTML page").add_argument("--audio", metavar="FILE")
    add("deck", cmd_deck, "Anki TSV plus a printable sheet")
    add("ics", cmd_ics, "calendar events").add_argument("--stamp", help=argparse.SUPPRESS)
    sp = add("cards", cmd_cards, "text cards as PNG files in a folder")
    sp.add_argument("--width", type=int, default=1080)
    sp.add_argument("--height", type=int, default=1350)
    sp.add_argument("--background", default="#fbfaf7")
    sp.add_argument("--ink", default="#1c1b19")
    sp.add_argument("--accent", default="#2f6f5e")
    sp = add("video", cmd_video, "slideshow mp4 from images and optional audio", needs_io=False)
    sp.add_argument("--images", nargs="+", required=True, metavar="FILE")
    sp.add_argument("--audio", metavar="FILE")
    sp.add_argument("--out", required=True, metavar="FILE.mp4")
    sp.add_argument("--seconds", type=float, help="seconds per image (default: spread over the audio)")
    sp.add_argument("--width", type=int, default=1080)
    add("feed", cmd_feed, "RSS 2.0 for audio units").add_argument("--base-url", metavar="URL")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "fn", None):
        parser.error("choose a command (see --help)")
    try:
        result = args.fn(args)
    except Fail as exc:
        sys.stderr.write(json.dumps({"error": str(exc)}, ensure_ascii=False) + "\n")
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
