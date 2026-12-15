# Turn Jianying (剪映) into a skill your personal agent runs

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate Jianying. It rebuilds what the app is for:** Makes the rough cut from your own clips: you hand over the footage with a transcript or a description, and it returns a cut list, a captions file, title cards and, where ffmpeg exists, an assembled draft video for you to finish in the app.

[简体中文](jianying.zh.md) · [All 30 workflows](../../README.md#what-does-each-app-look-like-as-a-workflow) · Loop: `studio` · Blueprint: `catalog/jianying.json`

![Workflow for Jianying: Intake → Log → Cut → Cards → Assemble → Deliver](../flows/jianying.svg)

## What job does it do for you?

Turn a pile of raw clips into a video worth posting without spending the evening on the timeline.

## What do you say, and what do you get?

- **You say:** I shot 14 clips at the Saturday market and wrote down what I said in each. Give me a 60-second vertical rough cut with Chinese captions, and I will add music in Jianying.
- **You get:** A `cutlist.csv` with 17 shots from 11 of the 14 clips adding up to 58 seconds, a `captions.srt` with 21 lines, 3 title cards as PNG files and a `draft.mp4`. A note says clips 4, 9 and 12 were left out for wind noise, and that music and transitions are still to do in the app.

## What are the steps?

1. **Intake** (`files`) `app.py job new --input CLIPS...` opens the job and records a checksum of every clip. Read the transcript or description and note the target length and orientation. Never edit, move or delete the originals.
2. **Log** (`vision`) Look at frames from each clip and write a shot log: file, start and end time of each usable stretch, what happens, what is said, and any flaw such as shake, blur or bad sound.
   - Without `vision`: Build the shot log from the transcript or the person's description alone, mark every entry as not seen, and ask the person to confirm the start and end of the three moments that matter most.
3. **Cut** Write `cutlist.csv`, one row per shot in order: clip file, in time, out time, length and why it is there. Put the strongest moment in the first three seconds and keep the total within the target length. Then write `captions.srt` from the transcript, timed against the new timeline, at most two short lines per caption.
4. **Cards** (`image`) Write the title card and any section cards as `titles.json`, a few words each, and draw them with `kit.py cards --in titles.json --out cards`. Pass `--width` and `--height` to match the orientation.
   - Without `image`: Skip the images. List the title text and where each title goes in `cutlist.csv` so the person can type it into a text template in the app.
5. **Assemble** (`ffmpeg`) Cut each row of the cut list out of its clip with ffmpeg into a new file, place the title cards as stills, and join everything in order into `draft.mp4` at one resolution and frame rate. Keep `captions.srt` beside it as a separate file.
   - Without `ffmpeg`: Do not assemble a video. Deliver the cut list, the captions file and the title cards, say that ffmpeg is not installed on this machine, and explain that the cut list can be followed row by row in the app.
6. **Deliver** Report the running time, what was left out and why, and what is still to finish in the app: music, transitions, effects, colour. `app.py job done JOB --output cutlist.csv captions.srt ...`, then `app.py log` and ask for a 1-5 rating.

## What does it ask you, once?

- Where are the clips, and is there a transcript, or can you describe in a few lines what happens in each?
- What is the video for, who watches it, and how long should it run?
- Vertical or horizontal, and in which language should the captions be?
- Is there a moment that must be in, or one that must stay out?

## How does it learn what you like?

The person moves, trims or drops a shot, rewrites a caption, or rates the cut from 1 to 5.

It tunes: how fast the cuts come, how the video opens, caption length and line breaks, how many title cards and what they say.

## What does it check before delivering?

- No original clip was changed or moved: `app.py job done` reports originals_intact true.
- Every row of the cut list names a real input file, with in and out times inside that clip's length.
- The cut list adds up to within 10 percent of the target length, and the draft video, if one was made, matches that total.
- Every caption line is taken from the transcript; nothing is put in a speaker's mouth, and with no transcript the captions file holds only titles marked as written by the agent.
- Captions do not overlap, are in time order, and each stays on screen for at least one second.

## What stays in Jianying?

Templates, effects, transitions, the music library, automatic captions from speech, frame-level trimming, export and posting. The agent hands over a rough cut and its files; it never opens Jianying, never touches a draft folder and never posts anything.

## What does the agent need?

Required: `write`, `files`. Better with: `ffmpeg`, `vision`, `image`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#how-do-i-install-it)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold jianying --out SKILLS_DIR
```

Full blueprint: [`catalog/jianying.json`](../../skills/anyapp-to-personalagents/catalog/jianying.json)

## Why is Jianying in the list?

- **Use:** No current user figure for Jianying was found. A QuestMobile report on the first half of 2026 mentions the app but gives no monthly figure. ([source](not disclosed))
- **Official connector:** No official MCP server or agent connector found for Jianying. Community MCP servers that work with Jianying or CapCut drafts exist; none is official. CapCut, the international edition, has an official ChatGPT plugin installed as a skill, which its own page says is not offered as a CapCut MCP server. Checked on 2026-12-15.

## Other apps with the same loop

[CamScanner](camscanner.md) · [Google Photos](google-photos.md) · [Google Translate](google-translate.md) · [Grammarly](grammarly.md) · [LinkedIn](linkedin.md) · [YouTube](youtube.md)
