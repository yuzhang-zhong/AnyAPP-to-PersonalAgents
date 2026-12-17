<img src="../icons/youtube.svg" alt="" width="56" height="56">

# Turn YouTube into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate YouTube. It rebuilds what the app is for:** Turns one long video into a watch plan: from its transcript it picks the 20 minutes worth your time as a timestamped cut list, adds notes and a five-question quiz on one page, and sends you back to YouTube to watch only those parts.

[简体中文](youtube.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/youtube.html) · Loop: `studio` · Blueprint: `catalog/youtube.json`

![Workflow for YouTube: Fetch → Intake → Map → Cut → Notes → Quiz → Deliver](../flows/youtube.svg)

## What job does it do for you?

Get what matters out of a long video without giving it the whole evening.

## What do you say, and what do you get?

- **You say:** This conference talk is 2 hours 10 minutes and I have 20. Here is the transcript. I want the parts about how they cut their cloud bill.
- **You get:** watch-plan.html: seven cuts adding up to 19 min 40 s, such as 00:41:10 to 00:44:30 "moving batch jobs to spot instances", eight notes with timestamps, a five-question quiz with the answers on the back of each card, and one line naming the three topics left out.

## What are the steps?

1. **Fetch** (`web`) If the person sent a link instead of a transcript, read the video's title, channel, length and public captions with timestamps, and save the captions as `transcript.txt`. Read text only: never download the video or its audio.
   - Without `web`: Ask the person to open the transcript panel under the video ("Show transcript"), copy it with the timestamps, and paste it here or send it as a file.
   - **Only when**: The person sent a link, not a transcript
2. **Intake** (`files`) Save pasted text as `transcript.txt`, then `app.py job new --input transcript.txt` opens the job and records the file's checksum. Check that the timestamps run to the end of the video; if there are none, ask for a transcript that has them.
3. **Map** Split the transcript into segments where the subject changes, each with a start time, an end time and one line on what is said. Mark each segment as core, supporting or skippable for what the person wants from the video.
   - **You confirm**: Which parts are worth watching
4. **Cut** Choose segments in their original order until they add up to the target length, within one minute. For each cut write the start, the end, the duration and one line on why it is worth watching, then say in one line what was left out.
5. **Notes** Write six to ten notes in your own words, each with the timestamp where it is said and at most one short quoted sentence. Then write five quiz questions that can be answered from the chosen cuts alone, each with its answer and timestamp.
   - **Goes back to Cut**: A timestamp misses the transcript
6. **Quiz** Write five questions on the parts worth watching, each answerable from one cut, with the timestamp in the answer.
7. **Deliver** Put the cut list (each cut as `12:30-15:10` and its reason), the notes and the quiz (as `Q:` and `A:` lines, which become flip cards, each answer with its timestamp) into `plan.md`. Run `kit.py timecheck --transcript transcript.txt --plan plan.md --target MINUTES --questions N` and fix every problem it lists, then `kit.py page --in plan.md --out watch-plan.html`. Then `app.py job done JOB --output watch-plan.html`, `app.py log` it with `--tag subject=...`, and ask for a 1-5 rating.

## What does it ask you, once?

- What do you want from this video: the main argument, the how-to steps, or the answer to one specific question?
- How many minutes can you give it? The default is 20.
- What do you already know about the subject, so the plan can skip the basics?

## How does it learn what you like?

A 1-5 rating per plan, words such as too long, too thin or the quiz was too easy, and which cuts the person says they skipped.

It tunes: the target length, how much background is kept, how many notes there are, how hard the quiz is.

## Which algorithm runs the loop?

**Creative bandit**. The same method as the template and creative testing of CapCut and ad platforms, where each style choice is an arm, cut down to one person.

1. Arms: every value of every style dimension the blueprint tracks
2. Sample: Thompson sampling on stars for that value
3. Recommend: the best value per dimension, or the best of the presets passed in

It learns from: Stars on units logged with those tags, and every `pick`.

## What does it check before delivering?

- Every start and end time in the cut list exists in the transcript; the cuts are in order and do not overlap.
- The cuts add up to the target length, within one minute.
- Every note and every quiz answer points to a timestamp inside a chosen cut, and the answer can be found there.
- The quiz has exactly the number of questions in the profile, and each has one clear answer.
- No video or audio was downloaded, clipped or re-uploaded, and no note quotes more than one short sentence.

## What stays in YouTube?

The video itself, the creator's channel, comments, subscriptions and recommendations. You watch the chosen parts on YouTube; the agent reads only the transcript and never downloads, clips or re-uploads anything.

## What does the agent need?

Required: `write`, `files`. Better with: `web`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold youtube --out SKILLS_DIR
```

Full blueprint: [`catalog/youtube.json`](../../skills/anyapp-to-personalagents/catalog/youtube.json)

## Why is YouTube in the list?

- **Use:** YouTube publishes no total monthly user figure; its press page says logged-in users are "in the billions". Over 2 billion logged-in viewers watch music videos each month (YouTube, 23 October 2025), and YouTube Music and Premium have 125 million subscribers including trials (YouTube, 5 March 2025). Both figures were read on a secondary page that cites YouTube's blog. ([source](https://www.digitalapplied.com/blog/youtube-statistics-2026-platform-data-points))
- **Official connector:** No official MCP server or agent connector found. Google's own MCP server list, updated 2026-12-11, has no YouTube server. A third-party connector from vidIQ for YouTube research is in Anthropic's directory, and community transcript servers exist; none is from YouTube. Checked on 2026-12-15.

## Other apps with the same loop

[CamScanner](camscanner.md) · [Jianying](jianying.md) · [Google Photos](google-photos.md) · [Google Translate](google-translate.md) · [Grammarly](grammarly.md) · [LinkedIn](linkedin.md)
