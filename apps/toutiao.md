<img src="../icons/toutiao.svg" alt="" width="56" height="56">

# Turn Toutiao into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate Toutiao. It rebuilds what the app is for:** Edits a morning paper for one reader: six to eight stories on your beats, each with what happened, why it matters to you and where it came from, and a plain note on what could not be confirmed.

[简体中文](toutiao.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/toutiao.html) · Loop: `feed` · Blueprint: `catalog/toutiao.json`

![Workflow for Toutiao: Plan → Gather → Trending → Select → Write → Check → Deliver](../flows/toutiao.svg)

## What job does it do for you?

Know what happened today in the things I follow, in a few minutes.

## What do you say, and what do you get?

- **You say:** Replace my Toutiao habit with one morning paper: new-energy vehicles, Shenzhen property policy and the Premier League, seven stories at most, at 7.
- **You get:** At 07:00 a page with seven stories, each with a factual headline, what happened, why it matters to someone who sells auto parts, and sources with times. The last section lists two reports it could not confirm.

## What are the steps?

1. **Plan** Take the brief from `app.py plan`: today's beats, the number of stories, and titles from recent editions to avoid repeating.
2. **Gather** (`web`) Search each beat for what changed in the last 24 hours. For each candidate story, open the original report and note the time, the outlet and any second source that confirms it.
   - Without `web`: Say plainly that no fresh news is possible without web access, and deliver a background explainer on one followed beat instead, marked as not news.
3. **Trending** (`web`) Search what is widely reported today outside the beats: the three to five biggest stories of the day in the person's country and field. Keep one only if it changes something for this reader.
   - Without `web`: Work from what the person gave you and say in the delivery that nothing was checked online.
4. **Select** Keep the stories that change something for this reader. Drop duplicates, reposts without a source and anything older than a day unless it is a real update to a running story.
   - **You confirm**: Approve today's lineup
5. **Write** For each story write a headline that states the fact, two or three sentences on what happened, one sentence on why it matters to this person, and the sources with times. End the paper with a short list of what could not be confirmed. Put the stories in `stories.json` (`headline`, `what`, `why`, `sources` with `outlet`, `time` and `url`, `update` for a running story, and an `unconfirmed` list), save the recent titles from the brief one a line in `recent.txt`, and run `kit.py paper --in stories.json --now NOW --max N --recent recent.txt --need-unconfirmed --out paper.md`. It marks single-source stories, writes `paper.md`, and lists as problems a story with no source or no report time, a report older than 24 hours that is not an update, the same report used twice, a repeat of a recent title and too many stories; fix each one and run it again.
6. **Check** Reread every number, name and date against the source page. Reword any headline that promises more than the story says, starting with the ones `kit.py paper` lists under `review_headlines`.
   - **Goes back to Gather**: A story is older than a day
   - **Goes back to Select**: Two stories are the same event
7. **Deliver** `kit.py page --in paper.md --out paper.html`, send it with the top story in one line, and `app.py log` with `--tag beat=...` for the lead story. Ask which story was most useful and for a 1-5 rating.

## What does it ask you, once?

- Which beats should the paper cover? Name three to six: an industry, a company, a city, a policy area, a sport.
- What do you do, and what decisions does news feed into? This decides the "why it matters" line.
- What time should it arrive, and how many stories at most?
- Any outlets you trust most, and anything you never want to see?

## How does it learn what you like?

A 1-5 rating per edition, which story the person found most useful, and words such as too many or less of this.

It tunes: which beats get more stories, how many stories per edition, how much background each story carries, which outlets are preferred.

## Which algorithm runs the loop?

**Recommender**. The same method as the recall, ranking and re-ranking pipeline behind the YouTube, TikTok and Toutiao feeds, cut down to one person.

1. Recall: queued requests, series in progress, interests and any candidates passed in
2. Score: affinity × freshness × length fit × series boost
3. Explore: Thompson sampling on each topic's Beta posterior, so untried topics still get turns
4. Re-rank: maximal marginal relevance, so one topic does not fill the whole day

It learns from: Stars per unit, notes such as "too long", and every `pick`.

## What does it check before delivering?

- Every story names its source and the time of the report, and the report is from the last 24 hours or is marked as an update.
- A story resting on a single source says so.
- No headline uses a question, a superlative or a cliffhanger that the story does not support.
- The paper has no more stories than the brief allows, and none repeats a recent edition without new facts.

## What stays in Toutiao?

The endless feed, short videos, comments, the creators you follow and breaking alerts by the minute. The paper comes once a day and ends.

## What does the agent need?

Required: `write`. Better with: `web`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold toutiao --out SKILLS_DIR
```

Full blueprint: [`catalog/toutiao.json`](../../skills/anyapp-to-personalagents/catalog/toutiao.json)

## Why is Toutiao in the list?

- **Use:** No current figure is published. QuestMobile coverage from autumn 2026 ranks it among Douyin Group's apps without giving a number. (source: not disclosed)
- **Official connector:** No official MCP server or agent connector found. Checked on 2026-12-15.

## Other apps with the same loop

[Bilibili](bilibili.md) · [Dedao](dedao.md) · [Fanqie Novel](fanqie.md) · [Moji Weather](moji-weather.md) · [Xiachufang](xiachufang.md) · [Ximalaya](ximalaya.md) · [Calm](calm.md) · [Google News](google-news.md) · [Nike Run Club](nike-run-club.md) · [NYT Games](nyt-games.md)
