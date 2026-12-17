<img src="../icons/rocket-money.svg" alt="" width="56" height="56">

# Turn Rocket Money into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate Rocket Money. It rebuilds what the app is for:** Reads the bank or card CSV you export, finds every recurring charge, lists your subscriptions with the next charge date and the yearly cost, and writes a monthly review of spending against your goals.

[简体中文](rocket-money.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/rocket-money.html) · Loop: `ledger` · Blueprint: `catalog/rocket-money.json`

![Workflow for Rocket Money: Capture → Recurring → Review → Write → Cancel notes → Deliver](../flows/rocket-money.svg)

## What job does it do for you?

Know where the money goes each month and stop paying for things you forgot about.

## What do you say, and what do you get?

- **You say:** Here's my Chase card CSV for the last six months. What am I subscribed to, and what should I cancel?
- **You get:** A table of 14 recurring charges that come to 2,316 dollars a year, with next charge dates as calendar events, three you have not used since August marked, and a draft cancellation note for each of the three.

## What are the steps?

1. **Capture** (`files`) Read the CSV's header and first rows, then `app.py import FILE.csv --unit USD --skip "TRANSFER_WORDS" --dry-run` (name a column with `--at-column`, `--value-column`, `--kind-column` or `--note-column` when the header is not recognised, and add `--negate` if spending is written as negative). Check the `skipped` rows are transfers between the person's own accounts, then run it again without `--dry-run`. Rows already in the ledger are left out by themselves, and every row it could not read is listed under `unreadable`.
2. **Recurring** `app.py recurring --out subscriptions.csv` finds charges from the same merchant at a steady interval and a similar amount, with the amount, the interval, the next expected date, the cost per year, any price change and whether a charge is overdue. Open the entries behind each row before you trust it, and look through the entries for a new or yearly subscription charged fewer than three times, which it cannot see; add those to the file by hand and say which they are.
3. **Review** When `app.py plan` says a review is due, `app.py review --period month` returns totals by category, the change from last month and progress against goals.
   - **Goes back to Recurring**: A merchant has no label
4. **Write** Write the review from those numbers only: three things that changed, the subscriptions table sorted by yearly cost, and one thing worth doing. `kit.py page` renders it and `kit.py ics` adds the next charge dates as calendar events.
5. **Cancel notes** (`web`) For each subscription the person wants gone, look up how that merchant takes cancellations and draft the note or list the steps. Do not send anything.
   - Without `web`: Draft a plain cancellation note with the charge date and amount, and say that the merchant's own cancellation steps could not be checked.
   - **Asks you first, every time**: You cancel; I only draft the steps
   - **Only when**: The person marked a subscription to cancel
6. **Deliver** Send the review and the drafts, say which rows could not be categorised, then `app.py log` and ask for a 1-5 rating.

## What does it ask you, once?

- Which accounts will you export, and can you get them as CSV?
- Which categories do you want to watch, and is there a monthly limit for any of them?
- Which subscriptions do you already know you want to keep?

## How does it learn what you like?

The person corrects a category, marks a subscription as keep or cancel, or rates the review.

It tunes: which category each merchant belongs to, the monthly limits, which subscriptions are flagged, how long the review is.

## Which algorithm runs the loop?

**Anomaly and trend detection**. The same method as the unusual-charge alerts and spending insights of banking and budgeting apps, cut down to one person.

1. Baseline: median and MAD per kind and per merchant
2. Score: robust z = 0.6745 (x − median) / MAD; a fixed amount that changes is a price change
3. Flag: |z| ≥ 3.5 (Iglewicz and Hoaglin)
4. Trend: this week against the exponentially weighted weeks before

It learns from: Every entry moves the baseline.

## What does it check before delivering?

- The sum of the entries added equals the sum of the CSV rows read, minus the rows skipped and listed.
- Every subscription in the table is backed by at least two charges in the data, with their dates shown.
- Every number in the review comes from `app.py review` or the subscriptions table; none is estimated.
- Nothing was sent, cancelled or paid; the drafts are marked as drafts.

## What stays in Rocket Money?

Linking bank accounts, live balances, bill negotiation and cancelling on your behalf. The agent never asks for a bank login and never moves money; it reads the file you export.

## What does the agent need?

Required: `write`, `files`. Better with: `web`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold rocket-money --out SKILLS_DIR
```

Full blueprint: [`catalog/rocket-money.json`](../../skills/anyapp-to-personalagents/catalog/rocket-money.json)

## Why is Rocket Money in the list?

- **Use:** More than 10 million members and over 2.5 billion dollars saved for them (company About page, undated, read December 2026). ([source](https://rocketmoney.com/about))
- **Official connector:** No official MCP server or agent connector found. The company describes an assistant inside the app; that is part of the app, not a connector. Checked on 2026-12-15.

## Other apps with the same loop

[Keep](keep.md) · [Goodreads](goodreads.md)
