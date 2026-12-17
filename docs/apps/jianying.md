<img src="../icons/jianying.svg" alt="" width="56" height="56">

# Turn Jianying into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate Jianying. It rebuilds what the app is for:** Makes the rough cut from your own clips: you hand over the footage with a transcript or a description, and it returns a cut list, a captions file, title cards and, where ffmpeg exists, an assembled draft video for you to finish in the app.

[简体中文](jianying.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/jianying.html) · Loop: `studio` · Blueprint: `catalog/jianying.json`

![Workflow for Jianying: Intake → Log → Captions → Cards → Cut → Assemble → Deliver](../flows/jianying.svg)

## What job does it do for you?

Turn a pile of raw clips into a video worth posting without spending the evening on the timeline.

## What do you say, and what do you get?

- **You say:** I shot 14 clips at the Saturday market and wrote down what I said in each. Give me a 60-second vertical rough cut with Chinese captions, and I will add music in Jianying.
- **You get:** A `cutlist.csv` with 17 shots from 11 of the 14 clips adding up to 58 seconds, a `captions.srt` with 21 lines, 3 title cards as PNG files and a `draft.mp4`. A note says clips 4, 9 and 12 were left out for wind noise, and that music and transitions are still to do in the app.

## What are the steps?

1. **Intake** (`files`) `app.py job new --input CLIPS...` opens the job and records a checksum of every clip. Read the transcript or description and note the target length and orientation. Never edit, move or delete the originals.
2. **Log** (`vision`) Look at frames from each clip and write a shot log: file, start and end time of each usable stretch, what happens, what is said, and any flaw such as shake, blur or bad sound.
   - Without `vision`: Build the shot log from the transcript or the person's description alone, mark every entry as not seen, and ask the person to confirm the start and end of the three moments that matter most.
3. **Captions** Write `captions.srt` from the transcript, one line of at most 16 Chinese characters or 42 letters, timed to the speech.
4. **Cards** (`image`) Write the title card and any section cards as `titles.json`, a few words each, and draw them with `kit.py cards --in titles.json --out cards --center`, which writes `cards/card-01.png` and so on. Pass `--width` and `--height` to match the orientation.
   - Without `image`: Skip the images. Put each title's text in the `note` column of the shot it belongs to in `cutlist.csv`, so the person can type it into a text template in the app.
5. **Cut** Write `cutlist.csv` with the header `file,in,out,seconds,note`, one row per shot in order: the clip, the in and out time inside that clip, and in `note` why the shot is there. A title card is a row too: its image as `file` and how long it stays as `seconds`. Put the strongest moment in the first three seconds. `kit.py cut --in cutlist.csv --check --target SECONDS` checks every row against its clip and prints `timeline`, each shot's start and end in the cut; fix what `problems` lists. Then write `captions.srt` from the transcript, timed against that timeline, at most two short lines per caption, and run the check again with `--captions captions.srt`.
   - **You confirm**: Approve the cut list before rendering
6. **Assemble** (`ffmpeg`) `kit.py cut --in cutlist.csv --out draft.mp4 --width W --height H` cuts every row out of its clip into a new file, holds the title cards as stills and joins everything in order at one size and frame rate. A shot of another shape gets black bars; add `--fill` to crop it to the frame. Check that `seconds` in the result matches `planned_seconds`. Keep `captions.srt` beside the video as a separate file.
   - Without `ffmpeg`: Do not assemble a video. Deliver the cut list, the captions file and the title cards, say that ffmpeg is not installed on this machine, and explain that the cut list can be followed row by row in the app. `kit.py cut --check` still prints the timeline.
   - **Goes back to Cut**: A clip runs over
7. **Deliver** Report the running time, what was left out and why, and what is still to finish in the app: music, transitions, effects, colour. `app.py job done JOB --output cutlist.csv captions.srt ...`, then `app.py log` and ask for a 1-5 rating.

## What does it ask you, once?

- Where are the clips, and is there a transcript, or can you describe in a few lines what happens in each?
- What is the video for, who watches it, and how long should it run?
- Vertical or horizontal, and in which language should the captions be?
- Is there a moment that must be in, or one that must stay out?

## How does it learn what you like?

The person moves, trims or drops a shot, rewrites a caption, or rates the cut from 1 to 5.

It tunes: how fast the cuts come, how the video opens, caption length and line breaks, how many title cards and what they say.

## Which algorithm runs the loop?

**Creative bandit**. The same method as the template and creative testing of CapCut and ad platforms, where each style choice is an arm, cut down to one person.

1. Arms: every value of every style dimension the blueprint tracks
2. Sample: Thompson sampling on stars for that value
3. Recommend: the best value per dimension, or the best of the presets passed in

It learns from: Stars on units logged with those tags, and every `pick`.

## What does it check before delivering?

- No original clip was changed or moved: `app.py job done` reports originals_intact true.
- `kit.py cut --check --target SECONDS --captions captions.srt` reports no `problems`: every row names a real file with in and out times inside that clip, the total is within 10 percent of the target, and captions are in order, do not overlap and each stays at least one second.
- The draft video, if one was made, runs as long as the cut list adds up to: `seconds` matches `planned_seconds` to within half a second.
- Every caption line is taken from the transcript; nothing is put in a speaker's mouth, and with no transcript the captions file holds only titles marked as written by the agent.

## What stays in Jianying?

Templates, effects, transitions, the music library, automatic captions from speech, frame-level trimming, export and posting. The agent hands over a rough cut and its files; it never opens Jianying, never touches a draft folder and never posts anything.

## What does the agent need?

Required: `write`, `files`. Better with: `ffmpeg`, `vision`, `image`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold jianying --out SKILLS_DIR
```

Full blueprint: [`catalog/jianying.json`](../../skills/anyapp-to-personalagents/catalog/jianying.json)

## Why is Jianying in the list?

- **Use:** No current user figure for Jianying was found. A QuestMobile report on the first half of 2026 mentions the app but gives no monthly figure. (source: not disclosed)
- **Official connector:** No official MCP server or agent connector found for Jianying. Community MCP servers that work with Jianying or CapCut drafts exist; none is official. CapCut, the international edition, has an official ChatGPT plugin installed as a skill, which its own page says is not offered as a CapCut MCP server. Checked on 2026-12-15.

## Other apps with the same loop

[CamScanner](camscanner.md) · [Google Photos](google-photos.md) · [Google Translate](google-translate.md) · [Grammarly](grammarly.md) · [LinkedIn](linkedin.md) · [YouTube](youtube.md)
