<img src="../icons/duolingo.svg" alt="" width="56" height="56">

# Turn Duolingo into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate Duolingo. It rebuilds what the app is for:** Builds a language course out of your own life: ten-minute sessions drawn from the trip, job or show you actually care about, with spaced review of every word you missed.

[简体中文](duolingo.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/duolingo.html) · Loop: `coach` · Blueprint: `catalog/duolingo.json`

![Workflow for Duolingo: Intake → Verify → Plan → Session → Speak → Wrap](../flows/duolingo.svg)

## What job does it do for you?

Keep a language moving forward in a few minutes a day.

## What do you say, and what do you get?

- **You say:** Make me a Duolingo for my Osaka trip in March. I know hiragana and about 50 words.
- **You get:** A ten-minute session each morning built from your itinerary: ordering at the izakaya you booked, asking for the Nankai line platform. Missed words return after 1, 2, 4, 7, 15 and 30 days.

## What are the steps?

1. **Intake** From the person's goal and material, pick the 8 or so words or patterns they will need first: `new_per_day` in the profile sets how many are introduced a day, and anything beyond it waits for the following days. Add each with `app.py card add --front PROMPT --back ANSWER --example "..."`: the prompt in their language, the answer in the target language, one example sentence from their own material. Add `--unverified` to any card you could not check in the next stage.
2. **Verify** (`web`) Confirm spelling, gender, tone marks and register of new cards against a dictionary or grammar reference.
   - Without `web`: Keep to common, high-frequency language you are sure of, and mark any card you could not confirm so the person can check it.
   - **You confirm**: Are the trip details and phrases right?
3. **Plan** `app.py plan` returns the cards due today and the new ones that fit. Order them: due cards first, then new, ending on an easy one.
4. **Session** One item at a time, mix four exercise types: translate, fill the gap, put the words in order, answer a short question in the target language. Wait for each answer. Correct in one line, then `app.py grade CARD again|hard|good|easy`.
   - **Repeats, up to 3 rounds**: until Three right in a row
   - **Goes back to Plan**: A phrase missed twice
5. **Speak** (`tts`) For three items, play the sentence with `kit.py tts` and ask the person to repeat or to answer aloud in writing what they heard.
   - Without `tts`: Give a plain pronunciation guide in text and skip the listening items.
   - **Only when**: A voice engine is installed
6. **Wrap** Say what was learned, what was missed and how many cards are due tomorrow. `app.py log` the session. Once a week, add a short dialogue set in the person's real situation.

## What does it ask you, once?

- Which language, and what will you use it for in the next three months?
- What can you already do in it? Say a sentence if you can.
- How many minutes a day, and at what time?

## How does it learn what you like?

Each answer is graded again, hard, good or easy, and the person can say too easy or too hard.

It tunes: when each card returns, how many new cards a day, session length, which exercise types appear more.

## Which algorithm runs the loop?

**Knowledge tracing**. The same method as Duolingo's half-life regression (Settles and Meeder, 2016) on top of Anki-style spaced review, cut down to one person.

1. Features per card: how often it was right and how often it was missed
2. Half-life h = 2^(θ·x) days
3. Recall now p = 2^(−days since last review / h)
4. Order: weakest first; mastery per tag is the mean of p

It learns from: Every `grade` moves θ one gradient step toward what really happened.

## What does it check before delivering?

- Every new word or pattern comes from the person's goal or material, not from a generic list.
- Answers on new cards were confirmed against a reference, or the card is marked unconfirmed.
- Every item in the session was graded.

## What stays in Duolingo?

Leagues, friends, the streak you already have and the full graded course. This is a second course about your own life, not a replacement for theirs.

## What does the agent need?

Required: `write`. Better with: `web`, `tts`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold duolingo --out SKILLS_DIR
```

Full blueprint: [`catalog/duolingo.json`](../../skills/anyapp-to-personalagents/catalog/duolingo.json)

## Why is Duolingo in the list?

- **Use:** 153.1 million monthly and 64.9 million daily active users in the quarter ended 30 September 2026 (company filing). ([source](https://www.sec.gov/Archives/edgar/data/0001562088/000162828026069474/q3fy26duolingo9-30x26share.htm))
- **Official connector:** No official MCP server or agent connector found. Checked on 2026-12-15.

## Other apps with the same loop

[Baicizhan](baicizhan.md) · [Jiakaobaodian](jiakaobaodian.md) · [Zuoyebang](zuoyebang.md) · [Kindle](kindle.md) · [Anki](anki.md)
