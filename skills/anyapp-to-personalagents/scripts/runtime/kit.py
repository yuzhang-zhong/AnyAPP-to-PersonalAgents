#!/usr/bin/env python3
"""AnyApp kit: the capability probe and the renderers a rebuilt app needs.

Standard library plus optional extras (Pillow, edge-tts, sherpa-onnx, ffmpeg).
Each command prints one JSON object. A missing tool never crashes a pipeline:
the result says ``"degraded": true`` with a reason and the command exits 0.

  formats [COMMAND]                           a complete input example for each renderer
  caps  [--have web,image,...] [--save DIR]   what this machine and agent can do
  tts   --in SCRIPT --out FILE [--lang CODE] [--voice V] [--voices A=v1,B=v2]
        [--estimate | --sample] [--gap S] [--no-normalize] [--force]
        speech from a text file. A line is spoken exactly as written; "A: ..." and
        "B: ..." are speakers only in a script that uses such tags throughout.
        "[pause 8]" on its own line is 8 seconds of silence; "[at 05:00]" waits until
        that clock time; a blank line is a short gap.
        backends in order: edge-tts, sherpa-onnx, piper, say, espeak-ng, espeak
        none available: writes <out>.read-aloud.txt and carries on
  page  --in FILE.json|.md --out FILE.html [--audio FILE] [--embed-audio] [--embed-images]
        one self-contained page: headings, lists, tables, links, photos, cards, checklist
  deck  --in CARDS.json|.tsv --out NAME [--tag T]   Anki TSV plus a printable sheet
  ics   --in EVENTS.json --out FILE.ics        calendar events, repeats and reminders
  cards --in CARDS.json|.md --out DIR          text cards as PNG (needs Pillow)
  video --images A.png B.png --out FILE.mp4 [--audio FILE]   slideshow (needs ffmpeg)
  cut   --in CUTLIST.csv --out FILE.mp4 [--check] [--target S] [--captions FILE.srt]
        a rough cut: the shots of a cut list joined into one mp4 (needs ffmpeg)
  feed  --in FEED.json --out feed.xml [--base-url URL]       RSS 2.0 for audio
  photos --images FILE_OR_FOLDER... [--out FILE.json]
        photos in the order taken, by day; soft and look-alike shots marked (needs Pillow)
  timecheck --transcript FILE --plan FILE.md [--target MINUTES] [--questions N]
        a watch plan's cuts: in the transcript, in order, adding up; notes inside the cuts
  shopping --recipes A.md B.md ... [--home FILE] [--avoid FILE] [--out list.md]
        one shopping list from the recipes' ingredient lists, amounts added up
  pdf   --images PAGE1 PAGE2 ... --out FILE.pdf              page images as one PDF (needs Pillow)
  costs --in COSTS.json [--people N] [--budget N] [--budget-per-person N] [--out card.md]
        a check, not a renderer: every price times its count, the total and the share per
        person against the budget, and a cost card of five lines or fewer built from them
  roundtable --in ROUNDTABLE.json [--recommend] [--no-web] [--max-words N] [--out answer.md]
        a check that also writes: three or four positions, each with holders, a claim, evidence,
        an opened source and its weakest point; each dispute marked fact, forecast or values;
        what would change the answer; a recommendation only with --recommend
  paper --in STORIES.json [--now T] [--max N] [--recent FILE] [--out paper.md]
        a check that also writes: each story's sources and report times, stories older than
        --max-age hours unless marked update, single sources marked, repeats of recent
        headlines, teaser words in headlines to review, and the paper as Markdown
  weather --forecast FORECAST.json --points POINTS.json [--now T] [--max-age 12] [--out brief.txt]
        a check, not a renderer: the forecast hours for each decision point, clothes and
        rain gear by the person's thresholds, go or move for plans, warnings first, and
        a problem when the forecast is older than --max-age hours or misses a point
  compare --source FILE --result FILE [--avoid FILE] [--terms FILE] [--structure] [--no-longer]
        a check, not a renderer: the numbers, length and terms of an edit or a
        translation against its source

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
from collections import Counter
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import quote as url_quote
from xml.sax.saxutils import escape as xml_escape, quoteattr

TTS_ORDER = ("edge-tts", "sherpa-onnx", "piper", "say", "espeak-ng", "espeak")
DECLARABLE = ("web", "browser", "image", "vision", "schedule", "message", "ocr", "tts")
EDGE_VOICES = {"zh": ("zh-CN-XiaoxiaoNeural", "zh-CN-YunxiNeural"),
               "en": ("en-US-AriaNeural", "en-US-GuyNeural"),
               "es": ("es-ES-ElviraNeural", "es-ES-AlvaroNeural"),
               "fr": ("fr-FR-DeniseNeural", "fr-FR-HenriNeural"),
               "de": ("de-DE-KatjaNeural", "de-DE-ConradNeural"),
               "ja": ("ja-JP-NanamiNeural", "ja-JP-KeitaNeural"),
               "ko": ("ko-KR-SunHiNeural", "ko-KR-InJoonNeural"),
               "pt": ("pt-BR-FranciscaNeural", "pt-BR-AntonioNeural"),
               "it": ("it-IT-ElsaNeural", "it-IT-DiegoNeural"),
               "ru": ("ru-RU-SvetlanaNeural", "ru-RU-DmitryNeural"),
               "ar": ("ar-SA-ZariyahNeural", "ar-SA-HamedNeural"),
               "hi": ("hi-IN-SwaraNeural", "hi-IN-MadhurNeural")}
# Characters per second at normal speed, for sizing a script before it is voiced.
PACE = {"zh": 4.5, "ja": 7.0, "ko": 6.0}
PACE_DEFAULT = 15.0
LOUDNORM = "loudnorm=I=-16:TP=-1.5:LRA=11"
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
PAUSE = re.compile(r"^(?:\[\s*(?:pause|silence|停顿|静音)\s*[:：]?\s*(\d+(?:\.\d+)?)\s*(?:s|sec|seconds|秒)?\s*\]"
                   r"|<!--\s*pause\s+(\d+(?:\.\d+)?)\s*-->)$", re.I)
AT = re.compile(r"^\[\s*(?:at|@)\s*(?:(\d{1,2}):)?(\d{1,3}):(\d{2})\s*\]$", re.I)
ACCENTED = re.compile(r"[ñáéíóúüçàèìòùâêîôûäößãõœ¿¡]", re.I)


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
    # schedule is declared, never guessed: a crontab on the PATH cannot start an agent turn
    caps = {"write": True, "files": True, "tts": bool(backends), "ffmpeg": bool(detail["ffmpeg"]),
            "image": bool(pil), "ocr": bool(detail["tesseract"]), "schedule": False,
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

def spoken(text):
    """Strip markdown that should not be read out."""
    return re.sub(r"[*_`]+", "", re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)).strip()


def parse_script(path, declared=(), gap=0.0):
    """Items in order: {"speaker", "text"}, {"pause": seconds} or {"at": clock seconds}.

    A line is spoken as written. Its "Name:" prefix is a speaker only when the name was
    declared (--voices, --speakers, or `speakers:` in the front matter) or when the script
    is plainly a dialogue: some tag repeats, there are at most four, and tagged lines are
    at least a third of all lines. So "For example: ..." in a one-host script stays whole.
    """
    raw = read_text(path)
    if Path(path).suffix.lower() == ".json":
        data = json.loads(raw)
        rows = data.get("segments", []) if isinstance(data, dict) else data
        items = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            if row.get("pause") is not None:
                items.append({"pause": float(row["pause"])})
            elif row.get("at") is not None:
                items.append({"at": float(row["at"])})
            elif str(row.get("text", "")).strip():
                items.append({"speaker": row.get("speaker"), "text": str(row["text"]).strip()})
        return items
    declared = {d.strip() for d in declared if d and d.strip()}
    front = re.match(r"\A---\n(.*?)\n---\n", raw, flags=re.S)
    if front:
        named = re.search(r"^speakers\s*[:：]\s*(.+)$", front.group(1), flags=re.M | re.I)
        if named:
            declared |= {n.strip() for n in re.split(r"[,，、]", named.group(1)) if n.strip()}
    rows, blank = [], False
    for line in (raw[front.end():] if front else raw).splitlines():
        line = line.strip()
        pause, at = PAUSE.match(line), AT.match(line)
        if pause:
            rows.append(("pause", float(pause.group(1) or pause.group(2))))
        elif at:
            rows.append(("at", int(at.group(1) or 0) * 3600 + int(at.group(2)) * 60 + int(at.group(3))))
        elif not line:
            blank = True
            continue
        elif line.startswith(("#", "```", "<!--", "---", ">")):
            continue
        else:
            if blank and rows and rows[-1][0] == "line":
                rows.append(("gap", gap))
            match = SPEAKER.match(line)
            rows.append(("line", match.group(1).strip() if match else None,
                         match.group(2) if match else None, line))
        blank = False
    lines = [r for r in rows if r[0] == "line"]
    counts = {}
    for row in lines:
        if row[1]:
            counts[row[1]] = counts.get(row[1], 0) + 1
    dialogue = (any(n >= 2 for n in counts.values()) and len(counts) <= 4
                and sum(counts.values()) * 3 >= len(lines))
    real = declared | (set(counts) if dialogue else set())
    items = []
    for row in rows:
        if row[0] == "line":
            speaker = row[1] if row[1] in real else None
            text = spoken(row[2] if speaker else row[3])
            if text:
                items.append({"speaker": speaker, "text": text})
        elif row[0] == "at":
            items.append({"at": float(row[1])})
        elif row[1] > 0:
            items.append({"pause": float(row[1])})
    return items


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
    name = voice if isinstance(voice, str) else EDGE_VOICES.get(lang[:2], EDGE_VOICES["en"])[voice]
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
    engine = sherpa_engine()
    voices = int(getattr(engine, "num_speakers", 0) or 0)
    if voices and sid >= voices:  # a model with fewer voices than the script has speakers
        _SHERPA["short_of_voices"] = voices
        sid %= voices
    audio = engine.generate(text, sid=sid, speed=args.rate)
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
        name = voice if isinstance(voice, str) else ("cmn" if lang == "zh" and binary == "espeak-ng" else lang)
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


def audio_format(path):
    """(sample rate, channels) of an audio file, or (24000, 1) when it cannot be read."""
    path = Path(path)
    if path.suffix.lower() == ".wav":
        try:
            with wave.open(str(path), "rb") as wav:
                return wav.getframerate(), wav.getnchannels()
        except (wave.Error, EOFError):
            pass
    if which("ffprobe"):
        done = run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                    "stream=sample_rate,channels", "-of", "csv=p=0", str(path)])
        cells = done.stdout.decode().strip().split(",")
        if len(cells) >= 2 and cells[0].isdigit() and cells[1].isdigit():
            return int(cells[0]), int(cells[1])
    return 24000, 1


def make_silence(seconds, like, path):
    """Silence in the same format as `like`, so it joins cleanly. None when it cannot be made."""
    like, path = Path(like), Path(path)
    if like.suffix.lower() == ".wav":
        with wave.open(str(like), "rb") as src:
            params = src.getparams()
        out = path.with_suffix(".wav")
        with wave.open(str(out), "wb") as dst:
            dst.setparams(params)
            frame = b"\x00" * (params.sampwidth * params.nchannels)
            left = int(round(seconds * params.framerate))
            while left > 0:
                chunk = min(left, params.framerate)
                dst.writeframes(frame * chunk)
                left -= chunk
        return out
    if which("ffmpeg"):
        rate, channels = audio_format(like)
        out = path.with_suffix(like.suffix)
        done = run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                    f"anullsrc=r={rate}:cl={'mono' if channels == 1 else 'stereo'}",
                    "-t", f"{seconds:.3f}", str(out)])
        if done.returncode == 0 and out.is_file():
            return out
    return None


def join_audio(parts, out, normalize=False):
    """Join segment files into `out`. ffmpeg when present, else stdlib for wav/mp3."""
    out = Path(out)
    if which("ffmpeg"):
        with tempfile.TemporaryDirectory() as tmp:
            listing = Path(tmp) / "parts.txt"
            listing.write_text("".join("file '%s'\n" % str(p).replace("'", "'\\''") for p in parts),
                               encoding="utf-8")
            codec = {".mp3": ["-c:a", "libmp3lame", "-q:a", "4"], ".wav": ["-c:a", "pcm_s16le"],
                     ".m4a": ["-c:a", "aac", "-b:a", "128k"]}.get(out.suffix.lower(), [])
            tune = ["-af", LOUDNORM, "-ar", str(audio_format(parts[0])[0])] if normalize else []
            done = run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
                        "-vn"] + tune + codec + [str(out)])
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


def can_speak(backend, lang):
    """Can this backend pronounce this language? Unknown engines get the benefit of the doubt."""
    if backend == "edge-tts":
        return lang[:2] in EDGE_VOICES
    if backend == "sherpa-onnx":
        return lang[:2] in [c.strip() for c in os.environ.get("ANYAPP_SHERPA_LANGS", "zh,en").split(",")]
    return True


def pace(lang, rate):
    return PACE.get(lang[:2], PACE_DEFAULT) * (rate or 1.0)


def voice_items(items, backend, lang, order, out, args, warnings):
    """Speak every line, make every silence, join. Returns (file, seconds of silence, normalized)."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        sequence, clock, first, silent = [], 0.0, None, 0.0
        for index, item in enumerate(items):
            if "text" in item:
                part = SYNTH[backend](item["text"], voice_for(item["speaker"], order, lang, args), lang,
                                      tmp / f"seg{index:04d}", args)
                first = first or part
                length = media_seconds(part)
                if length is not None and length < 0.3 and len(item["text"]) > 3:
                    warnings.append(f"line {index + 1} came out {length:.2f} s long, probably not spoken: "
                                    + item["text"][:40])
                clock = None if clock is None or length is None else clock + length
                sequence.append(part)
            else:
                if "at" in item:
                    if clock is None:
                        warnings.append("[at] needs audio lengths; install ffmpeg (ffprobe) for this voice engine")
                        continue
                    wait = item["at"] - clock
                    if wait < 0:
                        warnings.append(f"the cue at {int(item['at'] // 60):02d}:{int(item['at'] % 60):02d} "
                                        f"starts {-wait:.0f} s late: the lines before it run long")
                        continue
                else:
                    wait = item["pause"]
                if wait > 0:
                    sequence.append(("silence", wait))
                    silent += wait
                    clock = None if clock is None else clock + wait
        if first is None:
            raise RuntimeError("nothing was voiced")
        parts = []
        for index, entry in enumerate(sequence):
            if isinstance(entry, tuple):
                quiet = make_silence(entry[1], first, tmp / f"gap{index:04d}")
                if quiet is None:
                    warnings.append("pauses were skipped: this voice engine writes mp3 and ffmpeg is missing")
                    silent -= entry[1]
                    continue
                entry = quiet
            parts.append(entry)
        normalize = bool(which("ffmpeg")) and not args.no_normalize
        return join_audio(parts, out, normalize=normalize), round(silent, 2), normalize


