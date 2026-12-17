<img src="../icons/google-news.svg" alt="" width="56" height="56">

# Turn Google News into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate Google News. It rebuilds what the app is for:** Follows one story at a time for you: each story you track gets a running dossier with what changed since last time, a timeline, who said what with links, and what to watch next, and it stays silent when nothing changed.

[简体中文](google-news.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/google-news.html) · Loop: `feed` · Blueprint: `catalog/google-news.json`

![Workflow for Google News: Plan → Gather → Compare → Alert → Write → Check → Deliver](../flows/google-news.svg)

## What job does it do for you?

Keep up with a developing story without rereading the same news every day.

## What do you say, and what do you get?

- **You say:** Follow two things for me: the planning appeal over the riverside stadium in my city, and the dock workers' strike at our port. Only tell me when something actually changes.
- **You get:** Two dossiers, checked every morning at 07:30. On most days you hear nothing. On the day a hearing date is set you get a 150-word update: what changed since 9 December, three new timeline entries with links, what the developer and the residents' group each said, and the two dates to watch next.

## What are the steps?

1. **Plan** Each tracked story is an interest, added with `app.py interest "NAME" 1`. Run `app.py plan --n N`, with N the number of tracked stories, to get the unit ids, then open every story's file under `dossiers/` in the state folder and note its last check date and watch list; check each story once, even if the briefs name one twice.
   - **You confirm**: Which stories to follow
2. **Gather** (`web`) For each story, search for what has been reported since the last check and open the original reports and primary documents. Note each new fact or statement with its date, who said it, the outlet and the link.
   - Without `web`: Send one line saying that no fresh check was possible today and that each dossier stands as of its last check date. Never report "nothing changed" without having checked.
   - **Repeats, up to 3 rounds**: until Every story has two independent outlets
3. **Compare** Decide what is actually new against the dossier: a new fact, a statement by a named party, a date set or moved, or a correction of something reported earlier. If nothing is, add a dated "checked, no change" line to the dossier and stop for that story without sending anything.
4. **Alert** Before the full dossier, send one short message: the change in one sentence, the source and what it means for the person today. Then carry on.
   - **Only when**: A change affects the person today
5. **Write** Update the dossier: "What changed since DATE" at the top in five sentences or fewer, new timeline entries with dates and links, who said what with links, and what to watch next with the dates that are known. Record a correction beside the line it corrects instead of overwriting it.
6. **Check** Reread every new line against the page it links to: names, numbers, dates, and quotes word for word. Attribute any claim that is disputed or rests on a single source, and remove any link you did not open.
   - **Goes back to Gather**: Only one source
7. **Deliver** `kit.py page --in dossier.md --out dossier.html`, then send the what-changed lines together with the page. `app.py log UNIT_ID --title "..." --topic "NAME" --tag story=...`, and ask for a 1-5 rating and whether to keep following; `app.py interest "NAME" -1` ends a story.

## What does it ask you, once?

- Which stories do you want followed? Name each one as an event or a question, such as a court case, a bill or a merger, not as a broad subject.
- Why does each one matter to you? This decides which changes are worth a message.
- Which outlets do you trust, and are there any you do not want used?
- When should updates arrive, and in which language?

## How does it learn what you like?

A 1-5 rating per update, plus words such as not worth a message, too long, or stop following this.

It tunes: how large a change must be to earn a message, update length, which stories stay on the list, which outlets are consulted first.

## Which algorithm runs the loop?

**Recommender**. The same method as the recall, ranking and re-ranking pipeline behind the YouTube, TikTok and Toutiao feeds, cut down to one person.

1. Recall: queued requests, series in progress, interests and any candidates passed in
2. Score: affinity × freshness × length fit × series boost
3. Explore: Thompson sampling on each topic's Beta posterior, so untried topics still get turns
4. Re-rank: maximal marginal relevance, so one topic does not fill the whole day

It learns from: Stars per unit, notes such as "too long", and every `pick`.

## What does it check before delivering?

- Every line under "what changed" is new since the last check date written in the dossier.
- Every timeline entry and every statement has a date and a link to a page that was opened.
- Quotes are word for word from the linked source; disputed or single-source claims are attributed, not stated as fact.
- If nothing changed, nothing was sent, and the dossier has a dated "checked, no change" line.
- If no web check was possible, the message says so and claims neither a change nor "no change".
- The dossier is written in the agent's own words; apart from short attributed quotes it copies no article text.

## What stays in Google News?

The front page of everything, local news and weather, Full Coverage across publishers, and the articles themselves. The agent links to the reporting; it never reproduces an article or goes around a paywall, and for news breaking in the next few minutes the app is faster.

## What does the agent need?

Required: `write`. Better with: `web`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold google-news --out SKILLS_DIR
```

Full blueprint: [`catalog/google-news.json`](../../skills/anyapp-to-personalagents/catalog/google-news.json)

## Why is Google News in the list?

- **Use:** No current user figure is published or was found. (source: not disclosed)
- **Official connector:** No official MCP server or agent connector found. Google's own MCP server list (docs.cloud.google.com/mcp/supported-products, updated 2026-12-11) has no News server. Checked on 2026-12-15.

## Other apps with the same loop

[Bilibili](bilibili.md) · [Dedao](dedao.md) · [Fanqie Novel](fanqie.md) · [Moji Weather](moji-weather.md) · [Toutiao](toutiao.md) · [Xiachufang](xiachufang.md) · [Ximalaya](ximalaya.md) · [Calm](calm.md) · [Nike Run Club](nike-run-club.md) · [NYT Games](nyt-games.md)
