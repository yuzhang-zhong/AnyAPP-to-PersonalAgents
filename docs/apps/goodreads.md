<img src="../icons/goodreads.svg" alt="" width="56" height="56">

# Turn Goodreads into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate Goodreads. It rebuilds what the app is for:** Keeps your reading log: books come in from your Goodreads library export or from a line you send when you finish one, and each month it writes a review of books and pages, what you rated high and why, and the next three books with a reason for each; once a year it makes a year-in-books page.

[简体中文](goodreads.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/goodreads.html) · Loop: `ledger` · Blueprint: `catalog/goodreads.json`

![Workflow for Goodreads: Capture → Record → Review → Write → Next → Deliver](../flows/goodreads.svg)

## What job does it do for you?

Know what you have read, what it gave you and what to read next.

## What do you say, and what do you get?

- **You say:** Here's my Goodreads export. Be my reading log: tell me how November went and what I should read next.
- **You get:** reading-review.html: 3 books and 1,040 pages in the last 30 days against a goal of 2, up from 2 books in the 30 days before; two rated 5 stars, both for the reason you wrote yourself ("ideas I could use at work"); and three books from your to-read shelf with one reason each. In January you also get a year-in-books page.

## What are the steps?

1. **Capture** (`files`) Read the header row of the CSV, then each row: title, author, the person's rating, number of pages, date read, shelf and review. Keep the books on the read shelf that have a date read, and set the to-read shelf aside for the `next` stage.
   - Without `files`: Ask the person to list the books they finished: title, author, date finished, stars from 1 to 5 and one line on why.
2. **Record** For each finished book not yet in the ledger (`app.py export` lists the entries), add entries dated the day it was finished: `app.py add --kind book --value 1 --at DATE --note "Title | Author"`, `app.py add --kind pages --value 320 --unit pages --at DATE --note "Title"` and, if it was rated, `app.py add --kind rating --value 5 --at DATE --note "Title: why"`. A book with no date read goes on a list for the person to date; never guess one.
   - **Only when**: A new export or a finished book arrived
3. **Review** `app.py plan` says whether the monthly review is due. If it is, `app.py review --period month` returns books and pages for the calendar month (the whole previous month when run in its first week), the mean rating, the change from the month before and progress against the goal. `--period year` gives the year so far.
4. **Write** Write the review from those numbers only: books and pages, each book rated 4 or 5 with the person's own reason, and what the high ratings have in common. For a year in books, total the year's entries from `app.py export` and add the longest book, the five highest rated and the month with the most pages.
   - **Goes back to Review**: A number does not match the log
5. **Next** (`web`) Choose the next three books, from the to-read shelf first, and give each one reason tied to a book the person rated high. Confirm each title, author and page count, and that it is not already in the log.
   - Without `web`: Choose only from the to-read shelf and from books you are sure exist, and say that the details were not checked.
   - **You confirm**: Pick from the next-book shortlist
6. **Deliver** `kit.py page --in review.md --out reading-review.html` renders the review, with the next three books as a checklist. Send it with the month summed up in one line, `app.py log` it, and ask for a 1-5 rating of the picks.

## What does it ask you, once?

- Can you export your library (My Books, Import and export, Export Library) and hand over the CSV, or will you report each book as you finish it?
- How many books a month are you aiming for, if any?
- When you give a book 4 or 5 stars, what usually earned it: the ideas, the writing, the story?
- Which books are you already thinking of reading next?

## How does it learn what you like?

A 1-5 rating of each review's picks, which of the three books the person reads next, and the stars they give it afterwards.

It tunes: which genres and authors the picks lean toward, how long the picked books are, how much of the review is numbers and how much is reflection, the monthly goal.

## Which algorithm runs the loop?

**Anomaly and trend detection**. The same method as the unusual-charge alerts and spending insights of banking and budgeting apps, cut down to one person.

1. Baseline: median and MAD per kind and per merchant
2. Score: robust z = 0.6745 (x − median) / MAD; a fixed amount that changes is a price change
3. Flag: |z| ≥ 3.5 (Iglewicz and Hoaglin)
4. Trend: this week against the exponentially weighted weeks before

It learns from: Every entry moves the baseline.

## What does it check before delivering?

- Every number in the review comes from `app.py review` or from the entries in `app.py export`; nothing is estimated.
- Each finished book is in the ledger exactly once, dated from the file or by the person.
- Every reason given for a high rating is the person's own, from their review text or what they said.
- Each of the next three books is real, is not already in the log, and has a reason that names a book the person rated high.
- Nothing was posted, rated or shelved on Goodreads on the person's behalf.

## What stays in Goodreads?

Friends' updates, community reviews and ratings, groups, the yearly Reading Challenge and the book database. The agent keeps a private log from your export; it never signs in, posts a review or changes a shelf for you.

## What does the agent need?

Required: `write`. Better with: `files`, `web`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold goodreads --out SKILLS_DIR
```

Full blueprint: [`catalog/goodreads.json`](../../skills/anyapp-to-personalagents/catalog/goodreads.json)

## Why is Goodreads in the list?

- **Use:** More than 150 million members as of September 2023, as cited on Wikipedia; no newer official figure was found. ([source](https://www.wikiwand.com/en/articles/GoodReads))
- **Official connector:** No official MCP server or agent connector found. Goodreads stopped issuing public API keys in December 2020, so the library CSV export is how a person's data comes out. Checked on 2026-12-15.

## Other apps with the same loop

[Keep](keep.md) · [Rocket Money](rocket-money.md)