def cmd_tts(args):
    mapping = dict(pair.split("=", 1) for pair in (args.voices or "").split(",") if "=" in pair)
    declared = list(mapping) + (args.speakers or "").split(",")
    items = parse_script(args.input, declared, args.gap)
    segments = [i for i in items if "text" in i]
    if not segments:
        raise Fail("the script has no speakable lines")
    out = Path(args.out)
    chars = sum(len(s["text"]) for s in segments)
    everything = " ".join(s["text"] for s in segments)
    lang = (args.lang or ("zh" if CJK.search(everything) else "en")).lower()
    warnings = []
    if not args.lang and lang == "en" and ACCENTED.search(everything):
        warnings.append("the script has accented letters and no --lang: it will be read with an English "
                        "voice. Pass --lang es, fr, de, pt ... for the right one.")
    order = []
    for seg in segments:
        if seg["speaker"] and seg["speaker"] not in order:
            order.append(seg["speaker"])
    marked = [i for i in items if "pause" in i]
    base = {"segments": len(segments), "chars": chars, "lang": lang, "speakers": order,
            "pauses": {"count": len(marked), "seconds": round(sum(i["pause"] for i in marked), 2)}}
    last_cue = max([i["at"] for i in items if "at" in i] or [0])
    guess = round(max(chars / pace(lang, args.rate) + base["pauses"]["seconds"], last_cue), 1)
    if args.estimate:
        return dict(base, ok=True, estimate=True, seconds=guess, chars_per_minute=round(pace(lang, args.rate) * 60),
                    note="A guess from a typical pace; engines differ by a third or more. `--sample` voices "
                         "the opening and measures this engine: trust that number, not this one.")
    if args.sample:
        budget, kept = (70 if lang[:2] in PACE else 220), []
        for seg in segments:
            kept.append(seg)
            budget -= len(seg["text"])
            if budget <= 0:
                break
        items, out = kept, out.with_name(out.stem + ".sample" + out.suffix)
    out.parent.mkdir(parents=True, exist_ok=True)
    errors = {}
    for backend in tts_backends():
        if not can_speak(backend, lang) and not args.force:
            errors[backend] = f"this engine does not speak {lang}; --force uses it anyway, with the wrong accent"
            continue
        if not can_speak(backend, lang):
            warnings.append(f"{backend} does not speak {lang}: the audio will have the wrong accent")
        try:
            final, silent, normalized = voice_items(items, backend, lang, order, out, args, warnings)
        except Exception as exc:  # a broken backend must not stop the pipeline
            errors[backend] = str(exc)[:300]
            continue
        if backend == "sherpa-onnx" and _SHERPA.pop("short_of_voices", 0) and len(order) > 1:
            warnings.append(f"this voice model has fewer voices than the script has speakers ({len(order)}): "
                            "some speakers sound the same. Tell the person, or write the script for one host.")
        seconds = media_seconds(final)
        result = dict(base, ok=True, backend=backend, out=str(final), seconds=seconds,
                      normalized=normalized, tried=errors)
        if final.suffix.lower() != Path(args.out).suffix.lower():
            result["note"] = (f"written as {final.suffix} because ffmpeg is missing; "
                              f"{Path(args.out).suffix} needs ffmpeg")
        if args.sample:
            voiced = sum(len(i["text"]) for i in items)
            rate = voiced / seconds if seconds else pace(lang, args.rate)
            result.update(sample=True, sample_chars=voiced, chars_per_minute=round(rate * 60),
                          full_estimate_seconds=round(max(chars / rate + base["pauses"]["seconds"], last_cue), 1),
                          note="This file is only the opening, kept for listening to the voice. "
                               "Run again without --sample for the whole script.")
        if warnings:
            result["warnings"] = warnings
        return result
    lines = []
    for item in items:
        if "text" in item:
            lines.append((f"{item['speaker']}: " if item["speaker"] else "") + item["text"])
        elif item.get("pause", 0) >= 1:
            lines.append(f"[pause {item['pause']:g}]")
        elif "at" in item:
            lines.append(f"[at {int(item['at'] // 60):02d}:{int(item['at'] % 60):02d}]")
    fallback = write_text(str(out) + ".read-aloud.txt", "\n\n".join(lines) + "\n")
    reason = "no speech backend available"
    if errors and all("does not speak" in e for e in errors.values()):
        reason = f"no installed voice engine speaks {lang}"
    result = dict(base, ok=True, backend=None, fallback="text", degraded=True, out=fallback,
                  reason=reason, tried=errors, estimated_seconds=guess)
    if warnings:
        result["warnings"] = warnings
    return result


# ---------------------------------------------------------------- page

PAGE_CSS = """
:root{color-scheme:light dark;--bg:#fbfaf7;--fg:#1c1b19;--mute:#6b6a66;--line:#e4e1da;--card:#fff;--acc:#2f6f5e}
@media(prefers-color-scheme:dark){:root{--bg:#141413;--fg:#ecebe7;--mute:#a09f9a;--line:#2e2d2a;--card:#1e1d1b;--acc:#7fc8b2}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);
font:17px/1.65 system-ui,-apple-system,"PingFang SC","Noto Sans CJK SC","Microsoft YaHei",sans-serif}
main{max-width:42rem;margin:0 auto;padding:1.5rem 1.1rem 4rem}h1{font-size:1.7rem;line-height:1.25;margin:.4rem 0}
h2{font-size:1.15rem;margin:2rem 0 .5rem;padding-top:1rem;border-top:1px solid var(--line)}
h3{font-size:1rem;margin:1.2rem 0 .3rem}hr{border:0;border-top:1px solid var(--line);margin:1.5rem 0}
.sub,.foot{color:var(--mute)}.foot{font-size:.85rem;margin-top:3rem}audio{width:100%;margin:1rem 0}
ul,ol{padding-left:1.4rem}li{margin:.3rem 0}.check{list-style:none;padding:0}a{color:var(--acc)}
code{background:var(--card);border:1px solid var(--line);border-radius:.3rem;padding:0 .3rem;font-size:.9em}
.grid{overflow-x:auto}table{border-collapse:collapse;margin:1rem 0}th,td{border:1px solid var(--line);padding:.4rem .7rem;text-align:left}
th{background:var(--card)}
.check label{display:flex;gap:.6rem;align-items:flex-start;padding:.45rem 0;border-bottom:1px solid var(--line)}
.check input{margin-top:.4rem;width:1.1rem;height:1.1rem;accent-color:var(--acc)}
.check input:checked+span{color:var(--mute);text-decoration:line-through}
.cards{display:grid;gap:.8rem;grid-template-columns:repeat(auto-fill,minmax(15rem,1fr))}
.flip{background:var(--card);border:1px solid var(--line);border-radius:.8rem;padding:1rem;min-height:6.5rem;
text-align:left;font:inherit;color:inherit;cursor:pointer;width:100%}
.photos{display:grid;gap:.8rem;grid-template-columns:repeat(auto-fill,minmax(12rem,1fr));margin:1rem 0}
figure{margin:0}figure img{width:100%;height:auto;display:block;border-radius:.5rem}
figcaption{color:var(--mute);font-size:.9rem;margin-top:.3rem}
.flip .back{display:none;color:var(--acc)}.flip.on .back{display:block}.flip.on .front{color:var(--mute);font-size:.9rem}
"""
PAGE_JS = """
document.querySelectorAll('.flip').forEach(function(b){b.addEventListener('click',function(){b.classList.toggle('on')})});
var key='anyapp-check-'+document.body.dataset.key,saved={};
try{saved=JSON.parse(localStorage.getItem(key)||'{}')}catch(e){}
document.querySelectorAll('.check input').forEach(function(c,i){c.checked=!!saved[i];
c.addEventListener('change',function(){saved[i]=c.checked;try{localStorage.setItem(key,JSON.stringify(saved))}catch(e){}})});
"""


def table_cells(line):
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def page_from_markdown(text):
    """A small, safe subset: # title, ## sections, ### headings inside a section, --- rules,
    paragraphs, - and 1. lists, | tables |, - [ ] checklist (gathered at the foot), Q:/A: cards,
    ![caption](photo.jpg) on its own line (neighbouring photos form a grid). Inline: **bold**, *italic*, `code`, [text](url), bare URLs."""
    doc = {"title": "", "sections": [], "cards": [], "checklist": []}
    state = {"section": None, "question": None, "para": []}

    def section():
        if state["section"] is None:
            doc["sections"].append({"heading": "", "blocks": []})
            state["section"] = doc["sections"][-1]
        return state["section"]

    def flush():
        if state["para"]:
            section()["blocks"].append({"p": "\n".join(state["para"])})
            state["para"] = []

    def extend(kind, value):
        blocks = section()["blocks"]
        if not blocks or kind not in blocks[-1]:
            blocks.append({kind: []})
        blocks[-1][kind].append(value)

    for line in text.splitlines():
        stripped = line.strip()
        check = re.match(r"^[-*] \[[ xX]\] (.+)$", stripped)
        numbered = re.match(r"^\d{1,3}[.)、]\s+(.+)$", stripped)
        picture = re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)", stripped)
        if not stripped:
            flush()
        elif picture:
            flush()
            extend("photos", {"src": picture.group(2).strip(), "caption": picture.group(1).strip()})
        elif stripped.startswith("# ") and not doc["title"]:
            doc["title"] = stripped[2:].strip()
        elif re.match(r"^#{3,6} ", stripped):               # a heading inside the section
            flush()
            section()["blocks"].append({"h3": stripped.lstrip("#").strip()})
        elif stripped.startswith("#"):
            flush()
            doc["sections"].append({"heading": stripped.lstrip("#").strip(), "blocks": []})
            state["section"] = doc["sections"][-1]
        elif re.fullmatch(r"(-{3,}|\*{3,}|_{3,})", stripped):
            flush()
            section()["blocks"].append({"hr": True})
        elif check:
            flush()
            doc["checklist"].append(check.group(1))
        elif re.match(r"^[-*] ", stripped):
            flush()
            extend("ul", stripped[2:].strip())
        elif numbered:
            flush()
            extend("ol", numbered.group(1).strip())
        elif stripped.startswith("|") and stripped.endswith("|") and len(stripped) > 2:
            flush()
            if re.fullmatch(r"\|?[\s:|-]+\|?", stripped):      # the |---|---| line: first row is a header
                blocks = section()["blocks"]
                if blocks and "table" in blocks[-1]:
                    blocks[-1]["header"] = True
            else:
                extend("table", table_cells(stripped))
        elif re.match(r"^Q[:：]", stripped):
            flush()
            state["question"] = stripped[2:].strip()
        elif re.match(r"^A[:：]", stripped) and state["question"]:
            doc["cards"].append({"front": state["question"], "back": stripped[2:].strip()})
            state["question"] = None
        else:
            state["para"].append(stripped)
    flush()
    return doc


def inline(text):
    """Escape everything, then allow bold, italic, code and links to http(s), mailto or local files."""
    out = html.escape(str(text))
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    out = re.sub(r"\[([^\]]+)\]\(((?:https?://|mailto:)[^)\s]+|[\w.][\w./%#?=&;~-]*)\)",
                 r'<a href="\2">\1</a>', out)
    out = re.sub(r"(?<![\"=>/\w])(https?://[^\s<]*[^\s<.,;:!?)\]）。，；：！？])", r'<a href="\1">\1</a>', out)
    out = re.sub(r"\*\*(?!\s)(.+?)(?<!\s)\*\*", r"<strong>\1</strong>", out)
    return re.sub(r"(?<![*\w])\*(?![\s*])(.+?)(?<![\s*])\*(?![*\w])", r"<em>\1</em>", out)


def render_blocks(section):
    parts = []
    for block in section.get("blocks") or []:
        if block.get("p"):
            parts.append("<p>" + inline(block["p"]).replace("\n", "<br>") + "</p>")
        if block.get("h3"):
            parts.append("<h3>" + inline(block["h3"]) + "</h3>")
        if block.get("hr"):
            parts.append("<hr>")
        for tag in ("ul", "ol"):
            if block.get(tag):
                parts.append(f"<{tag}>" + "".join(f"<li>{inline(i)}</li>" for i in block[tag]) + f"</{tag}>")
        if block.get("photos"):
            figures = []
            for photo in block["photos"]:
                image = (f'<img src="{html.escape(str(photo["src"]), quote=True)}" loading="lazy" '
                         f'alt="{html.escape(str(photo.get("caption") or ""), quote=True)}">') if photo.get("src") else ""
                caption = f'<figcaption>{inline(photo["caption"])}</figcaption>' if photo.get("caption") else ""
                figures.append(f"<figure>{image}{caption}</figure>")
            parts.append('<div class="photos">' + "".join(figures) + "</div>")
        if block.get("table"):
            rows = [[str(c) for c in row] for row in block["table"]]
            head = rows.pop(0) if block.get("header") and rows else None
            body = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>" for row in rows)
            top = "<tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr>" if head else ""
            parts.append(f'<div class="grid"><table>{top}{body}</table></div>')
    for block in re.split(r"\n\s*\n", str(section.get("body") or "")):
        if block.strip():
            parts.append("<p>" + inline(block.strip()).replace("\n", "<br>") + "</p>")
    if section.get("items"):
        tag = "ol" if section.get("ordered") else "ul"
        parts.append(f"<{tag}>" + "".join(f"<li>{inline(i)}</li>" for i in section["items"]) + f"</{tag}>")
    return parts


def render_page(doc, audio=None):
    esc = html.escape
    title = str(doc.get("title") or "Untitled")
    parts = [f"<h1>{esc(title)}</h1>"]
    if doc.get("subtitle"):
        parts.append(f'<p class="sub">{esc(str(doc["subtitle"]))}</p>')
    if audio:
        parts.append(f'<audio controls preload="metadata" src="{esc(str(audio), quote=True)}"></audio>')
    for section in doc.get("sections") or []:
        if section.get("heading"):
            parts.append(f"<h2>{esc(str(section['heading']))}</h2>")
        parts += render_blocks(section)
    if doc.get("cards"):
        parts.append('<div class="cards">' + "".join(
            f'<button class="flip" type="button"><div class="front">{inline(c.get("front", ""))}</div>'
            f'<div class="back">{inline(c.get("back", ""))}'
            + (f'<br><em>{inline(c["example"])}</em>' if c.get("example") else "") + "</div></button>"
            for c in doc["cards"]) + "</div>")
    if doc.get("checklist"):
        parts.append('<ul class="check">' + "".join(
            f'<li><label><input type="checkbox"><span>{inline(item)}</span></label></li>'
            for item in doc["checklist"]) + "</ul>")
    if doc.get("footer"):
        parts.append(f'<p class="foot">{inline(doc["footer"])}</p>')
    key = hashlib.sha256(title.encode("utf-8")).hexdigest()[:12]
    lang = esc(str(doc.get("lang") or ("zh" if CJK.search(title) else "en")), quote=True)
    return (f'<!doctype html>\n<html lang="{lang}"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{esc(title)}</title><style>{PAGE_CSS}</style></head>"
            f'<body data-key="{key}"><main>\n' + "\n".join(parts)
            + f"\n</main><script>{PAGE_JS}</script></body></html>\n")


def page_audio(audio, out, embed, warnings):
    """Where the page should point for its audio: beside the page, or inside it."""
    if not audio or re.match(r"^[a-z][a-z0-9+.-]*:", str(audio), re.I):
        return audio
    path = Path(str(audio)).expanduser()
    if embed:
        if not path.is_file():
            raise Fail(f"no audio file at {path}")
        size = path.stat().st_size
        if size > 15 * 1024 * 1024:
            warnings.append(f"the audio is {size / 1048576:.0f} MB; an embedded page this large is slow to "
                            "open and hard to send. Keep the audio beside the page instead.")
        import base64
        kind = {".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".wav": "audio/wav", ".ogg": "audio/ogg"}.get(
            path.suffix.lower(), "audio/mpeg")
        return f"data:{kind};base64," + base64.b64encode(path.read_bytes()).decode("ascii")
    if not path.is_absolute() and not path.exists():
        return str(audio)                       # already relative to the page, as the caller wrote it
    relative = os.path.relpath(path.resolve(), Path(out).resolve().parent).replace(os.sep, "/")
    if relative.startswith(".."):
        warnings.append("the audio is outside the page's folder, so the page plays it only on this machine. "
                        "Put the audio beside the page, or use --embed-audio for one file that works anywhere.")
    return relative


def image_data(path):
    """An image as a data: address; with Pillow it is turned upright and kept under 1600 px a side."""
    import base64
    kind = {".png": "image/png", ".gif": "image/gif", ".webp": "image/webp", ".svg": "image/svg+xml"}.get(
        path.suffix.lower(), "image/jpeg")
    raw = path.read_bytes()
    if pillow() and kind != "image/svg+xml":
        import io
        from PIL import ImageOps
        try:
            with pillow()[0].open(path) as img:
                small = ImageOps.exif_transpose(img).convert("RGB")
            small.thumbnail((1600, 1600))
            buffer = io.BytesIO()
            small.save(buffer, "JPEG", quality=85)
            raw, kind = buffer.getvalue(), "image/jpeg"
        except Exception:                                    # not readable as an image: embed the bytes as they are
            pass
    return f"data:{kind};base64," + base64.b64encode(raw).decode("ascii")


def page_images(doc, source, out, embed, warnings):
    """Point each photo at its file beside the page, or put it inside the page. Returns (count, missing)."""
    count, size, missing, outside = 0, 0, [], False
    for section in doc.get("sections") or []:
        for block in section.get("blocks") or []:
            for photo in block.get("photos") or []:
                count += 1
                src = str(photo.get("src") or "")
                if re.match(r"^[a-z][a-z0-9+.-]+:", src, re.I):     # a web address would not open offline
                    missing.append(src)
                    photo["src"] = ""
                    continue
                path = Path(src).expanduser()
                if not path.is_absolute():
                    path = Path(source).resolve().parent / path
                if not path.is_file():
                    missing.append(src)
                    photo["src"] = ""
                elif embed:
                    photo["src"] = image_data(path)
                    size += len(photo["src"])
                else:
                    relative = os.path.relpath(path.resolve(), Path(out).resolve().parent).replace(os.sep, "/")
                    outside = outside or relative.startswith("..")
                    photo["src"] = url_quote(relative)
    if missing:
        warnings.append(f"{len(missing)} image(s) are not on the page: no file at the path given "
                        "(a path is read from the input file's folder), or a web address")
    if outside:
        warnings.append("some images are outside the page's folder, so the page shows them only on this machine. "
                        "Copy them beside the page first, or use --embed-images for one file that works anywhere.")
    if size > 25 * 1024 * 1024:
        warnings.append(f"the embedded images make the page {size / 1048576:.0f} MB, which is slow to open and "
                        "hard to send. Keep the images beside the page instead.")
    return count, missing


