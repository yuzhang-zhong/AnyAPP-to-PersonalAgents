<img src="../icons/ximalaya.svg" alt="" width="56" height="56">

# Turn Ximalaya into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate Ximalaya. It rebuilds what the app is for:** Runs a private podcast station: each morning it researches, writes and voices new episodes on the subjects you follow, as series that build on each other.

[简体中文](ximalaya.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/ximalaya.html) · Loop: `feed` · Blueprint: `catalog/ximalaya.json`

![Workflow for Ximalaya: Plan → Research → Write → Check → Notes → Voice → Deliver](../flows/ximalaya.svg)

## What job does it do for you?

Fill commutes and chores with audio that teaches something, without choosing what to play.

## What do you say, and what do you get?

- **You say:** Turn Ximalaya into my own station: 20 minutes every morning on behavioral economics and how chips are made.
- **You get:** Two 10-minute episodes at 07:00: "Loss aversion, episode 3: the endowment effect" and "Chips, episode 1: from sand to wafer", each with show notes and sources, in a feed your podcast app follows.

## What are the steps?

1. **Plan** Take the brief from `app.py plan`. Every topic runs as a series. When a brief has no `series`, or `series.finished` is true, first write an outline of four to eight episodes that build on each other (episode 1 lays the map, each later one goes a layer deeper) and store it: `app.py series set "TOPIC" --title "SERIES TITLE" --episode "..." --episode "..."`; `app.py plan --show` then shows the brief with its place. Make the episode named in `series.this`; `so_far` lists what earlier episodes covered and `series.next` what to leave for the next one. Write a one-line promise for the episode.
   - **You confirm**: Approve the series outline
2. **Research** (`web`) Find three or more independent sources for the episode. Note every fact with its source. Prefer primary sources over summaries.
   - Without `web`: Work from what you know and from files the person gave. Open the episode by saying it was made without fresh research, and keep to settled knowledge.
3. **Write** Write a script for the ear: short sentences, one idea at a time, a concrete example every two minutes, a recap at the end and a hook for the next episode. About 150 English words or 260 Chinese characters per minute.
4. **Check** Read the script against the notes. Cut any claim without a source, any sentence that needs a screen to follow, and anything already said in an earlier episode.
   - **Goes back to Research**: A claim has no source
   - **Goes back to Write**: A line only works on a screen
5. **Notes** `kit.py page --in notes.md --out notes.html --audio episode.mp3` makes the show notes: the episode's promise, the sources with links and the one idea to remember. Keep the audio beside the page.
6. **Voice** (`tts`) `kit.py tts --in script.md --out episode.mp3`. Every line is read exactly as written. For two hosts, start every line with `A:` or `B:`. `[pause 2]` on its own line is a silence. Then `kit.py page --audio episode.mp3` for show notes with sources (keep the audio beside the page), and `kit.py feed --base-url ...` once the folder is served somewhere, so a podcast app can subscribe.
   - Without `tts`: Deliver the script as a read-aloud page (`kit.py page`) and say that no voice engine is installed. `pip install edge-tts` adds one.
7. **Deliver** Send the audio, the title, one line on why this episode today, and the show notes. `app.py log` it. Ask for a 1-5 rating and one word on length or depth.

## What does it ask you, once?

- Which subjects should the station cover? Name three to eight, general or professional.
- When do you listen, and for how long in total?
- One host explaining, or two hosts talking it through?
- Mandarin, English, or both?

## How does it learn what you like?

A 1-5 rating per episode, plus words such as too long, too shallow or more of this.

It tunes: which subjects come up more often, episode length, depth, which series continue.

## Which algorithm runs the loop?

**Recommender**. The same method as the recall, ranking and re-ranking pipeline behind the YouTube, TikTok and Toutiao feeds, cut down to one person.

1. Recall: queued requests, series in progress, interests and any candidates passed in
2. Score: affinity × freshness × length fit × series boost
3. Explore: Thompson sampling on each topic's Beta posterior, so untried topics still get turns
4. Re-rank: maximal marginal relevance, so one topic does not fill the whole day

It learns from: Stars per unit, notes such as "too long", and every `pick`.

## What does it check before delivering?

- Every factual claim traces to a noted source, and the show notes list them.
- The script runs within 15 percent of the length in the brief.
- It teaches something that no earlier episode in the series covered.
- The audio file exists, plays, and matches the script.

## What stays in Ximalaya?

Audiobooks, licensed shows and the hosts you already follow. The station makes new episodes; it never copies or re-voices theirs.

## What does the agent need?

Required: `write`. Better with: `web`, `tts`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold ximalaya --out SKILLS_DIR
```

Full blueprint: [`catalog/ximalaya.json`](../../skills/anyapp-to-personalagents/catalog/ximalaya.json)

## Why is Ximalaya in the list?

- **Use:** No current monthly figure is published. A 2026 press article cites 303 million monthly users at its peak, undated. Tencent Music completed its purchase of the company in May 2026. ([source](https://www.tmtpost.com/7990904.html))
- **Official connector:** No official MCP server or agent connector found. Checked on 2026-12-15.

## Other apps with the same loop

[Bilibili](bilibili.md) · [Dedao](dedao.md) · [Fanqie Novel](fanqie.md) · [Moji Weather](moji-weather.md) · [Toutiao](toutiao.md) · [Xiachufang](xiachufang.md) · [Calm](calm.md) · [Google News](google-news.md) · [Nike Run Club](nike-run-club.md) · [NYT Games](nyt-games.md)
