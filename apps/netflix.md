<img src="../icons/netflix.svg" alt="" width="56" height="56">

# Turn Netflix into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate Netflix. It rebuilds what the app is for:** Answers "what do we watch tonight": from the viewing history you downloaded, who is on the couch and how long you have, it gives a shortlist of three, each with one honest reason and where it streams as checked that day, and it learns from what you picked.

[简体中文](netflix.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/netflix.html) · Loop: `guide` · Blueprint: `catalog/netflix.json`

![Workflow for Netflix: Tonight → History → Candidates → Write → Check → Deliver → Watched](../flows/netflix.svg)

## What job does it do for you?

Decide what to watch tonight without scrolling for half an hour.

## What do you say, and what do you get?

- **You say:** Here is my Netflix viewing history. Tonight it is me and my partner, we have about 100 minutes, and we want something light.
- **You get:** One message with three picks: a safe one, a stretch, and one short enough if the evening runs late. For example: "Palm Springs (2020, 90 min). You finished both seasons of Russian Doll, and this is the same time-loop idea played as a comedy. The middle sags a little. On Hulu in the US, checked 15 December." Tell it which one you watched and it adjusts next time.

## What are the steps?

1. **Tonight** Take tonight's facts from the message and ask only for what is missing: who is on the couch, how many minutes, what mood. Then take the brief from `app.py plan --ask "TONIGHT IN ONE LINE"`. Titles saved earlier with `app.py queue add "TITLE"` come back in the result as `saved`; weigh them first, and when one is picked, `app.py queue drop ID` takes it off the list.
   - **You confirm**: Mood and time for tonight
2. **History** (`files`) When a new CSV arrives, read it using the columns it actually has. Note what was finished, what was dropped after an episode or two and what was watched twice, and write the pattern in about ten lines to `taste.md` in the state folder.
   - Without `files`: Ask the person to paste the rows of the CSV into the chat, or to name ten titles they finished and three they gave up on, and write `taste.md` from that.
   - **Only when**: A new viewing history arrived
3. **Candidates** (`web`) Draw up six to eight candidates that fit the taste notes, the company and the time, leaving out anything already in the history unless a rewatch was asked for. For each one, open a public page and confirm its runtime, its age rating and where it streams in the person's country today.
   - Without `web`: Choose from what you know, and write on every pick that availability was not checked today, so the person should search the title in their own app before settling on it.
4. **Write** Cut the list to three: one safe pick, one stretch, and one that still fits if the evening runs short. For each give the title, year and runtime, one honest reason tied to something in their history, one honest drawback, and where it streams with today's date.
5. **Check** Confirm that each pick fits the time and suits everyone watching, that no reason gives away the plot, and that every availability line carries today's date or says it was not checked.
   - **Goes back to Candidates**: Not on your services
6. **Deliver** Send the shortlist as one short message and record it with `app.py log UNIT_ID --title "..." --tag company=... --tag mood=...`. When the person says which one they chose and how it went, `app.py rate last STARS --note "..."` and add one line to `taste.md`.
7. **Watched** When they say what they watched, record it with `app.py pick ID` and one word on how it went. That pick moves tomorrow's weights.

## What does it ask you, once?

- Can you download the viewing activity CSV from your Netflix account page and hand it to me? Which profile is it from?
- Who usually watches with you, and is there anything one of them will not watch?
- Which country are you in, and which streaming services do you pay for besides Netflix?
- Subtitles or dubbing? Are older films and foreign-language titles welcome?

## How does it learn what you like?

Which of the three was picked, whether it was finished, a 1-5 rating, and words such as too slow, too dark or more like this.

It tunes: which kinds of titles are offered for which company, how far the stretch pick strays from the usual, the runtime that suits a weeknight, what is never suggested again.

## Which algorithm runs the loop?

**Learning to rank**. The same method as the pairwise learning to rank behind Airbnb and Booking search results, cut down to one person.

1. Filter: an option that breaks a hard limit is left out, with the reason
2. Normalise: each criterion to 0–1, in the direction that is better
3. Score: weighted sum, with what each criterion contributed

It learns from: Every `pick` moves weight toward the criteria on which the chosen option beat the ones ranked above it.

## What does it check before delivering?

- The shortlist has the number of picks asked for, three by default, and none of them is in the viewing history unless a rewatch was requested.
- Each pick's runtime fits the time the person gave; for a series, the reason says how many episodes fit tonight.
- Each reason refers to something in the person's own history or to what they said tonight, and no reason reveals the plot.
- Every availability line names the service, the country and the date it was checked, or says plainly that availability was not checked.
- If children are watching, every pick's age rating was confirmed, or the pick says the rating was not confirmed.

## What stays in Netflix?

Watching itself, the catalog, profiles, downloads and Netflix's own rows of suggestions. The agent never signs in, never plays anything and never adds to your list; it knows only what is in the file you downloaded and what you tell it.

## What does the agent need?

Required: `write`. Better with: `files`, `web`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold netflix --out SKILLS_DIR
```

Full blueprint: [`catalog/netflix.json`](../../skills/anyapp-to-personalagents/catalog/netflix.json)

## Why is Netflix in the list?

- **Use:** Over 325 million paid members as of the fourth quarter of 2025, the last count the company disclosed (reported by Axios on 20 January 2026); Netflix no longer reports the number each quarter. Its third-quarter 2026 shareholder letter, dated 20 October 2026, describes an audience "approaching one billion people". ([source](https://www.axios.com/2026/01/20/netflix-stock-nflx-subscribers-warner-bros))
- **Official connector:** No official MCP server or agent connector found. Netflix has no public API. Checked on 2026-12-15.

## Other apps with the same loop

[Xiaohongshu](xiaohongshu.md) · [Zhihu](zhihu.md)