def cmd_page(args):
    source = Path(args.input)
    doc = read_data(source) if source.suffix.lower() == ".json" else page_from_markdown(read_text(source))
    if not isinstance(doc, dict):
        raise Fail("page input must be a JSON object or markdown")
    warnings = []
    audio = page_audio(args.audio or doc.get("audio"), args.out, args.embed_audio, warnings)
    images, missing = page_images(doc, source, args.out, args.embed_images, warnings)
    out = write_text(args.out, render_page(doc, audio))
    result = {"ok": True, "out": out, "sections": len(doc.get("sections") or []),
              "cards": len(doc.get("cards") or []), "checklist": len(doc.get("checklist") or []),
              "audio": "embedded" if str(audio or "").startswith("data:") else audio}
    if images:
        result.update(images=images, missing_images=missing)
    if warnings:
        result["warnings"] = warnings
    return result


# ---------------------------------------------------------------- deck

def load_cards(path):
    """Cards from a JSON list, the engine's own cards.json, or TSV (front, back, tag, example)."""
    path = Path(path)
    if path.suffix.lower() == ".json":
        data = read_data(path)
        rows = data.get("cards", []) if isinstance(data, dict) else data
    else:
        rows = []
        for line in read_text(path).splitlines():
            cells = line.split("\t")
            if line.strip() and not line.startswith("#") and len(cells) >= 2:
                rows.append({"front": cells[0], "back": cells[1], "tag": cells[2] if len(cells) > 2 else "",
                             "example": cells[3] if len(cells) > 3 else ""})
    text = lambda row, key: str(row.get(key) or "").strip()  # noqa: E731
    cards = [{key: text(r, key) for key in ("front", "back", "tag", "example", "source")}
             for r in rows if isinstance(r, dict)]
    return [c for c in cards if c["front"] and c["back"]]


def cmd_deck(args):
    cards = load_cards(args.input)
    if args.tag:
        cards = [c for c in cards if c["tag"] == args.tag]
    if not cards:
        raise Fail("no cards with both a front and a back" + (f" and the tag {args.tag}" if args.tag else ""))
    base = Path(args.out)
    base = base.with_suffix("") if base.suffix.lower() in (".tsv", ".html") else base
    clean = lambda s: re.sub(r"[\t\r\n]+", " ", s)  # noqa: E731
    rich = any(c["example"] for c in cards)       # an example needs a second line on the back
    esc = html.escape if rich else (lambda s: s)
    tsv = f"#separator:tab\n#html:{'true' if rich else 'false'}\n#tags column:3\n"
    for card in cards:
        back = esc(clean(card["back"]))
        if card["example"]:
            back += "<br><i>" + esc(clean(card["example"])) + "</i>"
        tsv += f"{esc(clean(card['front']))}\t{back}\t{clean(card['tag']).replace(' ', '_')}\n"
    zh = bool(CJK.search(" ".join(c["front"] + c["back"] for c in cards)))
    title = args.title or ("卡片" if zh else "Cards")
    rows = "".join(
        f"<tr><td>{html.escape(c['front'])}</td><td>{html.escape(c['back'])}"
        + (f"<br><i>{html.escape(c['example'])}</i>" if c["example"] else "")
        + (f"<br><small>{html.escape(c['source'])}</small>" if c["source"] else "") + "</td></tr>"
        for c in cards)
    sheet = (f'<!doctype html>\n<html lang="{"zh" if zh else "en"}"><head><meta charset="utf-8">'
             f"<title>{html.escape(title)}</title><style>"
             "body{font:15px/1.5 system-ui,sans-serif;margin:2rem}table{border-collapse:collapse;width:100%}"
             "td{border:1px solid #999;padding:.6rem;vertical-align:top;width:50%}small{color:#777}"
             f"tr{{page-break-inside:avoid}}</style></head><body><h1>{html.escape(title)}</h1><table>"
             + rows + "</table></body></html>\n")
    return {"ok": True, "cards": len(cards), "tsv": write_text(str(base) + ".tsv", tsv),
            "sheet": write_text(str(base) + ".html", sheet),
            "import_hint": "Anki: File > Import, pick the .tsv; the header lines set tab separation and tags."}


# ---------------------------------------------------------------- costs

def money_text(value, symbol):
    text = f"{value:,.2f}".rstrip("0").rstrip(".") if value % 1 else f"{value:,.0f}"
    return f"{symbol}{text}" if symbol and len(symbol) <= 2 and not symbol.isalpha() else f"{text} {symbol}".strip()


def cmd_costs(args):
    data = read_data(args.input)
    rows = data.get("items", []) if isinstance(data, dict) else data
    if not isinstance(rows, list) or not rows:
        raise Fail("no items: give a list of {item, amount, per, qty, currency, seen}")
    settings = data if isinstance(data, dict) else {}
    people = args.people or settings.get("people") or 1
    budget = args.budget if args.budget is not None else settings.get("budget")
    each_budget = args.budget_per_person if args.budget_per_person is not None else settings.get("budget_per_person")
    default_currency = settings.get("currency") or ""
    lines, unpriced, undated, currencies = [], [], [], set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        name = str(row.get("item") or row.get("name") or "").strip()
        try:
            amount = float(str(row.get("amount")).replace(",", ""))
        except (TypeError, ValueError):
            unpriced.append(name or "?")
            continue
        qty = float(row.get("qty") or 1)
        per_person = str(row.get("per") or "group").lower() in ("person", "people", "each", "人", "每人")
        line_total = round(amount * qty * (people if per_person else 1), 2)
        currency = str(row.get("currency") or default_currency)
        currencies.add(currency)
        if not row.get("seen"):
            undated.append(name)
        lines.append({"item": name, "amount": amount, "qty": qty, "per": "person" if per_person else "group",
                      "total": line_total, "currency": currency, "seen": row.get("seen")})
    problems = []
    if unpriced:
        problems.append({"problem": "unpriced", "items": unpriced})
    if len(currencies) > 1:
        problems.append({"problem": "mixed_currencies", "currencies": sorted(currencies)})
    out = {"lines": lines, "people": people}
    if len(currencies) <= 1 and lines:
        symbol = next(iter(currencies)) if currencies else ""
        total = round(sum(x["total"] for x in lines), 2)
        share = round(total / people, 2)
        out.update(total=total, per_person=share, currency=symbol)
        if budget is not None and total > float(budget) + 0.005:
            problems.append({"problem": "over_budget", "total": total, "budget": float(budget),
                             "over_by": round(total - float(budget), 2)})
        if each_budget is not None and share > float(each_budget) + 0.005:
            problems.append({"problem": "over_budget_per_person", "per_person": share,
                             "budget_per_person": float(each_budget), "over_by": round(share - float(each_budget), 2)})
        zh = bool(CJK.search(" ".join(x["item"] for x in lines)))
        ranked = sorted(lines, key=lambda x: -x["total"])
        shown, rest = (ranked, []) if len(ranked) <= 4 else (ranked[:3], ranked[3:])
        card = ["# " + ("费用合计" if zh else "Cost")]
        card += [f"- {x['item']} {money_text(x['total'], symbol)}" for x in shown]
        if rest:
            card.append(f"- {'其他' if zh else 'Other'} {len(rest)} {'项' if zh else 'items'} "
                        f"{money_text(round(sum(x['total'] for x in rest), 2), symbol)}")
        tail = (f"合计 {money_text(total, symbol)}" if zh else f"Total {money_text(total, symbol)}")
        if people > 1:
            tail += (f"，每人 {money_text(share, symbol)}" if zh else f", {money_text(share, symbol)} each")
        card.append(tail)
        out["card"] = "\n".join(card) + "\n"
        if args.out:
            out["out"] = write_text(args.out, out["card"])
    if undated:
        out["undated"] = undated
        out["note"] = ("这些价格没有 `seen` 查询日期，卡片上没法注明日期；重新查一次，或者在卡片上说明。"
                       if CJK.search(" ".join(undated)) else
                       "Prices without a `seen` date cannot be dated on the cards; look them up again or say so.")
    out["problems"] = problems
    out["ok"] = not problems
    return out


# ---------------------------------------------------------------- weather

CLOTHES = (  # lowest feels-like temperature in the window, in degrees Celsius
    (26, "light clothes", "短袖薄衣"),
    (20, "a light long sleeve", "薄长袖"),
    (14, "a light jacket", "薄外套"),
    (6, "a warm jacket", "厚外套"),
    (0, "a winter coat", "冬季大衣"),
    (-273, "a down coat, gloves and a hat", "羽绒服、手套和帽子"),
)


def weather_time(value, tz):
    """An ISO time as a naive local time; an offset is turned into the forecast's own zone first."""
    try:
        moment = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        raise Fail(f"bad time {value!r}: use YYYY-MM-DDTHH:MM")
    if moment.tzinfo is not None:
        moment = moment.astimezone(tz) if tz else moment
        moment = moment.replace(tzinfo=None)
    return moment


def weather_number(hour, *names):
    for name in names:
        value = hour.get(name)
        if value is None or value == "":
            continue
        try:
            return float(value)
        except (TypeError, ValueError):
            continue
    return None


def weather_fmt(value):
    return f"{value:g}" if value is not None else "?"


def cmd_weather(args):
    forecast = read_data(args.forecast)
    if not isinstance(forecast, dict):
        raise Fail("the forecast file must be an object with source, issued and places")
    plan = read_data(args.points)
    points = plan.get("points", []) if isinstance(plan, dict) else plan
    if not isinstance(points, list) or not points:
        raise Fail("no decision points: give a list of {name, place, start, end, kind}")
    profile = plan.get("profile", {}) if isinstance(plan, dict) else {}
    problems = []
    issued_raw = forecast.get("issued")
    tz = None
    if issued_raw:
        aware = datetime.fromisoformat(str(issued_raw).replace("Z", "+00:00"))
        tz = aware.tzinfo
    issued = weather_time(issued_raw, tz) if issued_raw else None
    now = weather_time(args.now, tz) if args.now else (datetime.now(tz).replace(tzinfo=None) if tz
                                                         else datetime.now())
    source = str(forecast.get("source") or "").strip()
    if not source:
        problems.append({"problem": "no_source"})
    age = None
    if issued is None:
        problems.append({"problem": "no_issue_time"})
    else:
        age = round((now - issued).total_seconds() / 3600, 1)
        if age > args.max_age:
            problems.append({"problem": "stale_forecast", "age_hours": age, "max_hours": args.max_age})
        elif age < -0.5:
            problems.append({"problem": "issued_in_the_future", "issued": str(issued_raw)})
    rain_gear = float(args.rain_gear if args.rain_gear is not None
                      else profile.get("rain_gear_above_percent", 40))
    aqi_limit = float(args.aqi_limit if args.aqi_limit is not None else profile.get("aqi_limit", 150))
    wind_unit = str(forecast.get("wind_unit") or "force")
    wind_default = {"force": 6, "km/h": 39, "kmh": 39, "m/s": 10.8, "mph": 25, "kn": 22, "knots": 22}.get(
        wind_unit.lower(), 6)
    wind_limit = float(args.wind_limit if args.wind_limit is not None else profile.get("wind_limit", wind_default))
    feels_cold = bool(args.feels_cold or profile.get("feels_cold"))
    places = forecast.get("places") or {}
    hours_by_place = {}
    for place, hours in places.items():
        rows = []
        for hour in hours or []:
            if isinstance(hour, dict) and hour.get("time"):
                rows.append((weather_time(hour["time"], tz), hour))
        hours_by_place[place] = sorted(rows, key=lambda x: x[0])
    warnings = []
    for item in forecast.get("warnings") or []:
        if not isinstance(item, dict):
            continue
        start = weather_time(item["from"], tz) if item.get("from") else None
        end = weather_time(item["until"], tz) if item.get("until") else None
        warnings.append((item, start, end))
        if not str(item.get("issuer") or "").strip():
            problems.append({"problem": "warning_without_issuer", "warning": item.get("kind") or item.get("level")})
    zh = args.lang == "zh" or (args.lang is None and bool(CJK.search(" ".join(
        str(p.get("name", "")) for p in points if isinstance(p, dict)))))
    decisions, lead, used_warnings = [], [], []
    for point in points:
        if not isinstance(point, dict):
            continue
        name = str(point.get("name") or point.get("place") or "?")
        place = point.get("place")
        start = weather_time(point.get("start") or point.get("time"), tz)
        end = weather_time(point["end"], tz) if point.get("end") else start
        kind = str(point.get("kind") or "routine").lower()
        floor = start.replace(minute=0, second=0, microsecond=0)
        window = [h for t, h in hours_by_place.get(place, []) if floor <= t <= end]
        decision = {"name": name, "place": place, "start": start.isoformat(timespec="minutes"),
                    "end": end.isoformat(timespec="minutes"), "kind": kind, "hours": len(window)}
        in_force = [w for w, a, b in warnings
                    if (not w.get("place") or w.get("place") in (place, "*", "all"))
                    and (a is None or a <= end) and (b is None or b >= start)]
        if in_force:
            decision["warnings"] = [{k: w.get(k) for k in ("kind", "level", "issuer", "from", "until") if w.get(k)}
                                    for w in in_force]
            for w in in_force:
                if w not in used_warnings:
                    used_warnings.append(w)
        far = (start - now).total_seconds() > args.horizon * 86400
        if not window and not far:
            problems.append({"problem": "no_forecast", "point": name, "place": place,
                             "start": decision["start"]})
            decision["decision"] = "no_forecast"
            decisions.append(decision)
            continue
        if window:
            def pick(fn, *names):
                values = [v for v in (weather_number(h, *names) for h in window) if v is not None]
                return fn(values) if values else None
            numbers = {"temp_min": pick(min, "temp", "temperature"), "temp_max": pick(max, "temp", "temperature"),
                       "feels_min": pick(min, "feels", "feels_like", "apparent"),
                       "rain_pct": pick(max, "rain_pct", "precip_pct", "pop"),
                       "rain_mm": pick(sum, "rain_mm", "precip_mm"),
                       "wind": pick(max, "wind", "wind_force", "wind_speed"),
                       "aqi": pick(max, "aqi")}
            if numbers["rain_mm"] is not None:
                numbers["rain_mm"] = round(numbers["rain_mm"], 1)
            numbers = {k: v for k, v in numbers.items() if v is not None}
            decision["numbers"] = numbers
        else:
            numbers = {}
        reasons = []
        if numbers.get("rain_pct") is not None and numbers["rain_pct"] >= 60 or numbers.get("rain_mm", 0) >= 5:
            reasons.append("rain")
        if numbers.get("wind") is not None and numbers["wind"] >= wind_limit:
            reasons.append("wind")
        if numbers.get("aqi") is not None and numbers["aqi"] > aqi_limit:
            reasons.append("air")
        feels = numbers.get("feels_min", numbers.get("temp_min"))
        if feels is not None:
            judged = feels - 3 if feels_cold else feels
            en, cn = next((e, c) for floor_temp, e, c in CLOTHES if judged >= floor_temp)
            decision["wear"] = cn if zh else en
            if numbers.get("wind") is not None and numbers["wind"] >= 4 and feels < 10:
                decision["wear"] += "，要防风" if zh else ", windproof"
        if numbers.get("rain_pct") is not None:
            decision["rain_gear"] = numbers["rain_pct"] >= rain_gear
        if far:
            decision["decision"] = "holds_for_now"
            decision["recheck"] = (start - timedelta(days=args.horizon)).date().isoformat()
        elif in_force:
            decision["decision"] = "move_or_cancel"
        elif kind == "plan" and reasons:
            decision["decision"] = "reconsider"
            decision["because"] = reasons
        else:
            decision["decision"] = "go"
            if reasons:
                decision["watch"] = reasons
        decisions.append(decision)
    for w in used_warnings:
        span = "–".join(str(x)[11:16] if len(str(x)) > 10 else str(x) for x in (w.get("from"), w.get("until")) if x)
        if zh:
            lead.append(f"预警：{w.get('issuer') or '?'}发布{w.get('level') or ''}{w.get('kind') or ''}预警"
                        + (f"，{span}" if span else "") + "。")
        else:
            lead.append(f"Warning: {w.get('issuer') or '?'} {w.get('level') or ''} {w.get('kind') or ''} warning"
                        .replace("  ", " ") + (f", {span}" if span else "") + ".")
    lines = []
    for d in decisions:
        n = d.get("numbers", {})
        when = d["start"][11:16] if d["start"][:10] == now.date().isoformat() else d["start"][5:16].replace("T", " ")
        facts = []
        if "temp_min" in n:
            t = weather_fmt(n["temp_min"]) if n["temp_min"] == n.get("temp_max") else \
                f"{weather_fmt(n['temp_min'])}–{weather_fmt(n['temp_max'])}"
            facts.append(f"{t}°C")
        if "feels_min" in n:
            facts.append(f"体感 {weather_fmt(n['feels_min'])}" if zh else f"feels like {weather_fmt(n['feels_min'])}")
        if "wind" in n:
            facts.append(f"风 {weather_fmt(n['wind'])} 级" if zh and wind_unit == "force"
                         else f"风 {weather_fmt(n['wind'])} {wind_unit}" if zh
                         else f"wind {weather_fmt(n['wind'])}" + ("" if wind_unit == "force" else f" {wind_unit}"))
        if "rain_pct" in n:
            facts.append(f"降水概率 {weather_fmt(n['rain_pct'])}%" if zh else f"rain chance {weather_fmt(n['rain_pct'])}%")
        if "aqi" in n:
            facts.append(f"空气质量指数 {weather_fmt(n['aqi'])}" if zh else f"air quality index {weather_fmt(n['aqi'])}")
        fact_text = ("，" if zh else ", ").join(facts)
        verdict = d["decision"]
        if verdict == "no_forecast":
            continue
        if zh:
            head = {"go": "照常", "reconsider": "要不要改期再想想",
                    "move_or_cancel": "有预警，改期或取消" if d["kind"] == "plan" else "有预警，尽量换个时间或换种走法",
                    "holds_for_now": f"暂时照常，{d.get('recheck', '')} 再看一次"}[verdict]
            parts = [f"{d['name']}（{when}）：" + (head + "。" if d["kind"] == "plan" or verdict != "go" else "")]
            if fact_text and verdict != "holds_for_now":
                parts.append(fact_text + "。")
            if d.get("wear") and verdict != "holds_for_now":
                parts.append(f"穿{d['wear']}。")
            if "rain_gear" in d and verdict != "holds_for_now":
                parts.append("带雨具。" if d["rain_gear"] else "不用带雨具。")
        else:
            head = {"go": "on", "reconsider": "think about moving it", "move_or_cancel":
                    "a warning is in force, move or cancel it" if d["kind"] == "plan" else
                    "a warning is in force, go at another time or another way if you can",
                    "holds_for_now": f"holds for now, checked again on {d.get('recheck', '')}"}[verdict]
            parts = [f"{d['name']} ({when})" + (f": {head}." if d["kind"] == "plan" or verdict != "go" else ":")]
            if fact_text and verdict != "holds_for_now":
                parts.append(fact_text[0].upper() + fact_text[1:] + ".")
            if d.get("wear") and verdict != "holds_for_now":
                parts.append(f"Wear {d['wear']}.")
            if "rain_gear" in d and verdict != "holds_for_now":
                parts.append("Take rain gear." if d["rain_gear"] else "No rain gear.")
        lines.append(("" if zh else " ").join(parts).strip())
    tail = None
    if source and issued_raw:
        stamp = str(issued_raw)[11:16] if len(str(issued_raw)) > 10 else str(issued_raw)
        tail = (f"来源：{source}，{str(issued_raw)[:10]} {stamp} 发布。" if zh
                else f"Source: {source}, issued {str(issued_raw)[:10]} {stamp}.")
    brief = "\n".join(lead + lines + ([tail] if tail else [])) + "\n"
    out = {"source": source or None, "issued": issued_raw, "age_hours": age, "thresholds": {
        "rain_gear_percent": rain_gear, "aqi_limit": aqi_limit, "wind_limit": wind_limit, "feels_cold": feels_cold},
        "decisions": decisions, "brief": brief}
    if any(p["problem"] == "stale_forecast" for p in problems):
        out["note"] = ("预报超过时限，简报里的数字不能用；重新查一次预报再写。" if zh else
                       "The forecast is too old for the brief; fetch it again before writing.")
    elif args.out:
        out["out"] = write_text(args.out, brief)
    out["problems"] = problems
    out["ok"] = not problems
    return out


