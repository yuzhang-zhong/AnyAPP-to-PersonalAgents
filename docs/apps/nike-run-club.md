<img src="../icons/nike-run-club.svg" alt="" width="56" height="56">

# Turn Nike Run Club into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate Nike Run Club. It rebuilds what the app is for:** Makes a guided run for your ears: an audio session for each planned run, with a warm-up, intervals called out by the clock and encouragement in the tone you like, built from the runs you report and adjusted every week.

[简体中文](nike-run-club.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/nike-run-club.html) · Loop: `feed` · Blueprint: `catalog/nike-run-club.json`

![Workflow for Nike Run Club: Plan → Easy → Guidance → Script → Voice → Deliver → Adapt](../flows/nike-run-club.svg)

## What job does it do for you?

Get out the door and through the run with a voice that tells you what to do next.

## What do you say, and what do you get?

- **You say:** Be my Nike Run Club. I can run Tuesday, Thursday and Saturday mornings for about 30 minutes, and I want to run my first 5 km by April. Keep the voice calm and don't talk too much.
- **You get:** Before each run you get run.mp3 and a cue sheet page. Thursday's 30 minutes, for example: a 5-minute warm-up, six rounds of 2 minutes faster and 2 minutes easy called out by the clock, and a cool-down. After you report "28 min, effort 7", next week's sessions change to match.

## What are the steps?

1. **Plan** Take the length and difficulty from the brief in `app.py plan`, and choose the kind of run from the weekly pattern in the profile: easy, intervals or long. Keep this week's total within 10 percent above last week's reported minutes, and hold or cut it if effort was above 8 or runs were missed. To check, write this week's runs so far and today's into `week.json` (title, start, minutes) and run `app.py progress week.json --last MIN --effort N --missed N --dry-run` with last week's minutes, mean effort and missed runs from the person's reports; if ok is false, make today's run shorter or easier.
   - **You confirm**: Today's run: distance and effort
2. **Easy** Swap today's session for an easy run of the same length or less: conversational pace, no intervals, and say why in one line.
   - **Only when**: The last two runs were rated hard
3. **Guidance** (`web`) Check the session's structure and the week's progression against a published running reference, and name it in the cue sheet.
   - Without `web`: Keep to easy running, walk breaks and simple intervals under the 10 percent rule, and say the session was not checked against a reference.
4. **Script** Write the cue sheet with a clock time on every line: warm-up, the start and end of each interval, the halfway mark, cool-down, and short encouragement in the person's tone in between. Open with one line saying this is not medical advice and that pain, dizziness or chest discomfort means stop.
5. **Voice** (`tts`, `ffmpeg`) Write the cues into one file, `cues.md`, with a line such as `[at 05:00]` before each cue; `kit.py tts --in cues.md --out run.mp3` then speaks every cue at its clock time and fills the rest with silence, so `run.mp3` lasts the whole run. If the result carries a warning that a cue starts late, shorten the cue before it.
   - Without `tts`: Deliver the cue sheet as a page (`kit.py page --in cues.md --out run.html`) to follow with a watch, and say that no voice engine is installed.
   - Without `ffmpeg`: Voice the whole cue sheet as one short briefing with `kit.py tts --in cues.md --out briefing.mp3` to hear before the run, and rely on the cue sheet page for the timing.
6. **Deliver** Send the audio and the cue sheet page (`kit.py page --in cues.md --out run.html`) with one line on what today's run is for. `app.py log` it with `--tag kind=intervals` or the kind it was.
7. **Adapt** When the person reports the run, ask for a 1-5 rating and record it with `app.py rate UNIT STARS --note "28 min, effort 7, too hard"`; words such as too long or too hard change the next session. If they report pain, injury, dizziness or chest discomfort, plan no hard running, say this is not medical advice and tell them to see a doctor before running again.
   - **Goes back to Plan**: Effort was too high

## What does it ask you, once?

- What are you running for, and by when: a first 5 km, a faster 10 km, or simply three runs a week?
- Which days and how many minutes can you run, and what have you run in the last month?
- Any injury, pain or medical advice that limits your running?
- How should the voice sound (calm, cheerful, strict, funny), and how much talking do you want?

## How does it learn what you like?

The person's report after each run (minutes, effort from 1 to 10, anything that hurt) and a 1-5 rating of the session, with words such as too long, too hard or talk less.

It tunes: session length, how hard the intervals are, the mix of easy, interval and long runs, how much the voice talks, and in what tone.

## Which algorithm runs the loop?

**Recommender**. The same method as the recall, ranking and re-ranking pipeline behind the YouTube, TikTok and Toutiao feeds, cut down to one person.

1. Recall: queued requests, series in progress, interests and any candidates passed in
2. Score: affinity × freshness × length fit × series boost
3. Explore: Thompson sampling on each topic's Beta posterior, so untried topics still get turns
4. Re-rank: maximal marginal relevance, so one topic does not fill the whole day

It learns from: Stars per unit, notes such as "too long", and every `pick`.

## What does it check before delivering?

- Every cue has a clock time, the times are in order, and the last cue ends at the planned length.
- The audio file exists and plays; in the full-length version, three cues picked at random start within five seconds of their clock time.
- This week's planned minutes are no more than 10 percent above last week's reported minutes, and lower if effort was above 8.
- The session opens by saying it is not medical advice and to stop on pain, dizziness or chest discomfort.
- After any report of pain or injury, the next plan has no hard running and tells the person to see a doctor before continuing.

## What stays in Nike Run Club?

GPS distance and pace, heart rate from a watch, Nike's own guided runs and coaches, challenges, badges and friends. The agent cannot measure your run or hear your breathing; it goes by what you report, and it never copies Nike's audio.

## What does the agent need?

Required: `write`. Better with: `web`, `tts`, `ffmpeg`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold nike-run-club --out SKILLS_DIR
```

Full blueprint: [`catalog/nike-run-club.json`](../../skills/anyapp-to-personalagents/catalog/nike-run-club.json)

## Why is Nike Run Club in the list?

- **Use:** Nike publishes no current user figure. The only figure seen is a third-party estimate of 69.9 million iOS installs (AppGoblin, crawl of 14 December 2026); it is a model, not a Nike number. ([source](https://appgoblin.info/apps/387771637))
- **Official connector:** No official MCP server or agent connector found. Checked on 2026-12-15.

## Other apps with the same loop

[Bilibili](bilibili.md) · [Dedao](dedao.md) · [Fanqie Novel](fanqie.md) · [Moji Weather](moji-weather.md) · [Toutiao](toutiao.md) · [Xiachufang](xiachufang.md) · [Ximalaya](ximalaya.md) · [Calm](calm.md) · [Google News](google-news.md) · [NYT Games](nyt-games.md)
