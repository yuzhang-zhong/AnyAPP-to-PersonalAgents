<img src="../icons/kindle.svg" alt="" width="56" height="56">

# Turn Kindle into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate Kindle. It rebuilds what the app is for:** Turns your Kindle highlights into book notes and a review habit: it sorts each book's highlights into themes, writes the notes, makes a card for every idea worth keeping and brings each card back at spaced intervals.

[简体中文](kindle.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/kindle.html) · Loop: `coach` · Blueprint: `catalog/kindle.json`

![Workflow for Kindle: Intake → Notes → Digest → Cards → Plan → Session → Wrap](../flows/kindle.svg)

## What job does it do for you?

Still have the ideas you highlighted a year after you closed the book.

## What do you say, and what do you get?

- **You say:** Here is My Clippings.txt from my Kindle. Start with Thinking, Fast and Slow and help me actually remember it.
- **You get:** A notes page with 5 themes built from your 64 highlights, 12 cards imported plus deck.tsv for Anki, and five new cards each evening at 21:00. A card you miss comes back the next day; one you know returns after 1, 2, 4, 7, 15 and 30 days.

## What are the steps?

1. **Intake** (`files`) Read `My Clippings.txt` or the saved export and split it into entries: book, author, location, date, text, and whether it is a highlight or the person's own note. Drop exact duplicates and the shorter of two overlapping highlights, and say how many entries each book has.
2. **Notes** For the chosen book, group the highlights into three to six themes and write the notes: each theme in one sentence of your own, then the highlights that carry it with their locations and any note the person wrote. `kit.py page --in notes.md --out notes.html` renders them.
   - **You confirm**: Which highlights become cards?
3. **Digest** `kit.py page --in notes.md --out book.html` turns the themes into a one-page book note the person can keep, with each highlight's location.
4. **Cards** Pick the ideas worth keeping, at most `cards_per_book` from the profile, and write each as a question on the front and a two-sentence answer in your own words on the back, ending with the location and tagged with the book. Save them as `cards.tsv` (front, back, tag), run `app.py card import cards.tsv --max-words 40`, and fix any card it lists as a repeat, missing a side or too long, and `kit.py deck --in cards.tsv --out deck` if the person wants them in Anki.
5. **Plan** `app.py plan` returns the cards due today and the new ones that fit. Put due cards first and mix the books, so two cards from the same book do not follow each other.
6. **Session** Ask one card at a time and wait for the answer in the person's own words. Show the back, say in one line what was missing, then `app.py grade CARD again|hard|good|easy`.
   - **Goes back to Cards**: A card is ambiguous
7. **Wrap** Say how many cards were reviewed, which ideas slipped and how many are due tomorrow, then `app.py log` the session. When highlights from a new book arrive, start again from intake for that book.

## What does it ask you, once?

- Where is your highlights file: My Clippings.txt from the e-reader, or an export you saved or can paste?
- Which book first, and what do you want to keep from it?
- How many new cards a day, and at what time do you review?

## How does it learn what you like?

Each card is graded again, hard, good or easy, and the person can say a card is not worth keeping or an idea is missing.

It tunes: when each card returns, how many new cards a day, how many cards a book gets, which kinds of ideas become cards.

## Which algorithm runs the loop?

**Knowledge tracing**. The same method as Duolingo's half-life regression (Settles and Meeder, 2016) on top of Anki-style spaced review, cut down to one person.

1. Features per card: how often it was right and how often it was missed
2. Half-life h = 2^(θ·x) days
3. Recall now p = 2^(−days since last review / h)
4. Order: weakest first; mastery per tag is the mean of p

It learns from: Every `grade` moves θ one gradient step toward what really happened.

## What does it check before delivering?

- Every card and every line of the notes traces to a highlight or note in the file, with its location.
- The number of entries used for the book equals the number in the file minus the duplicates reported.
- Card answers are in your own words, and nothing in the notes comes from parts of the book the person did not highlight.
- Every card shown in a session was graded.

## What stays in Kindle?

Buying and reading the books, syncing across devices and making the highlights. The agent reads only the highlights file you hand over; it does not sign in to your Amazon account or open the books themselves.

## What does the agent need?

Required: `write`, `files`. Better with: -. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold kindle --out SKILLS_DIR
```

Full blueprint: [`catalog/kindle.json`](../../skills/anyapp-to-personalagents/catalog/kindle.json)

## Why is Kindle in the list?

- **Use:** Amazon does not publish a user figure for Kindle. The only signal found is Similarweb's usage rank for the US Android app: 148th across all categories and 4th in Books & Reference (snapshot of 12 December 2026). ([source](https://www.similarweb.com/app/google/com.amazon.kindle/))
- **Official connector:** No official MCP server or agent connector found. Checked on 2026-12-15.

## Other apps with the same loop

[Baicizhan](baicizhan.md) · [Jiakaobaodian](jiakaobaodian.md) · [Zuoyebang](zuoyebang.md) · [Duolingo](duolingo.md) · [Anki](anki.md)