# ---------------------------------------------------------------- paper

HYPE_EN = re.compile(r"\b(?:best|worst|biggest|largest|greatest|most|ever|record|shocking|stunning|unbelievable|"
                     r"you won't believe|what happened next|here's why|this is why)\b|\?|!|\.\.\.|…", re.I)
HYPE_ZH = re.compile(r"最(?![新近后终初早晚])|史上|空前|震惊|竟然|居然|重磅|刚刚|突发|炸了|万万没想到|？|\?|！|!|……|…")


def paper_shingles(text):
    text = re.sub(r"\s+", "", str(text).lower())
    text = re.sub(r"[^\w一-鿿]", "", text)
    return {text[i:i + 2] for i in range(max(len(text) - 1, 1))} if text else set()


def paper_alike(a, b):
    x, y = paper_shingles(a), paper_shingles(b)
    return len(x & y) / len(x | y) if x and y else 0.0


def cmd_paper(args):
    data = read_data(args.input)
    stories = data.get("stories", []) if isinstance(data, dict) else data
    if not isinstance(stories, list) or not stories:
        raise Fail("no stories: give a list of {headline, what, why, sources: [{outlet, time, url}]}")
    unconfirmed = data.get("unconfirmed", []) if isinstance(data, dict) else []
    title = (data.get("title") if isinstance(data, dict) else None) or ""
    zh = args.lang == "zh" or (args.lang is None and bool(CJK.search(" ".join(
        str(s.get("headline", "")) for s in stories if isinstance(s, dict)))))
    now = datetime.fromisoformat(args.now) if args.now else None
    recent = []
    if args.recent:
        recent = [line.strip().lstrip("-*#0123456789. ").strip() for line in read_text(args.recent).splitlines()]
        recent = [line for line in recent if line]
    problems, report, md, review = [], [], [], []
    if title:
        md += [f"# {title}", ""]
    seen_urls = {}
    kept = [s for s in stories if isinstance(s, dict)]
    if args.max and len(kept) > args.max:
        problems.append({"problem": "too_many_stories", "stories": len(kept), "max": args.max})
    for n, story in enumerate(kept, 1):
        head = str(story.get("headline") or "").strip()
        row = {"story": n, "headline": head}
        sources = [s for s in story.get("sources") or [] if isinstance(s, dict)]
        update = bool(story.get("update"))
        if not head:
            problems.append({"problem": "no_headline", "story": n})
        if not sources:
            problems.append({"problem": "no_source", "story": n, "headline": head})
        times = []
        for src in sources:
            if not str(src.get("outlet") or "").strip():
                problems.append({"problem": "source_without_outlet", "story": n, "headline": head})
            if not src.get("time"):
                problems.append({"problem": "source_without_time", "story": n, "headline": head,
                                 "outlet": src.get("outlet")})
                continue
            try:
                moment = datetime.fromisoformat(str(src["time"]).replace("Z", "+00:00"))
            except ValueError:
                raise Fail(f"story {n}: bad source time {src['time']!r}; use YYYY-MM-DDTHH:MM")
            times.append(moment)
            url = str(src.get("url") or "").strip().rstrip("/")
            if url:
                if url in seen_urls and seen_urls[url] != n:
                    problems.append({"problem": "same_report_twice", "stories": [seen_urls[url], n], "url": url})
                seen_urls.setdefault(url, n)
        outlets = {str(s.get("outlet") or "").strip().lower() for s in sources if s.get("outlet")}
        row["sources"] = len(outlets)
        if len(outlets) == 1:
            row["single_source"] = True
        if times and now is not None:
            def ago(t):
                if (t.tzinfo is None) != (now.tzinfo is None):
                    t, then = t.replace(tzinfo=None), now.replace(tzinfo=None)
                else:
                    then = now
                return (then - t).total_seconds() / 3600
            row["age_hours"] = round(min(ago(t) for t in times), 1)
            if row["age_hours"] > args.max_age and not update:
                problems.append({"problem": "old_story", "story": n, "headline": head,
                                 "age_hours": row["age_hours"], "max_hours": args.max_age})
        hype = (HYPE_ZH if CJK.search(head) else HYPE_EN).findall(head)
        if hype:
            review.append({"story": n, "headline": head, "words": sorted(set(w.strip() for w in hype))})
        for earlier in recent:
            if paper_alike(head, earlier) >= args.alike and not update:
                problems.append({"problem": "repeats_recent", "story": n, "headline": head, "recent": earlier})
                break
        for m, other in enumerate(kept[:n - 1], 1):
            if paper_alike(head, other.get("headline", "")) >= args.alike:
                problems.append({"problem": "duplicate_story", "stories": [m, n], "headline": head})
                break
        report.append(row)
        md += [f"## {head}" + (("（后续）" if zh else " (update)") if update else ""), ""]
        if story.get("what"):
            md += [str(story["what"]).strip(), ""]
        if story.get("why"):
            md += [("**和你的关系：** " if zh else "**Why it matters to you:** ") + str(story["why"]).strip(), ""]
        cites = []
        for src in sources:
            stamp = str(src.get("time") or "")[:16].replace("T", " ")
            label = f"{src.get('outlet') or '?'} {stamp}".strip()
            cites.append(f"[{label}]({src['url']})" if src.get("url") else label)
        if cites:
            tail = ("来源：" if zh else "Sources: ") + ("；" if zh else "; ").join(cites)
            if len(outlets) == 1:
                tail += "（单一来源）" if zh else " (single source)"
            md += [tail, ""]
    if unconfirmed:
        md += ["## " + ("没能确认的" if zh else "Could not confirm"), ""]
        md += [f"- {item}" for item in unconfirmed] + [""]
    elif args.need_unconfirmed:
        problems.append({"problem": "no_unconfirmed_list"})
    text = "\n".join(md).rstrip() + "\n"
    out = {"stories": report, "single_source": [r["story"] for r in report if r.get("single_source")],
           "markdown": text}
    if review:
        out["review_headlines"] = review
        out["review_note"] = ("这些标题里有疑问、最高级或吊胃口的字眼，确认正文撑得起，撑不起就改成陈述事实。" if zh else
                              "These headlines use a question, a superlative or a teaser; keep the word only if the "
                              "story supports it, otherwise state the fact.")
    if now is None:
        out["note"] = ("没给 --now，没有检查报道是否超过时限。" if zh else
                       "No --now given, so the age of the reports was not checked.")
    if args.out:
        out["out"] = write_text(args.out, text)
    out["problems"] = problems
    out["ok"] = not problems
    return out


# ---------------------------------------------------------------- roundtable

ROUNDTABLE_KINDS = {"fact": ("a matter of fact", "事实"), "forecast": ("a forecast", "预测"),
                    "values": ("a choice of values", "价值")}
ROUNDTABLE_ABOUT = {"fact": ("facts", "事实"), "forecast": ("forecasts", "预测"), "values": ("values", "价值")}
ROUNDTABLE_KIND_WORDS = {"fact": "fact", "facts": "fact", "事实": "fact", "forecast": "forecast",
                         "forecasts": "forecast", "预测": "forecast", "value": "values", "values": "values",
                         "价值": "values"}
ASSERT_EN = re.compile(r"\b(?:obviously|clearly|undeniably|everyone knows|of course|without (?:a )?doubt|"
                       r"no reasonable person)\b", re.I)
ASSERT_ZH = re.compile(r"显然|毫无疑问|无可争议|众所周知|不言而喻|理所当然|毋庸置疑|谁都知道")


def roundtable_sentences(text):
    return [s for s in re.split(r"(?<=[。！？!?])|(?<=\.)\s+", str(text).strip()) if s.strip()]


def roundtable_size(text):
    """Words, counting each Chinese character as one and each run of Latin letters or digits as one."""
    text = str(text)
    return len(CJK.findall(text)) + len(re.findall(r"[A-Za-z0-9]+(?:['’.-][A-Za-z0-9]+)*", text))


def roundtable_source(src):
    if isinstance(src, str):
        return {"title": src, "opened": None}
    return src if isinstance(src, dict) else {}


