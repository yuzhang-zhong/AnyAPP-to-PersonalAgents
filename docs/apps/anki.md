<img src="../icons/anki.svg" alt="" width="56" height="56">

# Turn Anki into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate Anki. It rebuilds what the app is for:** Turns any document into a deck you will actually finish: 20 to 40 atomic cards from a chapter or PDF, each checked against the source, with a daily review in chat and an export that Anki imports. If you use Anki, the deck goes there; if you do not, the agent is the reviewer.

[简体中文](anki.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/anki.html) · Loop: `coach` · Blueprint: `catalog/anki.json`

![Workflow for Anki: Outline → Cards → Verify → Session → Export → Wrap](../flows/anki.svg)

## What job does it do for you?

Remember what you studied for months, not days.

## What do you say, and what do you get?

- **You say:** Here is chapter 6 of my statistics textbook as a PDF. The exam is on 18 January. Make me Anki cards I will actually get through.
- **You get:** 31 cards from chapter 6, each with its page number, such as "What does the 95% in a 95% confidence interval describe?" (p. 214). Eight new cards each evening at 20:00 with review in chat, so the whole deck is introduced in four days and missed cards return after 1, 2, 4, 7, 15 and 30 days. Plus ch6-inference.tsv to import into Anki and a printable sheet.

## What are the steps?

1. **Outline** (`files`) Read the document and list the 20 to 40 facts, definitions, steps and distinctions worth remembering for the person's purpose, each with its page or section. Show the list and let them strike out what they already know.
   - Without `files`: Ask the person to paste the text one section at a time, and record section headings in place of page numbers.
   - **You confirm**: Is this the right scope for the deck?
2. **Cards** Write one card per item: a front that has exactly one answer, a back of 25 words or fewer (about 40 Chinese characters), and any list longer than three items split into separate cards. Save them as `new-cards.json`, a list of objects with front, back, tag (the deck name) and source (title, section and page), and run `app.py card import new-cards.json --max-words 25`, which lists repeats, rows missing a side and backs that run long; shorten or split those before the session; add a single card later with `app.py card add --front "..." --back "..." --tag DECK --source "title p.12"`.
3. **Verify** Reread every card beside the passage it came from. Fix or delete any card whose answer the source does not state, whose question could be answered two ways, or which repeats another card.
   - **Goes back to Cards**: A card does not match the source
4. **Session** `app.py plan` returns the cards due today and the new ones that fit. Show one front at a time, wait for the answer, show the back and record `app.py grade CARD_ID again|hard|good|easy`; a card missed twice is reworded or split before it comes back.
   - **Repeats, up to 4 rounds**: until No card is due or the time is up
5. **Export** For people who use Anki, copy this deck's cards (those with its tag) from `cards.json` in the state folder into `NAME.json` and run `kit.py deck --in NAME.json --out NAME`, which writes NAME.tsv for Anki's File > Import and NAME.html to print. After the import, ask whether reviews move to Anki or stay in chat, so that no card is reviewed in two places.
   - **Only when**: The person uses Anki
6. **Wrap** Say how many cards were reviewed, which were missed, how many are due tomorrow and how many of the deck have not been introduced yet. `app.py log` the session with `--tag deck=NAME`.

## What does it ask you, once?

- Which document or chapter, and what do you need it for: an exam, your job, or plain interest?
- Is there a date by which you need to know it?
- Do you already use Anki? If you do I will export the deck for you to import; if not I will run the reviews here.
- How many minutes a day can you give, and at what time?

## How does it learn what you like?

Each card is graded again, hard, good or easy, and the person can also say a card is confusing, too easy or not worth keeping.

It tunes: when each card returns, how many new cards a day, which cards are reworded, split or retired, session length.

## Which algorithm runs the loop?

**Knowledge tracing**. The same method as Duolingo's half-life regression (Settles and Meeder, 2016) on top of Anki-style spaced review, cut down to one person.

1. Features per card: how often it was right and how often it was missed
2. Half-life h = 2^(θ·x) days
3. Recall now p = 2^(−days since last review / h)
4. Order: weakest first; mastery per tag is the mean of p

It learns from: Every `grade` moves θ one gradient step toward what really happened.

## What does it check before delivering?

- A deck made from one chapter has between 20 and 40 cards, unless the person asked for a different number.
- Every card records the page or section it came from, and its answer is stated in that passage.
- Each card tests one fact: the front has one correct answer and the back is 25 words or fewer (about 40 Chinese characters).
- Every card shown in a session was graded with `app.py grade`.
- The exported .tsv has as many rows as the deck has cards.

## What stays in Anki?

Anki's own scheduler, sync between devices, add-ons, image and audio cards, and shared decks. The agent writes and checks the cards and can run plain text reviews; it never opens your Anki collection or your AnkiWeb account.

## What does the agent need?

Required: `write`. Better with: `files`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold anki --out SKILLS_DIR
```

Full blueprint: [`catalog/anki.json`](../../skills/anyapp-to-personalagents/catalog/anki.json)

## Why is Anki in the list?

- **Use:** AnkiDroid reports about 4.0 million unique users and 4.48 million devices on Google Play at the end of 2025, up about 0.8 million during the year (AnkiDroid's 2025 summary on the Anki forum). No figure was found for desktop Anki or AnkiMobile. ([source](https://forums.ankiweb.net/t/ankidroid-2025-wrapped/68014))
- **Official connector:** No official MCP server or agent connector found. Anki is open source and has no vendor connector. Community MCP servers built on the AnkiConnect add-on are known to exist; none is official, and they were not re-checked. Checked on 2026-12-15.

## Other apps with the same loop

[Baicizhan](baicizhan.md) · [Jiakaobaodian](jiakaobaodian.md) · [Zuoyebang](zuoyebang.md) · [Duolingo](duolingo.md) · [Kindle](kindle.md)
