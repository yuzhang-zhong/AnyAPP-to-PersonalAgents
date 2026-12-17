<img src="../icons/keep.svg" alt="" width="56" height="56">

# Turn Keep into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate Keep. It rebuilds what the app is for:** Keeps your training log and plans the next week from it: you report each session in a sentence, and every Sunday it reviews the week and sets next week's sessions as cards and calendar events, with the load adjusted to how the last one felt.

[简体中文](keep.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/keep.html) · Loop: `ledger` · Blueprint: `catalog/keep.json`

![Workflow for Keep: Capture → Review → Write → Guidance → Render → Deliver](../flows/keep.svg)

## What job does it do for you?

Keep exercising week after week without having to work out what to do next.

## What do you say, and what do you get?

- **You say:** Be my Keep plan. I want to run 5 km without stopping by March, I can train Tuesday, Thursday and Saturday for 40 minutes, and I have dumbbells at home.
- **You get:** After each session you send one line such as "ran 30 minutes, effort 6". Every Sunday at 20:00 you get a review (this week 95 minutes, up 8 percent, average effort 6.3) and next week's three session cards, already on your calendar.

## What are the steps?

1. **Capture** When the person reports a session, record it as one entry with everything they measured: `app.py add --kind run --value 35 --unit min --also km=5.2 --note "..."`, with the kind they did. Then `app.py add --kind effort --value 6` for how hard it felt. If they mention pain, record it in the note and follow the pain rule in the checks.
   - **Repeats, up to 7 rounds**: until Every session this week is logged
2. **Review** `app.py plan` says whether the weekly review is due and which week it covers: the seven days ending on the review day, so a review run late still covers Monday to Sunday. Run `app.py review` then, or whenever the person asks for a review. It returns minutes and distance per kind, the change from the week before, mean effort and progress against goals.
   - **Goes back to Capture**: Sessions are missing
3. **Write** Write the review from those numbers only: what was done, what changed, one thing that went well. Then plan next week: raise total minutes by at most 10 percent, hold or cut if mean effort was above 8 or sessions were missed, and write each session as a card with warm-up, main set and cool-down. Put the sessions in `sessions.json` (title, start, minutes) and run `app.py progress sessions.json`: it reads last week's minutes, mean effort and missed sessions from the ledger and says whether the plan stays within the limit. If ok is false, shorten or drop sessions and run it again before anything is sent.
4. **Guidance** (`web`) Check the progression and any unfamiliar exercise against a published training reference, and name it in the plan.
   - Without `web`: Keep to common exercises and the 10 percent rule, and say the plan was not checked against a reference this week.
   - **You confirm**: Approve next week's plan
5. **Render** `kit.py page --in week.md --out week.html` for the review and session cards, and `kit.py ics --in sessions.json --out next-week.ics` so the sessions land on the calendar on the days the person can train.
6. **Deliver** Send the page and the calendar file with next week's first session in one line. `app.py log` the review and ask for a 1-5 rating of the plan.

## What does it ask you, once?

- What are you training for, and by when?
- Which days and how many minutes can you really give each week, and what equipment do you have?
- What have you done in the last month? This sets the starting load.
- Any injury, pain or medical advice that limits what you should do?

## How does it learn what you like?

The effort the person reports after each session, sessions done against sessions planned, and a 1-5 rating of each weekly plan.

It tunes: next week's total minutes, how hard each session is, the mix of training kinds, which days sessions fall on.

## Which algorithm runs the loop?

**Anomaly and trend detection**. The same method as the unusual-charge alerts and spending insights of banking and budgeting apps, cut down to one person.

1. Baseline: median and MAD per kind and per merchant
2. Score: robust z = 0.6745 (x − median) / MAD; a fixed amount that changes is a price change
3. Flag: |z| ≥ 3.5 (Iglewicz and Hoaglin)
4. Trend: this week against the exponentially weighted weeks before

It learns from: Every entry moves the baseline.

## What does it check before delivering?

- Every number in the review comes from `app.py review`; nothing is estimated.
- Next week's total minutes are no more than 10 percent above this week's, and lower if effort averaged above 8.
- Every planned session fits the days, minutes and equipment the person gave.
- If the person reported pain, injury, dizziness or chest discomfort, the plan drops the affected work, says this is not medical advice and tells them to see a doctor before continuing.

## What stays in Keep?

Follow-along video classes, GPS tracking and heart-rate data from a band or watch, badges and the community. The agent plans and reviews; it cannot watch your form or measure your run.

## What does the agent need?

Required: `write`. Better with: `web`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold keep --out SKILLS_DIR
```

Full blueprint: [`catalog/keep.json`](../../skills/anyapp-to-personalagents/catalog/keep.json)

## Why is Keep in the list?

- **Use:** 18.6 million average monthly active users in the first half of 2026, down from 22.5 million (company interim results). ([source](https://stock.10jqka.com.cn/20260824/c679229249.shtml))
- **Official connector:** No official MCP server or agent connector found. Checked on 2026-12-15.

## Other apps with the same loop

[Goodreads](goodreads.md) · [Rocket Money](rocket-money.md)