def cmd_roundtable(args):
    data = read_data(args.input)
    if not isinstance(data, dict):
        raise Fail("give an object: {question, kind, short, positions: [...], disputes: [...], would_change: [...]}")
    positions = [p for p in data.get("positions") or [] if isinstance(p, dict)]
    if not positions:
        raise Fail("no positions: give positions: [{name, holders, claim, evidence: [{text, source}], weakest}]")
    question = str(data.get("question") or "").strip()
    zh = args.lang == "zh" or (args.lang is None and bool(CJK.search(question + " ".join(
        str(p.get("name", "")) for p in positions))))
    label = lambda en, cn: cn if zh else en  # noqa: E731
    problems, review = [], []
    if not question:
        problems.append({"problem": "no_question"})
    kind = ROUNDTABLE_KIND_WORDS.get(str(data.get("kind") or "").strip().lower())
    if data.get("kind") and not kind:
        problems.append({"problem": "unknown_question_kind", "kind": data.get("kind"),
                         "use": sorted(ROUNDTABLE_KINDS)})
    elif not data.get("kind"):
        problems.append({"problem": "no_question_kind", "use": sorted(ROUNDTABLE_KINDS)})
    if len(positions) < args.min:
        problems.append({"problem": "too_few_positions", "positions": len(positions), "min": args.min})
    if args.max and len(positions) > args.max:
        problems.append({"problem": "too_many_positions", "positions": len(positions), "max": args.max})
    short = data.get("short") or ""
    short = " ".join(short) if isinstance(short, list) else str(short)
    if not short.strip():
        problems.append({"problem": "no_short_version"})
    elif len(roundtable_sentences(short)) > args.short_sentences:
        problems.append({"problem": "short_version_too_long", "sentences": len(roundtable_sentences(short)),
                         "max": args.short_sentences})
    names, rows, opened_sources = [], [], []
    for n, pos in enumerate(positions, 1):
        name = str(pos.get("name") or "").strip()
        names.append(name)
        holders = pos.get("holders") or []
        holders = [holders] if isinstance(holders, str) else [str(h) for h in holders if str(h).strip()]
        evidence = [e if isinstance(e, dict) else {"text": str(e)} for e in pos.get("evidence") or []]
        sources = [roundtable_source(e.get("source")) for e in evidence if e.get("source")]
        sources += [roundtable_source(s) for s in pos.get("sources") or []]
        opened = [s for s in sources if s.get("opened") is True or (s.get("opened") is None and s.get("url"))]
        row = {"position": n, "name": name, "holders": len(holders), "evidence": len(evidence),
               "opened_sources": len(opened)}
        if not name:
            problems.append({"problem": "position_without_name", "position": n})
        if not holders:
            problems.append({"problem": "position_without_holder", "position": n, "name": name})
        if not str(pos.get("claim") or "").strip():
            problems.append({"problem": "position_without_claim", "position": n, "name": name})
        if not evidence:
            problems.append({"problem": "position_without_evidence", "position": n, "name": name})
        if not str(pos.get("weakest") or "").strip():
            problems.append({"problem": "position_without_weakest_point", "position": n, "name": name})
        for src in sources:
            if src.get("opened") is False:
                problems.append({"problem": "source_not_opened", "position": n, "name": name,
                                 "source": src.get("title") or src.get("url")})
        if not args.no_web and not opened:
            problems.append({"problem": "position_without_opened_source", "position": n, "name": name})
        for src in opened:
            key = src.get("url") or src.get("title")
            if key and key not in [s.get("url") or s.get("title") for s in opened_sources]:
                opened_sources.append(src)
        row["size"] = roundtable_size(" ".join([str(pos.get("claim") or "")] +
                                               [str(e.get("text") or "") for e in evidence]))
        rows.append(row)
    if len(names) != len(set(names)):
        problems.append({"problem": "two_positions_with_one_name",
                         "names": sorted({x for x in names if names.count(x) > 1})})
    biggest = max(r["size"] for r in rows)
    thin = [r["name"] for r in rows if biggest and r["size"] * 3 < biggest]
    if thin:
        review.append({"review": "thin_positions", "names": thin,
                       "note": label("These positions get under a third of the space of the fullest one; state "
                                     "them as fully as their holders would.",
                                     "这几种立场的篇幅不到最详细那种的三分之一，按持方自己会说的那样写足。")})
    disputes = [d for d in data.get("disputes") or [] if isinstance(d, dict)]
    if not disputes:
        problems.append({"problem": "no_disputes"})
    for n, dispute in enumerate(disputes, 1):
        dkind = ROUNDTABLE_KIND_WORDS.get(str(dispute.get("kind") or "").strip().lower())
        if not dkind:
            problems.append({"problem": "dispute_without_kind", "dispute": n, "about": dispute.get("about"),
                             "use": sorted(ROUNDTABLE_KINDS)})
        dispute["_kind"] = dkind
        between = dispute.get("between") or []
        unknown = [b for b in between if b not in names]
        if unknown:
            problems.append({"problem": "dispute_names_unknown_position", "dispute": n, "unknown": unknown})
        if len(between) < 2:
            problems.append({"problem": "dispute_needs_two_positions", "dispute": n, "about": dispute.get("about")})
    would_change = [str(w) for w in data.get("would_change") or [] if str(w).strip()]
    if not would_change:
        problems.append({"problem": "nothing_would_change_it"})
    recommendation = str(data.get("recommendation") or "").strip()
    if recommendation and not args.recommend:
        problems.append({"problem": "recommendation_not_asked_for",
                         "note": label("Drop the recommendation, or pass --recommend when the person asked for one.",
                                       "用户没要建议就删掉；用户要了就加 --recommend。")})
    if args.recommend and not recommendation:
        problems.append({"problem": "no_recommendation"})

    md = [f"# {question}", ""] if question else []
    if args.no_web:
        md += [label("*No sources were checked for this answer; the positions are named by school, from what is "
                     "already known.*", "*这份回答没有查证来源，各方立场按学派称呼，依据的是已有知识。*"), ""]
    if kind:
        md += [label(f"This is {ROUNDTABLE_KINDS[kind][0]}.", f"这是一个{ROUNDTABLE_KINDS[kind][1]}问题。"), ""]
    if short.strip():
        md += [label("**Short version:** ", "**短版本：**") + short.strip(), ""]
    md += ["## " + label("The positions", "各方立场"), ""]
    for n, pos in enumerate(positions, 1):
        holders = pos.get("holders") or []
        holders = [holders] if isinstance(holders, str) else [str(h) for h in holders]
        md += [f"### {n}. {pos.get('name') or '?'}", ""]
        if holders:
            md += [label("**Who holds it:** ", "**谁在主张：**") + label(", ", "、").join(holders), ""]
        if pos.get("claim"):
            md += [str(pos["claim"]).strip(), ""]
        evidence = [e if isinstance(e, dict) else {"text": str(e)} for e in pos.get("evidence") or []]
        if evidence:
            md += [label("**Best evidence:**", "**最硬的证据：**"), ""]
            for e in evidence:
                src = roundtable_source(e.get("source")) if e.get("source") else {}
                cite = ""
                if src:
                    title = src.get("title") or src.get("url") or "?"
                    cite = f"[{title}]({src['url']})" if src.get("url") else title
                    cite = label(f" ({cite})", f"（{cite}）")
                md.append(f"- {str(e.get('text') or '').strip()}{cite}")
            md.append("")
        if pos.get("weakest"):
            md += [label("**Weakest point:** ", "**最弱的一环：**") + str(pos["weakest"]).strip(), ""]
    if disputes:
        md += ["## " + label("Where they disagree", "分歧在哪"), "",
               label("| Dispute | Between | About |", "| 分歧 | 哪几方 | 争的是 |"), "| --- | --- | --- |"]
        for d in disputes:
            about = str(d.get("about") or "").replace("|", "/")
            kind_label = ROUNDTABLE_ABOUT[d["_kind"]][1 if zh else 0] if d["_kind"] else "?"
            md.append(f"| {about} | {label(', ', '、').join(map(str, d.get('between') or []))} | {kind_label} |")
        md.append("")
    if would_change:
        md += ["## " + label("What would change the answer", "什么情况下答案会变"), ""]
        md += [f"- {w}" for w in would_change] + [""]
    if recommendation:
        md += ["## " + label("Recommendation", "建议"), "", recommendation, ""]
    if str(data.get("own_view") or "").strip():
        md += ["## " + label("My own view (not one of the positions above)", "我自己的看法（不属于以上任何一方）"),
               "", str(data["own_view"]).strip(), ""]
    if opened_sources:
        md += ["## " + label("Sources opened", "打开看过的来源"), ""]
        for src in opened_sources:
            title = src.get("title") or src.get("url")
            md.append(f"- [{title}]({src['url']})" if src.get("url") else f"- {title}")
        md.append("")
    text = "\n".join(md).rstrip() + "\n"
    asserted = sorted(set(w.strip() for w in ASSERT_ZH.findall(text) + ASSERT_EN.findall(text)))
    if asserted:
        review.append({"review": "settled_by_assertion", "words": asserted,
                       "note": label("These words settle a point by saying it is obvious; give the evidence or "
                                     "drop the word.", "这些字眼靠「显而易见」了结争论，要么拿出证据，要么删掉。")})
    size = roundtable_size(text)
    if args.max_words and size > args.max_words:
        problems.append({"problem": "too_long", "words": size, "max": args.max_words})
    if args.min_words and size < args.min_words:
        problems.append({"problem": "too_short", "words": size, "min": args.min_words})
    out = {"positions": rows, "disputes": len(disputes),
           "dispute_kinds": {k: sum(1 for d in disputes if d["_kind"] == k) for k in ROUNDTABLE_KINDS},
           "sources_opened": len(opened_sources), "words": size, "markdown": text}
    if review:
        out["review"] = review
    if args.out:
        out["out"] = write_text(args.out, text)
    out["problems"] = problems
    out["ok"] = not problems
    return out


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
        repeat = {"daily": "FREQ=DAILY", "weekly": "FREQ=WEEKLY", "monthly": "FREQ=MONTHLY",
                  "weekdays": "FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR"}.get(str(event.get("repeat", "")).lower())
        if event.get("rrule") or repeat:
            lines.append("RRULE:" + re.sub(r"[\r\n]", "", str(event.get("rrule") or repeat)))
        if event.get("alarm_minutes") is not None:
            lines += ["BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:" + ics_text(title),
                      f"TRIGGER:-PT{int(float(event['alarm_minutes']))}M", "END:VALARM"]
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


CARD_SCALES = (1.5, 1.35, 1.2, 1.1, 1.0, 0.9, 0.8, 0.7)
CARD_ITEM = re.compile(r"^(?:[-*•·]\s+|(\d{1,2})(?:[.)]\s+|、\s*))(.*)$")


def card_plain(text):
    """Cards have one weight of type: drop the marks that ask for bold or code."""
    return re.sub(r"\*\*(.+?)\*\*|__(.+?)__|`(.+?)`", lambda m: m.group(1) or m.group(2) or m.group(3), text)


def card_blocks(body):
    """Body text -> ("p", text) | ("li", number or None, text) | ("table", rows, has_header) | ("gap",)."""
    blocks, table = [], None
    for raw in str(body).split("\n"):
        line = raw.strip()
        if len(line) > 1 and line.startswith("|") and line.endswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                if table and len(table[1]) == 1:
                    table[2] = True                      # the rule under the first row makes it a header
                continue
            if table is None:
                table = ["table", [], False]
                blocks.append(table)
            table[1].append([card_plain(c) for c in cells])
            continue
        table = None
        if not line:
            if blocks and blocks[-1][0] != "gap":
                blocks.append(("gap",))
            continue
        item = CARD_ITEM.match(line)
        if item:
            blocks.append(("li", item.group(1), card_plain(item.group(2))))
        else:
            blocks.append(("p", card_plain(line)))
    while blocks and blocks[-1][0] == "gap":
        blocks.pop()
    return blocks


def card_layout(draw, font, card, width, height, pad, scale):
    """Lay one card out at a type scale. Returns (drawing steps, whether everything fits)."""
    inner = width - 2 * pad
    title_font = font(round(width * 0.068 * min(scale, 1.2)))
    body_font = font(round(width * 0.042 * scale))
    footer_size = round(width * 0.03)
    steps, fits, y = [], True, pad + round(width * 0.035)
    for line in wrap_text(draw, card["title"], title_font, inner) if card["title"] else []:
        steps.append(("text", pad, y, line, title_font, "ink"))
        y += round(title_font.size * 1.3)
    if card["title"]:
        y += round(title_font.size * 0.55)
    size = body_font.size
    step = round(size * 1.55)
    for block in card_blocks(card["body"]):
        if block[0] == "gap":
            y += round(size * 0.6)
        elif block[0] == "p":
            for line in wrap_text(draw, block[1], body_font, inner):
                steps.append(("text", pad, y, line, body_font, "ink"))
                y += step
        elif block[0] == "li":
            number = block[1]
            indent = round(draw.textlength("00. ", font=body_font)) if number else round(size * 1.1)
            for index, line in enumerate(wrap_text(draw, block[2], body_font, inner - indent)):
                if index == 0 and number:
                    steps.append(("text", pad, y, number + ".", body_font, "accent"))
                elif index == 0:
                    steps.append(("dot", pad + size * 0.32, y + size * 0.66, size * 0.14))
                steps.append(("text", pad + indent, y, line, body_font, "ink"))
                y += step
            y += round(size * 0.15)
        else:
            rows, header = block[1], block[2]
            cols = max(len(r) for r in rows)
            rows = [r + [""] * (cols - len(r)) for r in rows]
            widths = [max(draw.textlength(r[c], font=body_font) for r in rows) for c in range(cols)]
            gap = round(size * 1.2)
            spare = inner - sum(widths) - gap * (cols - 1)
            if spare < 0:
                fits = False                              # too wide at this size: try a smaller one
            spread = max(0, spare) / max(1, cols - 1)
            lefts = [pad + sum(widths[:c]) + c * (gap + spread) for c in range(cols)]
            body_rows = rows[1:] if header else rows
            number = [bool(body_rows) and all(re.fullmatch(r"[-+]?[¥$€£]?[\d,.]+\s?\S{0,2}", r[c]) for r in body_rows if r[c])
                      and any(r[c] for r in body_rows) for c in range(cols)]
            row_height = round(size * 1.9)
            for index, row in enumerate(rows):
                for c, cell in enumerate(row):
                    x = lefts[c] + (widths[c] - draw.textlength(cell, font=body_font) if number[c] and c else 0)
                    steps.append(("text", x, y + round(size * 0.3), cell, body_font,
                                  "accent" if header and index == 0 else "ink"))
                y += row_height
                steps.append(("rule", pad, y, pad + inner, header and index == 0))
            y += round(size * 0.5)
    limit = height - pad - footer_size - round(pad * 0.5)
    return steps, fits and y <= limit, limit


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
    from PIL import ImageColor
    width, height, pad = args.width, args.height, round(args.width * 0.09)
    cache = {}

    def font(size):
        if size not in cache:
            cache[size] = ImageFont.truetype(font_path, max(size, 8))
        return cache[size]

    ink, paper = ImageColor.getrgb(args.ink)[:3], ImageColor.getrgb(args.background)[:3]
    colors = {"ink": args.ink, "accent": args.accent}
    faint = tuple(round(i * 0.18 + b * 0.82) for i, b in zip(ink, paper))
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    files, cut = [], []
    for index, card in enumerate(cards, 1):
        image = Image.new("RGB", (width, height), args.background)
        draw = ImageDraw.Draw(image)
        # The largest type at which the whole card fits: a short card fills the frame, a long one still fits.
        for scale in CARD_SCALES:
            steps, fits, limit = card_layout(draw, font, card, width, height, pad, scale)
            if fits:
                break
        else:
            cut.append(index)                             # still too long at the smallest size: say so
        bar = [pad, round(pad * 0.62), pad + round(width * 0.11), round(pad * 0.62) + max(4, round(width * 0.008))]
        if args.center and fits and steps:
            # A title card for a video: the text sits in the middle of the frame, with no page count.
            ys = [s[2] for s in steps]
            bottom = max(s[2] + (s[4].size if s[0] == "text" else 0) for s in steps)
            down = max(0, (height - (bottom - min(ys))) // 2 - min(ys))
            plain = all(s[0] == "text" and s[1] == pad for s in steps)
            moved = []
            for s in steps:
                s = list(s)
                s[2] += down
                if plain:
                    s[1] = round((width - draw.textlength(s[3], font=s[4])) / 2)
                moved.append(tuple(s))
            steps = moved
            top = min(ys) + down - round(pad * 0.5)
            left = round((width - (bar[2] - bar[0])) / 2) if plain else pad
            bar = [left, top, left + bar[2] - bar[0], top + bar[3] - bar[1]]
        draw.rectangle(tuple(bar), fill=args.accent)
        for step in steps:
            if step[0] == "text":
                _, x, y, text, face, color = step
                if y + face.size <= limit or fits:
                    draw.text((x, y), text, font=face, fill=colors[color])
            elif step[0] == "dot":
                _, x, y, radius = step
                if y <= limit or fits:
                    draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=args.accent)
            elif step[2] <= limit or fits:
                _, x0, y, x1, strong = step
                draw.line((x0, y, x1, y), fill=args.accent if strong else faint, width=max(1, round(width * 0.002)))
        footer = card["footer"] or ("" if args.center else f"{index}/{len(cards)}")
        footer_font = font(round(width * 0.03))
        draw.text((pad, height - pad - footer_font.size), footer, font=footer_font, fill=args.accent)
        path = outdir / f"card-{index:02d}.png"
        image.save(path)
        files.append(str(path))
    result = {"ok": True, "files": files, "font": font_path, "size": [width, height]}
    if cut:
        result["cut"] = cut
        result["warning"] = ("these cards hold more than fits even at the smallest type, so their last lines are "
                             "missing: shorten them or split each into two cards")
    return result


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


# ---------------------------------------------------------------- cut

CUT_COLUMNS = {"file": ("file", "clip", "素材", "素材文件", "文件"), "in": ("in", "start", "入点"),
               "out": ("out", "end", "出点"), "seconds": ("seconds", "length", "时长"),
               "note": ("note", "why", "说明", "备注")}
STILLS = (".png", ".jpg", ".jpeg", ".webp", ".bmp")


def clock_seconds(text):
    """'12.5', '1:02.5' or '00:01:02,500' as seconds; None when empty; Fail when not a time."""
    text = (text or "").strip().replace(",", ".")
    if not text:
        return None
    try:
        parts = [float(p) for p in text.split(":")]
    except ValueError:
        raise Fail(f"not a time: {text!r} (write seconds, MM:SS or HH:MM:SS)")
    if len(parts) > 3 or any(p < 0 for p in parts):
        raise Fail(f"not a time: {text!r} (write seconds, MM:SS or HH:MM:SS)")
    return sum(value * 60 ** power for power, value in enumerate(reversed(parts)))


def cut_rows(path):
    """Read the cut list. Returns rows of {row, file, in, out, seconds, note} with text values."""
    import csv
    with open(str(path), newline="", encoding="utf-8-sig") as handle:
        table = [row for row in csv.reader(handle) if any(cell.strip() for cell in row)]
    if not table:
        raise Fail("the cut list is empty")
    names = {}
    for position, cell in enumerate(table[0]):
        for key, aliases in CUT_COLUMNS.items():
            if cell.strip().lower() in aliases:
                names.setdefault(key, position)
    if "file" not in names:
        raise Fail("the cut list needs a header row with a `file` column: file,in,out,seconds,note")
    rows = []
    for number, cells in enumerate(table[1:], 1):
        row = {"row": number}
        for key in CUT_COLUMNS:
            position = names.get(key)
            row[key] = cells[position].strip() if position is not None and position < len(cells) else ""
        rows.append(row)
    if not rows:
        raise Fail("the cut list has a header and no rows")
    return rows


def video_facts(path):
    """(seconds, has_audio, width, height) of a clip via ffprobe; Nones when it cannot be read."""
    # The plain full listing: section names for rotation differ between ffprobe versions.
    done = run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)])
    try:
        facts = json.loads(done.stdout.decode(errors="replace") or "{}")
        seconds = float(facts["format"]["duration"])
    except (ValueError, KeyError, TypeError):
        return None, False, None, None
    streams = facts.get("streams") or []
    picture = next((s for s in streams if s.get("codec_type") == "video"), None)
    if not picture:
        return None, False, None, None
    width, height = picture.get("width"), picture.get("height")
    turn = (picture.get("tags") or {}).get("rotate")
    for side in picture.get("side_data_list") or []:
        turn = side.get("rotation", turn)
    try:
        if abs(int(float(turn or 0))) % 180 == 90:
            width, height = height, width
    except (ValueError, TypeError):
        pass
    return seconds, any(s.get("codec_type") == "audio" for s in streams), width, height


