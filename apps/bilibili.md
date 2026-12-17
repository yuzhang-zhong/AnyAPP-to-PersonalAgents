<img src="../icons/bilibili.svg" alt="" width="56" height="56">

# Turn Bilibili into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate Bilibili. It rebuilds what the app is for:** Makes explainer video lessons for you alone: it scripts each lesson, draws the cards, records the voice and cuts them into a short video, as a series that starts from what you already know.

[简体中文](bilibili.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/bilibili.html) · Loop: `feed` · Blueprint: `catalog/bilibili.json`

![Workflow for Bilibili: Plan → Research → Script → Check → Draw → Voice → Cut → Deliver](../flows/bilibili.svg)

## What job does it do for you?

Learn a subject by watching short, clear explainer videos, one after another.

## What do you say, and what do you get?

- **You say:** I keep saving linear algebra videos on Bilibili and never watching them. Make me my own series: four minutes each, three a week, starting from high-school maths.
- **You get:** Every Monday, Wednesday and Friday at 20:00 a four-minute vertical video, starting with "Lesson 1: what a vector is, with a map of your commute", ten cards with voice, one exercise at the end and notes with sources.

## What are the steps?

1. **Plan** Take the brief from `app.py plan`. Lessons on a topic form a series. When the brief has no `series`, or `series.finished` is true, first write an outline of four to eight lessons that starts from what the person already knows and store it: `app.py series set "TOPIC" --title "SERIES TITLE" --episode "..." --episode "..."`; `app.py plan --show` then shows the brief with its place. Teach the lesson named in `series.this`, building on `so_far`, and write its one learning goal: after watching, the person can do one specific thing.
   - **You confirm**: Approve the lesson outline
2. **Research** (`web`) Find two or more reliable sources for the lesson and note the facts, the standard example and the common mistake, each with its source.
   - Without `web`: Teach only settled material you are sure of or that the person supplied, and say in the lesson notes that nothing was checked online.
3. **Script** Write the lesson as 6 to 12 cards. Each card has a title of a few words, at most three short lines on screen, and the narration spoken over it, about 20 seconds per card. Open with a question, end with a recap and one exercise.
4. **Check** Read the cards and narration against the notes. Fix any fact without a source, any card that cannot be read in five seconds, and any step that skips something the series has not taught.
   - **Goes back to Research**: A claim has no source
5. **Draw** (`image`) `kit.py cards --in cards.json --out frames` draws the cards.
   - Without `image`: Skip the video. Deliver the lesson as a page with `kit.py page`, one section per card, with the audio attached if a voice engine exists.
6. **Voice** (`tts`) `kit.py tts --in narration.md --out voice.mp3` records the narration, one card's lines at a time.
   - Without `tts`: Make a silent video with the narration written on each card as a caption line.
7. **Cut** (`ffmpeg`) `kit.py video --images frames/*.png --audio voice.mp3 --out lesson.mp4` cuts the cards to the voice, each card on screen while its lines are read.
   - Without `ffmpeg`: Send the cards and the audio separately, with the order, and say that ffmpeg is not installed.
   - **Goes back to Script**: A card is too short to read
8. **Deliver** Send the video with the lesson title, its place in the series and the exercise. `app.py log` it with `--tag series=...`, then ask for a 1-5 rating and whether the pace was right.

## What does it ask you, once?

- What do you want to learn, and what should you be able to do at the end?
- What do you already know about it? One or two sentences is enough.
- How many lessons a week, and how long should each be?
- Vertical for the phone or horizontal for a larger screen?

## How does it learn what you like?

A 1-5 rating per lesson, whether the exercise was solved, and words such as too fast or too easy.

It tunes: lesson length, how big a step each lesson takes, which series continue, how much text goes on a card.

## Which algorithm runs the loop?

**Recommender**. The same method as the recall, ranking and re-ranking pipeline behind the YouTube, TikTok and Toutiao feeds, cut down to one person.

1. Recall: queued requests, series in progress, interests and any candidates passed in
2. Score: affinity × freshness × length fit × series boost
3. Explore: Thompson sampling on each topic's Beta posterior, so untried topics still get turns
4. Re-rank: maximal marginal relevance, so one topic does not fill the whole day

It learns from: Stars per unit, notes such as "too long", and every `pick`.

## What does it check before delivering?

- The lesson has exactly one learning goal, and the closing exercise tests it.
- Every fact traces to a noted source, listed in the lesson notes.
- No card carries more than three lines, and the video length is within 15 percent of the brief.
- The video file plays from start to end and the voice matches the cards in order.

## What stays in Bilibili?

Creators and their videos, anime and shows, bullet comments, live streams and the community. The agent makes new lessons from sources; it never downloads, cuts or re-voices anyone's video.

## What does the agent need?

Required: `write`. Better with: `web`, `image`, `tts`, `ffmpeg`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold bilibili --out SKILLS_DIR
```

Full blueprint: [`catalog/bilibili.json`](../../skills/anyapp-to-personalagents/catalog/bilibili.json)

## Why is Bilibili in the list?

- **Use:** 394 million monthly and 124 million daily active users in the third quarter of 2026 (company report). QuestMobile counts 235 million monthly users of the app alone, averaged over January to October 2026. ([source 1](https://finance.eastmoney.com/a/202611263940665780.html) · [source 2](https://www.digitaling.com/articles/1643879.html))
- **Official connector:** No official MCP server or agent connector found. Community-built servers exist; none is from Bilibili. Checked on 2026-12-15.

## Other apps with the same loop

[Dedao](dedao.md) · [Fanqie Novel](fanqie.md) · [Moji Weather](moji-weather.md) · [Toutiao](toutiao.md) · [Xiachufang](xiachufang.md) · [Ximalaya](ximalaya.md) · [Calm](calm.md) · [Google News](google-news.md) · [Nike Run Club](nike-run-club.md) · [NYT Games](nyt-games.md)