def srt_problems(path, total):
    """Check a captions file against the new timeline. Returns (count, problems)."""
    stamp = re.compile(r"(\d+:\d\d:\d\d[,.]\d+)\s*-->\s*(\d+:\d\d:\d\d[,.]\d+)")
    spans = [(clock_seconds(a), clock_seconds(b)) for a, b in stamp.findall(read_text(path))]
    problems, last_end = [], 0.0
    if not spans:
        problems.append("captions: no timed caption found (expected lines like 00:00:01,000 --> 00:00:03,000)")
    for number, (start, end) in enumerate(spans, 1):
        if end - start < 1.0 - 1e-6:
            problems.append(f"caption {number}: on screen for {end - start:.2f} s, less than 1 s")
        if start < last_end - 1e-6:
            problems.append(f"caption {number}: starts at {start:.2f} s, before the one before it ends ({last_end:.2f} s)")
        if end > total + 0.05:
            problems.append(f"caption {number}: ends at {end:.2f} s, after the cut ends ({total:.2f} s)")
        last_end = max(last_end, end)
    return len(spans), problems


def cmd_cut(args):
    source = Path(args.input)
    rows = cut_rows(source)
    probe_ok = bool(which("ffprobe"))
    problems, timeline, clock, frame = [], [], 0.0, None
    for row in rows:
        label = f"row {row['row']}"
        if not row["file"]:
            problems.append(f"{label}: no file named")
            continue
        path = Path(row["file"])
        path = path if path.is_absolute() else source.parent / path
        if not path.is_file():
            problems.append(f"{label}: no file at {row['file']}")
            continue
        try:
            start, end, length = clock_seconds(row["in"]), clock_seconds(row["out"]), clock_seconds(row["seconds"])
        except Fail as exc:
            problems.append(f"{label}: {exc}")
            continue
        still = path.suffix.lower() in STILLS
        entry = {"row": row["row"], "file": row["file"], "kind": "still" if still else "clip", "path": path,
                 "audio": False}
        if still:
            length = length if length is not None else (end - (start or 0.0) if end is not None else 2.0)
            start = 0.0
        else:
            clip_seconds = has_audio = None
            if probe_ok:
                clip_seconds, has_audio, width, height = video_facts(path)
                if clip_seconds is None:
                    problems.append(f"{label}: {row['file']} has no picture that ffprobe can read")
                    continue
                frame = frame or ((width, height) if width and height else None)
                entry["audio"] = bool(has_audio)
            start = start or 0.0
            if end is None:
                end = start + length if length is not None else clip_seconds
            if end is None:
                problems.append(f"{label}: give an out time or seconds (this machine cannot measure the clip)")
                continue
            if clip_seconds is not None and end > clip_seconds + 0.05:
                problems.append(f"{label}: out time {end:.2f} s is past the end of the clip ({clip_seconds:.2f} s)")
                continue
            length = end - start
        if length <= 0:
            problems.append(f"{label}: the out time must be after the in time")
            continue
        entry.update({"in": round(start, 3), "seconds": round(length, 3),
                      "start": round(clock, 3), "end": round(clock + length, 3)})
        if row["note"]:
            entry["note"] = row["note"]
        timeline.append(entry)
        clock += length
    total = round(clock, 3)
    if args.target and not problems and abs(total - args.target) > 0.1 * args.target:
        problems.append(f"the cut list adds up to {total:.1f} s; the target is {args.target:g} s (more than 10% apart)")
    result = {"ok": not problems, "rows": len(rows), "planned_seconds": total,
              "timeline": [{k: v for k, v in e.items() if k not in ("path", "audio")} for e in timeline]}
    if args.captions:
        count, caption_problems = srt_problems(args.captions, total)
        result["captions"] = count
        if not problems:
            problems += caption_problems
            result["ok"] = not problems
    if not probe_ok:
        result["note"] = "ffprobe not found: clip lengths were not checked against the files"
    if problems:
        result.update({"problems": problems, "out": None,
                       "hint": "fix the cut list (or the captions) and run again; nothing was rendered"})
        return result
    if args.check:
        result["out"] = None
        return result
    if not args.out:
        raise Fail("give --out FILE.mp4, or --check to only check the cut list")
    if not which("ffmpeg") or not probe_ok:
        result.update({"degraded": True, "reason": "ffmpeg not found", "out": None,
                       "hint": "deliver the cut list as it is; `timeline` gives each shot's place in the cut"})
        return result
    width = args.width or (frame[0] if frame else 1080)
    height = args.height or (frame[1] if frame else 1920)
    width, height = width - width % 2, height - height % 2
    if args.fill:   # fill the frame and crop the overflow, in place of black bars
        fit = (f"scale={width}:{height}:force_original_aspect_ratio=increase:flags=lanczos,"
               f"crop={width}:{height},setsar=1,format=yuv420p")
    else:
        fit = (f"scale={width}:{height}:force_original_aspect_ratio=decrease:flags=lanczos,"
               f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,format=yuv420p")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        parts = []
        for entry in timeline:
            length = "%.3f" % entry["seconds"]
            part = Path(tmp) / ("part%04d.mp4" % len(parts))
            if entry["kind"] == "still":
                cmd = ["ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate", str(args.fps), "-t", length,
                       "-i", str(entry["path"])]
            else:
                cmd = ["ffmpeg", "-y", "-v", "error", "-ss", "%.3f" % entry["in"], "-t", length,
                       "-i", str(entry["path"])]
            cmd += ["-f", "lavfi", "-t", length, "-i", "anullsrc=r=44100:cl=stereo", "-map", "0:v:0"]
            cmd += ["-map", "0:a:0", "-af", "apad"] if entry["audio"] else ["-map", "1:a:0"]
            cmd += ["-vf", fit, "-r", str(args.fps), "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                    "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k", "-t", length,
                    "-video_track_timescale", "90000", str(part)]
            done = run(cmd)
            if done.returncode != 0 or not part.is_file():
                return dict(result, ok=False, degraded=True, out=None,
                            reason=f"ffmpeg failed on row {entry['row']}: "
                                   + done.stderr.decode(errors="replace")[-300:])
            parts.append(part)
        listing = Path(tmp) / "parts.txt"
        listing.write_text("".join("file '%s'\n" % p.name for p in parts), encoding="utf-8")
        done = run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
                    "-c", "copy", "-movflags", "+faststart", str(out)])
    if done.returncode != 0 or not out.is_file():
        return dict(result, ok=False, degraded=True, out=None,
                    reason="ffmpeg failed while joining: " + done.stderr.decode(errors="replace")[-300:])
    result.update({"out": str(out), "seconds": media_seconds(out), "width": width, "height": height,
                   "fps": args.fps})
    return result


# ---------------------------------------------------------------- compare (a result against its source)

MONTHS = {name: number for number, names in enumerate((
    ("january", "jan"), ("february", "feb"), ("march", "mar"), ("april", "apr"), ("may",), ("june", "jun"),
    ("july", "jul"), ("august", "aug"), ("september", "sept", "sep"), ("october", "oct"),
    ("november", "nov"), ("december", "dec")), 1) for name in names}
MONTH_WORD = re.compile(r"(?<![A-Za-z])(%s)\.?(?![A-Za-z])" % "|".join(sorted(MONTHS, key=len, reverse=True)), re.I)
WIDE_DIGITS = str.maketrans("０１２３４５６７８９．", "0123456789.")
NUMBER = re.compile(r"\d+(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")
HAN = re.compile(r"[぀-ヿ㐀-鿿豈-﫿]")
LATIN_WORD = re.compile(r"[A-Za-z0-9À-ɏ]+(?:['’-][A-Za-z0-9À-ɏ]+)*")


def number_list(text):
    """Every number in the text as (normal form, a few words around it); a month name beside a digit counts."""
    text = text.translate(WIDE_DIGITS)

    def month(match):
        before, after = text[max(0, match.start() - 12):match.start()], text[match.end():match.end() + 4]
        near = re.search(r"\d(?:st|nd|rd|th)?,?\s+(?:of\s+)?$", before) or re.match(r"\s*\d", after)
        return f" {MONTHS[match.group(1).lower()]} " if near else match.group(0)

    text = MONTH_WORD.sub(month, text)
    found = []
    for match in NUMBER.finditer(text):
        value = match.group(0).replace(",", "")
        if "." in value:
            value = value.rstrip("0").rstrip(".")
        value = value.lstrip("0") or "0"
        if value.startswith("."):
            value = "0" + value
        around = text[max(0, match.start() - 24):match.end() + 24]
        found.append((value, " ".join(around.split())))
    return found


def number_gaps(have, other):
    """Numbers that `have` holds more often than `other`, in the order they first appear."""
    left = Counter(value for value, _ in other)
    gaps, seen = [], {}
    for value, around in have:
        if left[value] > 0:
            left[value] -= 1
        elif value in seen:
            seen[value]["times"] += 1
        else:
            seen[value] = {"value": value, "times": 1, "near": around}
            gaps.append(seen[value])
    return gaps


def word_count(text):
    return len(HAN.findall(text)) + len(LATIN_WORD.findall(HAN.sub(" ", text)))


def times_in(term, text):
    """How often a word or phrase appears; a Latin term must start a word, so plurals count."""
    pattern = re.escape(term.strip())
    if not pattern:
        return 0
    if re.match(r"[A-Za-z0-9]", term.strip()):
        pattern = r"(?<![A-Za-z0-9])" + pattern
    return len(re.findall(pattern, text, re.I))


def list_lines(path):
    rows = []
    for line in read_text(path).splitlines():
        line = re.sub(r"^\s*(?:[-*+]\s+|\d+[.)]\s+)", "", line).strip().strip("`\"“”「」").strip()
        if line and not line.startswith("#"):
            rows.append(line)
    return rows


def term_pairs(path):
    """`source = target` lines (also ->, =>, →, a tab, or a two-column table); other lines are notes."""
    pairs = []
    for line in read_text(path).splitlines():
        line = re.sub(r"^\s*[-*+]\s+", "", line).strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("|"):
            parts = [cell.strip() for cell in line.strip("|").split("|")][:2]
            if len(parts) < 2 or not parts[0].strip("-: "):
                continue
        else:
            parts = re.split(r"\s*(?:=>|->|→|=|\t)\s*", line, maxsplit=1)
        if len(parts) == 2:
            source, target = (re.split(r"\s*[（(;；]", part, maxsplit=1)[0].strip("`\"“”「」 ") for part in parts)
            if source and target:
                pairs.append((source, target))
    return pairs


def text_shape(text):
    blocks = [block for block in re.split(r"\n\s*\n", text) if block.strip()]
    return {"words": word_count(text), "headings": len(re.findall(r"(?m)^#{1,6}\s", text)), "paragraphs": len(blocks)}


def cmd_compare(args):
    source, result = read_text(args.source), read_text(args.result)
    before, after = text_shape(source), text_shape(result)
    source_numbers, result_numbers = number_list(source), number_list(result)
    missing, added = number_gaps(source_numbers, result_numbers), number_gaps(result_numbers, source_numbers)
    problems = []
    if missing:
        problems.append("in the source but not in the result: " + ", ".join(row["value"] for row in missing[:12]))
    if added:
        problems.append("in the result but not in the source: " + ", ".join(row["value"] for row in added[:12]))
    out = {"numbers": {"source": len(source_numbers), "result": len(result_numbers),
                       "missing": missing, "added": added},
           "words": {"source": before["words"], "result": after["words"]},
           "headings": {"source": before["headings"], "result": after["headings"]},
           "paragraphs": {"source": before["paragraphs"], "result": after["paragraphs"]}}
    if args.structure:
        for part in ("headings", "paragraphs"):
            if before[part] != after[part]:
                problems.append(f"the source has {before[part]} {part}, the result has {after[part]}")
    if args.no_longer and after["words"] > before["words"]:
        problems.append(f"the result is longer than the source: {after['words']} words against {before['words']}")
    if args.avoid:
        out["avoid"] = [{"word": word, "times": count} for word in list_lines(args.avoid)
                        for count in [times_in(word, result)] if count]
        if out["avoid"]:
            problems.append("words to avoid are in the result: " + ", ".join(row["word"] for row in out["avoid"]))
    if args.terms:
        out["terms"] = []
        for term, agreed in term_pairs(args.terms):
            wanted, got = times_in(term, source), times_in(agreed, result)
            if wanted > got:
                out["terms"].append({"term": term, "agreed": agreed, "in_source": wanted, "in_result": got})
                problems.append(f"{term!r} appears {wanted}x in the source, {agreed!r} {got}x in the result")
    out["note"] = ("Only digits are compared. A number written in words, such as three, 三 or 1.2万, "
                   "is not seen: read those yourself.")
    return dict({"ok": not problems, "problems": problems}, **out)


# ---------------------------------------------------------------- photos (order, sharpness, look-alikes) and pdf

IMAGE_SUFFIXES = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".tif", ".tiff", ".heic", ".heif")


def image_files(paths):
    """The image files named, and those directly inside any folder named, in a stable order."""
    files = []
    for item in paths:
        path = Path(item).expanduser()
        if path.is_dir():
            files += sorted(p for p in path.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES)
        elif path.is_file():
            files.append(path)
        else:
            raise Fail(f"no file at {path}")
    if not files:
        raise Fail("no images")
    return files


def photo_facts(path, Image):
    """When a photo was taken, its size, how sharp it is and a small fingerprint of what it shows."""
    from PIL import ImageFilter, ImageStat
    with Image.open(path) as img:
        taken = None
        try:
            exif = img.getexif()
            stamp = exif.get_ifd(0x8769).get(36867) or exif.get(306)
            taken = datetime.strptime(str(stamp).strip()[:19], "%Y:%m:%d %H:%M:%S") if stamp else None
        except Exception:                                    # a damaged EXIF block: fall back to the file time
            taken = None
        width, height = img.size
        gray = img.convert("L")
        small = gray.copy()
        small.thumbnail((512, 512))
        sharp = ImageStat.Stat(small.filter(ImageFilter.FIND_EDGES)).var[0]
        cells = list(gray.resize((9, 8)).tobytes())
    mark = 0
    for row in range(8):
        for col in range(8):
            mark = (mark << 1) | (cells[row * 9 + col] > cells[row * 9 + col + 1])
    return taken, width, height, round(sharp, 1), mark


def cmd_photos(args):
    files = image_files(args.images)
    Image = pillow()[0] if pillow() else None
    rows, unreadable = [], []
    for path in files:
        row = {"file": str(path), "taken": None, "from": "file time"}
        facts = None
        if Image:
            try:
                facts = photo_facts(path, Image)
            except Exception as exc:
                unreadable.append({"file": str(path), "reason": str(exc)[:120]})
        if facts:
            taken, row["width"], row["height"], row["sharpness"], row["_mark"] = facts
            if taken:
                row["taken"], row["from"] = taken, "exif"
        if not row["taken"]:
            row["taken"] = datetime.fromtimestamp(path.stat().st_mtime).replace(microsecond=0)
        rows.append(row)
    rows.sort(key=lambda row: (row["taken"], row["file"]))
    scores = sorted(row["sharpness"] for row in rows if "sharpness" in row)
    middle = scores[len(scores) // 2] if scores else 0
    soft = alike = 0
    for index, row in enumerate(rows):
        if "sharpness" in row and len(scores) >= 4 and row["sharpness"] < 0.4 * middle:
            row["soft"] = True
            soft += 1
        for earlier in rows[max(0, index - 12):index]:
            if ("_mark" in row and "_mark" in earlier and "like" not in earlier
                    and abs((row["taken"] - earlier["taken"]).total_seconds()) <= args.within
                    and bin(row["_mark"] ^ earlier["_mark"]).count("1") <= 10):
                row["like"] = earlier["file"]
                alike += 1
                break
    days = {}
    for row in rows:
        row.pop("_mark", None)
        day = row["taken"].strftime("%Y-%m-%d")
        row["taken"] = row["taken"].strftime("%Y-%m-%d %H:%M:%S")
        days.setdefault(day, []).append(row)
    result = {"ok": True, "photos": len(rows),
              "days": [{"date": day, "count": len(items), "photos": items} for day, items in days.items()],
              "soft": soft, "look_alike": alike,
              "from_file_time": sum(1 for row in rows if row["from"] == "file time"),
              "note": "`soft` marks a photo far less sharp than most of this set, and `like` names an earlier "
                      "photo taken close in time that looks nearly the same. Both are hints: look before you drop one."}
    if unreadable:
        result["unreadable"] = unreadable
    if not Image:
        result.update(degraded=True, reason="Pillow is not installed: the order comes from file times, and "
                                            "sharpness and look-alikes were not measured (pip install pillow)")
    if args.out:
        result["out"] = write_text(args.out, json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    return result


def cmd_pdf(args):
    files = image_files(args.images)
    if not pillow():
        return {"ok": False, "degraded": True, "pages": 0,
                "reason": "Pillow is not installed, so the pages were not joined (pip install pillow). "
                          "Deliver the page images in order instead."}
    Image = pillow()[0]
    from PIL import ImageOps
    pages = []
    for path in files:
        try:
            with Image.open(path) as img:
                page = ImageOps.exif_transpose(img).convert("RGB")
        except Exception as exc:
            raise Fail(f"cannot read {path} as an image: {str(exc)[:120]}")
        if max(page.size) > args.max_side:
            page.thumbnail((args.max_side, args.max_side))
        pages.append(page)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    pages[0].save(out, "PDF", save_all=True, append_images=pages[1:], resolution=150.0)
    return {"ok": True, "out": str(out), "pages": len(pages), "bytes": out.stat().st_size}


# ---------------------------------------------------------------- timecheck (a watch plan against its transcript)

CLOCK = r"(?:\d{1,2}:)?\d{1,2}:\d{2}(?:[.,]\d+)?"
CLOCK_RE = re.compile(r"(?<![\d:])(" + CLOCK + r")(?![\d:])")
RANGE_RE = re.compile(r"(?<![\d:])(" + CLOCK + r")\s*(?:-{1,2}>?|–|—|~|→|to|至|到)\s*(" + CLOCK + r")(?![\d:])")


def clock_text(seconds):
    whole = int(round(seconds))
    hours, rest = divmod(whole, 3600)
    return f"{hours}:{rest // 60:02d}:{rest % 60:02d}" if hours else f"{rest // 60}:{rest % 60:02d}"


def cmd_timecheck(args):
    """Check a plan's time ranges and timestamps against the transcript they came from."""
    marks = sorted({clock_seconds(t) for t in CLOCK_RE.findall(read_text(args.transcript))})
    if not marks:
        raise Fail("no timestamps in the transcript (expected 0:00 or 00:00:01,000 style times)")
    end = marks[-1]
    cuts, points, questions = [], [], 0
    for number, line in enumerate(read_text(args.plan).splitlines(), 1):
        stripped = line.strip()
        if re.match(r"^(Q|问)\s*[:：]", stripped):
            questions += 1
        spans = RANGE_RE.findall(stripped)
        for start, stop in spans:
            cuts.append({"line": number, "start": clock_seconds(start), "end": clock_seconds(stop),
                         "text": f"{start}-{stop}"})
        rest = RANGE_RE.sub(" ", stripped)
        for stamp in CLOCK_RE.findall(rest):
            points.append({"line": number, "at": clock_seconds(stamp), "text": stamp,
                           "answer": bool(re.match(r"^(A|答)\s*[:：]", stripped))})
    problems = []
    if not cuts:
        problems.append("the plan has no time ranges (write each cut as 12:30-15:10)")
    near = args.slack
    for cut in cuts:
        where = f"line {cut['line']} ({cut['text']})"
        if cut["end"] <= cut["start"]:
            problems.append(f"{where}: ends before it starts")
        for side in ("start", "end"):
            value = cut[side]
            if value > end + near:
                problems.append(f"{where}: {side} {clock_text(value)} is after the transcript ends ({clock_text(end)})")
            elif min(abs(value - m) for m in marks) > near:
                problems.append(f"{where}: no line of the transcript is within {near:g} s of {clock_text(value)}")
    for before, after in zip(cuts, cuts[1:]):
        if after["start"] < before["end"] - 1e-6:
            problems.append(f"line {after['line']} ({after['text']}) starts before the cut on line "
                            f"{before['line']} ends: cuts must be in order and must not overlap")
    total = sum(max(0.0, c["end"] - c["start"]) for c in cuts)
    if args.target is not None and abs(total - args.target * 60) > args.within * 60 + 1e-6:
        problems.append(f"the cuts add up to {clock_text(total)}, not {args.target:g} minutes "
                        f"(within {args.within:g} min)")
    outside = [p for p in points if not any(c["start"] - 1e-6 <= p["at"] <= c["end"] + 1e-6 for c in cuts)]
    for point in outside:
        kind = "answer" if point["answer"] else "timestamp"
        problems.append(f"line {point['line']}: {kind} {point['text']} is not inside any chosen cut")
    if args.questions is not None and questions != args.questions:
        problems.append(f"{questions} questions (Q: lines), not {args.questions}")
    return {"ok": not problems, "problems": problems, "transcript_end": clock_text(end),
            "cuts": [{"line": c["line"], "start": clock_text(c["start"]), "end": clock_text(c["end"]),
                      "seconds": round(c["end"] - c["start"], 1)} for c in cuts],
            "total": clock_text(total), "total_seconds": round(total, 1),
            "timestamps": len(points), "outside_cuts": len(outside), "questions": questions,
            "note": "Times are checked, not meaning: still read each note against the transcript at its time."}


# ---------------------------------------------------------------- shopping (recipes -> one list)

AMOUNT = r"(?:\d+\s+\d+/\d+|\d+/\d+|\d+(?:[.,]\d+)?|[½¼¾⅓⅔]|半|[一二两三四五六七八九十]+(?=\s*[个只颗根片瓣块把棵条张盒袋包罐瓶杯勺]))"
UNIT_WORDS = {
    "g": ("g", 1), "gram": ("g", 1), "grams": ("g", 1), "克": ("g", 1),
    "kg": ("g", 1000), "kilogram": ("g", 1000), "kilograms": ("g", 1000), "千克": ("g", 1000), "公斤": ("g", 1000),
    "斤": ("g", 500), "两": ("g", 50), "oz": ("g", 28.35), "lb": ("g", 453.6), "lbs": ("g", 453.6),
    "ml": ("ml", 1), "毫升": ("ml", 1), "l": ("ml", 1000), "litre": ("ml", 1000), "liter": ("ml", 1000),
    "litres": ("ml", 1000), "liters": ("ml", 1000), "升": ("ml", 1000),
    "tbsp": ("tbsp", 1), "tablespoon": ("tbsp", 1), "tablespoons": ("tbsp", 1), "汤匙": ("tbsp", 1), "大勺": ("tbsp", 1),
    "tsp": ("tsp", 1), "teaspoon": ("tsp", 1), "teaspoons": ("tsp", 1), "茶匙": ("tsp", 1), "小勺": ("tsp", 1),
    "cup": ("cup", 1), "cups": ("cup", 1), "杯": ("杯", 1), "勺": ("勺", 1),
    "clove": ("clove", 1), "cloves": ("clove", 1), "瓣": ("瓣", 1), "can": ("can", 1), "cans": ("can", 1),
    "罐": ("罐", 1), "瓶": ("瓶", 1), "包": ("包", 1), "袋": ("袋", 1), "盒": ("盒", 1), "把": ("把", 1),
    "根": ("根", 1), "片": ("片", 1), "块": ("块", 1), "颗": ("颗", 1), "棵": ("棵", 1), "条": ("条", 1),
    "张": ("张", 1), "只": ("只", 1), "个": ("个", 1),
}
UNIT_RE = "|".join(sorted((re.escape(u) for u in UNIT_WORDS), key=len, reverse=True))
QUANTITY_RE = re.compile(r"(?<![A-Za-z0-9./])(" + AMOUNT + r")\s*(" + UNIT_RE + r")?(?![a-zA-Z])", re.I)
CN_NUMBERS = {"一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}
TO_TASTE = ("to taste", "a pinch", "pinch", "as needed", "适量", "少许", "少量", "若干", "随意")
INGREDIENT_HEADING = re.compile(r"^#{1,6}\s*(ingredients?|用料|食材|材料|配料|原料)\b", re.I)


def amount_value(text):
    text = text.strip()
    fractions = {"½": 0.5, "¼": 0.25, "¾": 0.75, "⅓": 1 / 3, "⅔": 2 / 3, "半": 0.5}
    if text in fractions:
        return fractions[text]
    if all(ch in CN_NUMBERS for ch in text):
        if text == "十":
            return 10
        if text.startswith("十"):
            return 10 + CN_NUMBERS.get(text[1:], 0)
        if "十" in text:
            tens, _, ones = text.partition("十")
            return CN_NUMBERS[tens] * 10 + (CN_NUMBERS[ones] if ones else 0)
        return CN_NUMBERS[text]
    parts = text.split()
    total = 0.0
    for part in parts:
        if "/" in part:
            top, bottom = part.split("/")
            total += float(top) / float(bottom)
        else:
            total += float(part.replace(",", "."))
    return total


def ingredient_key(name):
    words = name.lower().split()
    if words and re.fullmatch(r"[a-z]+", words[-1]) and len(words[-1]) > 3:
        last = words[-1]
        if re.search(r"(o|s|x|ch|sh)es$", last):
            last = last[:-2]
        elif last.endswith("ies"):
            last = last[:-3] + "y"
        elif last.endswith("s") and not last.endswith("ss"):
            last = last[:-1]
        words[-1] = last
    return " ".join(words)


def recipe_ingredients(path):
    """Ingredient lines of one recipe: the list under an Ingredients / 用料 heading, else every list line."""
    lines = read_text(path).splitlines()
    picked, inside, any_heading = [], False, False
    for number, line in enumerate(lines, 1):
        stripped = line.strip()
        if stripped.startswith("#"):
            inside = bool(INGREDIENT_HEADING.match(stripped))
            any_heading = any_heading or inside
            continue
        if inside and re.match(r"^([-*+]|\d+[.)])\s+", stripped):
            picked.append((number, stripped))
    if not any_heading:
        picked = [(n, l.strip()) for n, l in enumerate(lines, 1) if re.match(r"^\s*[-*+]\s+", l)]
    return picked


def parse_ingredient(text):
    """'- 200 g flour, sifted' -> {name, amount, unit}; amount None when to taste or not given."""
    text = re.sub(r"^([-*+]|\d+[.)])\s+(\[[ xX]\]\s+)?", "", text).strip()
    text = re.sub(r"[（(][^）)]*[）)]", "", text).strip()
    taste = any(word in text.lower() for word in TO_TASTE)
    for word in TO_TASTE:
        text = re.sub(re.escape(word), " ", text, flags=re.I)
    match = QUANTITY_RE.search(text)
    amount = unit = None
    if match:
        amount = amount_value(match.group(1))
        word = (match.group(2) or "").lower()
        unit, factor = UNIT_WORDS.get(word, (None, 1)) if word else (None, 1)
        amount *= factor
        text = (text[:match.start()] + " " + text[match.end():])
    name = re.split(r"[,，;；:：]", text)[0]
    name = re.sub(r"^\s*(of|x)\s+", "", name.strip(), flags=re.I).strip(" .、-")
    return {"name": name, "amount": amount, "unit": unit, "to_taste": taste and amount is None}


def tidy_amount(value):
    return int(value) if abs(value - round(value)) < 1e-6 else round(value, 2)


def cmd_shopping(args):
    recipes = [Path(p) for p in args.recipes]
    home = {ingredient_key(n) for n in list_lines(args.home)} if args.home else set()
    rows, unparsed, problems = {}, [], []
    for recipe in recipes:
        dish = recipe.stem
        found = recipe_ingredients(recipe)
        if not found:
            problems.append(f"{recipe.name}: no ingredient list found (a list under an `## Ingredients` or "
                            "`## 用料` heading)")
        for number, line in found:
            item = parse_ingredient(line)
            if not re.search(r"[^\W\d_]", item["name"]):           # no letter left: not an ingredient line
                unparsed.append(f"{recipe.name}:{number}: {line}")
                continue
            key = (ingredient_key(item["name"]), item["unit"] if item["amount"] is not None else "to taste")
            row = rows.setdefault(key, {"name": item["name"], "amount": 0.0, "unit": item["unit"],
                                        "dishes": [], "counted": item["amount"] is not None})
            if item["amount"] is not None:
                row["amount"] += item["amount"]
            if dish not in row["dishes"]:
                row["dishes"].append(dish)
    by_name = {}
    for (key, unit) in rows:
        by_name.setdefault(key, []).append(unit)
    items = []
    for (key, unit), row in rows.items():
        entry = {"name": row["name"], "dishes": row["dishes"]}
        if row["counted"]:
            amount = row["amount"]
            if unit == "g" and amount >= 1000:
                entry.update(amount=tidy_amount(amount / 1000), unit="kg")
            elif unit == "ml" and amount >= 1000:
                entry.update(amount=tidy_amount(amount / 1000), unit="l")
            else:
                entry.update(amount=tidy_amount(amount), unit=unit)
        else:
            entry["to_taste"] = True
        if key in home:
            entry["at_home"] = True
        if len(by_name[key]) > 1:
            entry["mixed_units"] = True
        items.append(entry)
    items.sort(key=lambda e: (bool(e.get("at_home")), e["name"].lower()))
    mixed = sorted({e["name"] for e in items if e.get("mixed_units")})
    if mixed:
        problems.append("listed in different units, so not added up: " + ", ".join(mixed) +
                        ". Convert by hand or buy both.")
    avoided = []
    for word in (list_lines(args.avoid) if args.avoid else []):
        for recipe in recipes:
            hits = times_in(word, read_text(recipe))
            if hits:
                avoided.append({"word": word, "dish": recipe.stem, "times": hits})
                problems.append(f"'{word}' appears {hits}x in {recipe.name}")
    result = {"ok": not avoided and not unparsed, "dishes": len(recipes), "items": items,
              "to_buy": sum(1 for e in items if not e.get("at_home")), "problems": problems,
              "note": "Amounts are added as written. Round up to what a shop sells and group by aisle yourself."}
    if unparsed:
        result["unparsed"] = unparsed
    if args.avoid:
        result["avoid"] = avoided
    if args.out:
        def line(e):
            if e.get("to_taste"):
                amount = ""
            else:
                amount = f" {e['amount']}" + (f" {e['unit']}" if e.get("unit") else "")
            home_mark = " (at home)" if e.get("at_home") else ""
            return f"- [{'x' if e.get('at_home') else ' '}] {e['name']}{amount}{home_mark} · {', '.join(e['dishes'])}"
        result["out"] = write_text(args.out, "\n".join(line(e) for e in items) + "\n")
    return result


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
           f"<link>{xml_escape(base or './')}</link>"
           f"<description>{xml_escape(str(data.get('description', '')))}</description>"
           f"<language>{xml_escape(str(data.get('language', 'en')))}</language>\n"
           + "\n".join(items) + "\n</channel></rss>\n")
    result = {"ok": True, "out": write_text(out, xml), "items": len(items), "base_url": base or None}
    if not base:
        result.update(degraded=True, reason=(
            "no --base-url, so the feed points at file names only. A podcast app can subscribe once this "
            "folder is served over http(s): run again with --base-url set to that address. Until then, "
            "deliver the audio files and the page directly."))
    return result


# ---------------------------------------------------------------- formats

FORMATS = {
    "tts": {"input": "script.md, script.txt, or JSON [{\"speaker\": \"A\", \"text\": \"...\"}, {\"pause\": 3}]",
            "example": "# Episode 3\n\n今天聊聊潮汐。举个例子：钱塘江大潮。\n\n[pause 2]\n\n下一段从这里开始。\n",
            "dialogue": "A: Welcome back.\nB: Glad to be here.\nA: Let's start.\n",
            "timed": "[at 00:00]\nEasy pace for five minutes.\n[at 05:00]\nPick it up for one minute.\n",
            "rules": ["A line is spoken exactly as written.",
                      "\"A:\" and \"B:\" are speakers only when the script uses such tags throughout, "
                      "or when you pass --speakers A,B or --voices A=...,B=...",
                      "[pause N] (or [停顿 N]) on its own line is N seconds of silence.",
                      "[at MM:SS] waits until that clock time, for cues that must land on time.",
                      "A blank line is a short gap (--gap, default 0.35 s). Headings are not read."],
            "options": ["--lang es|fr|ja|...", "--rate 0.85", "--estimate", "--sample", "--no-normalize"]},
    "page": {"input": "page.md, or JSON {title, subtitle, sections:[{heading, body, items}], cards, checklist, footer}",
             "example": "# Week 3\n\nOne opening line with **bold** and a [link](https://example.org).\n\n"
                        "## Sessions\n1. Tuesday: easy 30 min\n2. Thursday: intervals\n\n"
                        "| Day | Minutes |\n|---|---|\n| Tue | 30 |\n\nQ: What is a tempo run?\nA: Comfortably hard.\n\n"
                        "### A smaller heading inside the section\n\n---\n\n- [ ] Rate this plan\n",
             "notes": ["`##` starts a section; `###` and deeper are small headings inside it; `---` draws a rule.",
                       "`- [ ]` lines are gathered into one checklist at the foot of the page.",
                       "`![caption](photo.jpg)` on its own line shows a photo; neighbouring photos form a grid. "
                       "The path is read from the input file's folder, and `missing_images` in the result "
                       "lists every photo that was not found."],
             "options": ["--audio episode.mp3 (kept relative when beside the page)", "--embed-audio (one file)",
                         "--embed-images (photos inside the page, shrunk to 1600 px: one file that can be sent)"]},
    "deck": {"input": "cards.json [{front, back, tag, example, source}], the engine's own cards.json, or TSV",
             "example": [{"front": "la cuenta", "back": "the bill", "example": "La cuenta, por favor.", "tag": "food"}],
             "options": ["--tag food", "--title \"Week 1\""]},
    "ics": {"input": "JSON {events: [...]} or a list",
            "example": {"events": [{"title": "Easy run", "start": "2026-03-03T07:00", "minutes": 30,
                                    "tz": "Asia/Shanghai", "repeat": "weekly", "alarm_minutes": 15,
                                    "description": "30 min, conversational pace"}]},
            "options": ["repeat: daily|weekdays|weekly|monthly, or rrule", "alarm_minutes", "start: YYYY-MM-DD for all day"]},
    "cards": {"input": "cards.json [{title, body, footer}] or markdown split by lines of ---",
              "example": "# Why tides come twice a day\nThe Moon pulls the near side harder than the far side.\n---\n"
                         "# Spring tides\n- Sun and Moon line up.\n- Twice a month.\n---\n"
                         "# Cost\n| Item | Yuan |\n|---|---|\n| Lunch | 300 |\n| Total | 420 |\n",
              "notes": ["A body takes plain lines, `- ` bullets, `1. ` numbered lines and `| a | b |` table rows.",
                        "Type grows to fill a short card and shrinks to fit a long one. `cut` in the result lists "
                        "cards that were still too long; shorten or split those."],
              "options": ["--width 1080 --height 1350", "--background", "--ink", "--accent",
                          "--center (title cards for a video: text in the middle, no page count)"]},
    "video": {"input": "--images a.png b.png [--audio voice.mp3]", "example": None,
              "options": ["--seconds 3 (per image; default spreads images over the audio)", "--width 1080"]},
    "cut": {"input": "cutlist.csv with a header row: file,in,out,seconds,note",
            "example": "file,in,out,seconds,note\ntitle.png,,,2,title card\nclips/IMG_0412.mov,0:03.5,0:09,,"
                       "the stall opens\nclips/IMG_0415.mov,12,18.5,,close-up of the dumplings\n",
            "rules": ["One row per shot, in the order of the cut. Paths are relative to the CSV's folder.",
                      "in and out are times inside the clip: seconds, MM:SS or HH:MM:SS. Leave both empty "
                      "to use the whole clip.",
                      "An image row is a still: give seconds (default 2).",
                      "The originals are only read. Every shot is written again at one size and frame rate.",
                      "`timeline` in the result gives each shot's start and end in the cut: "
                      "time the captions against it."],
            "options": ["--check (no video: check the list and print the timeline)",
                        "--target 60 (seconds; more than 10% off is a problem)",
                        "--captions captions.srt (check order, overlap, 1 s minimum, inside the cut)",
                        "--width 1080 --height 1920 (default: the first clip's size)",
                        "--fill (crop a shot of another shape to fill the frame; default is black bars)",
                        "--fps 30"]},
    "compare": {"input": "two text files: --source the original, --result the edit or the translation",
                "example": "# 报价\n\n交付日期是 2026年3月5日，总价 12,500 元，首付 30%。\n",
                "result": "# Quote\n\nDelivery is on March 5, 2026. The total is 12,500 yuan, with 30% paid up front.\n",
                "terms": "首付 = paid up front\n交付 = delivery\n",
                "rules": ["Numbers are compared as digits: 12,500 equals 12500, 05 equals 5, "
                          "and a month name beside a digit counts as its number.",
                          "`missing` is in the source but not in the result; `added` is the other way round. "
                          "Each has the words around it, to find it by.",
                          "A number written in words (three, 三, 1.2万) is not seen: read those yourself.",
                          "The files are only read. Nothing is changed."],
                "options": ["--avoid avoid.txt (words the result must not use, one per line)",
                            "--terms glossary.md (lines like `source = target`; other lines are ignored)",
                            "--structure (headings and paragraphs must match in number)",
                            "--no-longer (the result may not have more words than the source)"]},
    "feed": {"input": "JSON {title, description, language, items: [{title, file, date, description}]}",
             "example": {"title": "My morning brief", "language": "zh",
                         "items": [{"title": "第 1 集", "file": "ep01.mp3", "date": "2026-03-02"}]},
             "options": ["--base-url https://host/folder (needed before a podcast app can subscribe)"]},
}


def cmd_formats(args):
    if args.name and args.name not in FORMATS:
        raise Fail("formats knows: " + ", ".join(FORMATS))
    return {args.name: FORMATS[args.name]} if args.name else FORMATS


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
        sp = sub.add_parser(name, help=text, description=text,
                            epilog=f"Input example: kit.py formats {name}" if name in FORMATS else None)
        sp.set_defaults(fn=fn)
        if needs_io:
            sp.add_argument("--in", dest="input", required=True, metavar="FILE", help="input file")
            sp.add_argument("--out", required=True, metavar="PATH", help="where to write")
        return sp

    sp = add("formats", cmd_formats, "a complete input example and the main options for each renderer",
             needs_io=False)
    sp.add_argument("name", nargs="?", metavar="COMMAND")
    sp = add("caps", cmd_caps, "probe what this machine and agent can do", needs_io=False)
    sp.add_argument("--have", metavar="A,B", help="capabilities the agent has itself: " + ", ".join(DECLARABLE))
    sp.add_argument("--save", metavar="DIR", help="also write DIR/caps.json for app.py")
    sp = add("tts", cmd_tts, "speech from a text file; lines are spoken as written, [pause N] is silence")
    sp.add_argument("--lang", metavar="CODE", help="zh, en, es, fr, ja ... (default: zh or en, guessed)")
    sp.add_argument("--voice", help="one voice for every line")
    sp.add_argument("--voices", metavar="A=V1,B=V2", help="a voice per speaker tag")
    sp.add_argument("--speakers", metavar="A,B", help="names that are speaker tags in this script")
    sp.add_argument("--rate", type=float, default=1.0, help="speed where the backend supports it")
    sp.add_argument("--gap", type=float, default=0.35, metavar="SECONDS",
                    help="silence for a blank line between paragraphs (0 for none)")
    sp.add_argument("--estimate", action="store_true", help="no audio: how long the script should run")
    sp.add_argument("--sample", action="store_true",
                    help="voice only the opening, measure this engine's pace, estimate the whole")
    sp.add_argument("--no-normalize", action="store_true", help="skip loudness levelling (needs ffmpeg)")
    sp.add_argument("--force", action="store_true", help="use an engine that does not speak --lang")
    sp = add("page", cmd_page, "one self-contained HTML page")
    sp.add_argument("--audio", metavar="FILE", help="audio to play at the top; kept relative to the page")
    sp.add_argument("--embed-audio", action="store_true", help="put the audio inside the page: one file")
    sp.add_argument("--embed-images", action="store_true", help="put the images inside the page: one file")
    sp = add("deck", cmd_deck, "Anki TSV plus a printable sheet")
    sp.add_argument("--tag", help="only cards with this tag")
    sp.add_argument("--title", help="heading of the printable sheet")
    add("ics", cmd_ics, "calendar events").add_argument("--stamp", help=argparse.SUPPRESS)
    sp = add("cards", cmd_cards, "text cards as PNG files in a folder")
    sp.add_argument("--width", type=int, default=1080)
    sp.add_argument("--height", type=int, default=1350)
    sp.add_argument("--background", default="#fbfaf7")
    sp.add_argument("--ink", default="#1c1b19")
    sp.add_argument("--accent", default="#2f6f5e")
    sp.add_argument("--center", action="store_true",
                    help="title cards for a video: text in the middle of the frame, no page count")
    sp = add("video", cmd_video, "slideshow mp4 from images and optional audio", needs_io=False)
    sp.add_argument("--images", nargs="+", required=True, metavar="FILE")
    sp.add_argument("--audio", metavar="FILE")
    sp.add_argument("--out", required=True, metavar="FILE.mp4")
    sp.add_argument("--seconds", type=float, help="seconds per image (default: spread over the audio)")
    sp.add_argument("--width", type=int, default=1080)
    sp = add("cut", cmd_cut, "a rough cut: join the shots of a cut list into one mp4", needs_io=False)
    sp.add_argument("--in", dest="input", required=True, metavar="CUTLIST.csv")
    sp.add_argument("--out", metavar="FILE.mp4")
    sp.add_argument("--check", action="store_true", help="check the list and print the timeline; no video")
    sp.add_argument("--target", type=float, metavar="SECONDS", help="the length the cut should have")
    sp.add_argument("--captions", metavar="FILE.srt", help="also check this captions file against the cut")
    sp.add_argument("--width", type=int, help="default: the first clip's width")
    sp.add_argument("--height", type=int, help="default: the first clip's height")
    sp.add_argument("--fill", action="store_true",
                    help="crop a shot of another shape to fill the frame (default: black bars)")
    sp.add_argument("--fps", type=int, default=30)
    add("feed", cmd_feed, "RSS 2.0 for audio units").add_argument("--base-url", metavar="URL")
    sp = add("photos", cmd_photos, "photos in the order they were taken, by day, with soft and look-alike shots marked",
             needs_io=False)
    sp.add_argument("--images", nargs="+", required=True, metavar="FILE_OR_FOLDER")
    sp.add_argument("--out", metavar="FILE.json", help="also write the result here")
    sp.add_argument("--within", type=float, default=120, metavar="SECONDS",
                    help="how close in time two photos must be to count as look-alikes (default 120)")
    sp = add("timecheck", cmd_timecheck, "a watch plan's time ranges and timestamps against its transcript",
             needs_io=False)
    sp.add_argument("--transcript", required=True, metavar="FILE")
    sp.add_argument("--plan", required=True, metavar="FILE.md")
    sp.add_argument("--target", type=float, metavar="MINUTES", help="what the cuts should add up to")
    sp.add_argument("--within", type=float, default=1, metavar="MINUTES", help="allowed difference (default 1)")
    sp.add_argument("--questions", type=int, metavar="N", help="how many Q: lines the plan should have")
    sp.add_argument("--slack", type=float, default=3, metavar="SECONDS",
                    help="how far a cut's start or end may be from a transcript line (default 3)")
    sp = add("shopping", cmd_shopping, "one shopping list from several recipes, amounts added up", needs_io=False)
    sp.add_argument("--recipes", nargs="+", required=True, metavar="FILE.md")
    sp.add_argument("--home", metavar="FILE", help="what is already at home, one item a line")
    sp.add_argument("--avoid", metavar="FILE", help="allergens and foods to avoid, one a line; searched in every recipe")
    sp.add_argument("--out", metavar="FILE.md", help="also write the list as checklist lines")
    sp = add("costs", cmd_costs, "a cost table checked: each price times its count, total, share per person, budget",
             needs_io=False)
    sp.add_argument("--in", dest="input", required=True, metavar="COSTS.json")
    sp.add_argument("--people", type=int, help="how many share the cost (default 1, or people in the file)")
    sp.add_argument("--budget", type=float, help="most the whole plan may cost")
    sp.add_argument("--budget-per-person", type=float, help="most one person's share may be")
    sp.add_argument("--out", metavar="FILE.md", help="also write the cost card")
    sp = add("weather", cmd_weather, "a forecast turned into decisions: clothes, rain gear, go or move, warnings first",
             needs_io=False)
    sp.add_argument("--forecast", required=True, metavar="FORECAST.json", help="source, issued, places, warnings")
    sp.add_argument("--points", required=True, metavar="POINTS.json", help="the day's decision points and profile")
    sp.add_argument("--now", metavar="YYYY-MM-DDTHH:MM", help="the time the brief is written (default: now)")
    sp.add_argument("--max-age", type=float, default=12, metavar="HOURS", help="oldest usable forecast (default 12)")
    sp.add_argument("--horizon", type=float, default=2, metavar="DAYS",
                    help="plans further out than this hold for now (default 2)")
    sp.add_argument("--rain-gear", type=float, metavar="PERCENT", help="rain chance that calls for rain gear")
    sp.add_argument("--aqi-limit", type=float, metavar="N", help="air quality index above which a plan is reconsidered")
    sp.add_argument("--wind-limit", type=float, metavar="N", help="wind at which a plan is reconsidered (default force 6, or the same in the forecast's unit)")
    sp.add_argument("--feels-cold", action="store_true", help="dress as if three degrees colder")
    sp.add_argument("--lang", choices=["en", "zh"], help="language of the brief (default: from the point names)")
    sp.add_argument("--out", metavar="FILE.txt", help="also write the brief")
    sp = add("paper", cmd_paper, "a morning paper checked and written: sources, times, repeats, headline words",
             needs_io=False)
    sp.add_argument("--in", dest="input", required=True, metavar="STORIES.json")
    sp.add_argument("--now", metavar="YYYY-MM-DDTHH:MM", help="when the paper goes out; reports are aged from it")
    sp.add_argument("--max-age", type=float, default=24, metavar="HOURS",
                    help="a story whose newest report is older is a problem unless marked update (default 24)")
    sp.add_argument("--max", type=int, metavar="N", help="most stories the paper may carry")
    sp.add_argument("--recent", metavar="FILE", help="headlines of recent editions, one a line")
    sp.add_argument("--alike", type=float, default=0.6, metavar="0-1",
                    help="how alike two headlines are before one counts as a repeat (default 0.6)")
    sp.add_argument("--need-unconfirmed", action="store_true", help="a problem when the paper has no could-not-confirm list")
    sp.add_argument("--lang", choices=["en", "zh"], help="language of the labels (default: from the headlines)")
    sp.add_argument("--out", metavar="FILE.md", help="also write the paper as Markdown for `kit.py page`")
    sp = add("roundtable", cmd_roundtable, "a roundtable answer checked and written: positions, holders, "
             "evidence, weakest points, what each dispute is about", needs_io=False)
    sp.add_argument("--in", dest="input", required=True, metavar="ROUNDTABLE.json")
    sp.add_argument("--min", type=int, default=3, metavar="N", help="fewest positions (default 3)")
    sp.add_argument("--max", type=int, default=4, metavar="N", help="most positions (default 4)")
    sp.add_argument("--short-sentences", type=int, default=3, metavar="N",
                    help="most sentences in the short version (default 3)")
    sp.add_argument("--recommend", action="store_true", help="the person asked for a recommendation")
    sp.add_argument("--no-web", action="store_true",
                    help="no sources could be checked: opened sources are not required and the answer says so")
    sp.add_argument("--min-words", type=int, metavar="N", help="a problem when the answer is shorter")
    sp.add_argument("--max-words", type=int, metavar="N", help="a problem when the answer is longer")
    sp.add_argument("--lang", choices=["en", "zh"], help="language of the labels (default: from the question)")
    sp.add_argument("--out", metavar="FILE.md", help="also write the answer as Markdown for `kit.py page`")
    sp = add("pdf", cmd_pdf, "page images joined into one PDF, in the order given", needs_io=False)
    sp.add_argument("--images", nargs="+", required=True, metavar="FILE_OR_FOLDER")
    sp.add_argument("--out", required=True, metavar="FILE.pdf")
    sp.add_argument("--max-side", type=int, default=2400, metavar="PIXELS",
                    help="shrink a page whose longer side is larger than this (default 2400)")
    sp = add("compare", cmd_compare, "check an edit or a translation against its source: numbers, length, terms",
             needs_io=False)
    sp.add_argument("--source", required=True, metavar="FILE", help="the original text")
    sp.add_argument("--result", required=True, metavar="FILE", help="the edited or translated text")
    sp.add_argument("--avoid", metavar="FILE", help="words the result must not use, one per line")
    sp.add_argument("--terms", metavar="FILE", help="agreed renderings, one `source = target` per line")
    sp.add_argument("--structure", action="store_true",
                    help="a problem when the two differ in the number of headings or paragraphs")
    sp.add_argument("--no-longer", action="store_true", help="a problem when the result has more words")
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
