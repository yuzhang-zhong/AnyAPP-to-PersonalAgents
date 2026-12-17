<img src="../icons/jiakaobaodian.svg" alt="" width="56" height="56">

# Turn Jiakaobaodian into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate Jiakaobaodian. It rebuilds what the app is for:** Drills you for a multiple-choice exam from the official syllabus or your own question bank: a mock set every day, each miss kept as a card with the rule behind it and brought back on a spaced schedule, and a readiness estimate before the exam date.

[简体中文](jiakaobaodian.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/jiakaobaodian.html) · Loop: `coach` · Blueprint: `catalog/jiakaobaodian.json`

![Workflow for Jiakaobaodian: Syllabus → Intake → Plan → Mock → File → Wrap](../flows/jiakaobaodian.svg)

## What job does it do for you?

Pass a multiple-choice exam on the first try by drilling until the weak spots are gone.

## What do you say, and what do you get?

- **You say:** My driving theory test, part one for a C1 licence, is on 20 January: 100 questions, 45 minutes, 90 to pass. Drill me with 20 questions every evening at eight, written from the official rules, not from Jiakaobaodian's bank.
- **You get:** Every evening at 20:00 a set of 20 questions, with yesterday's misses first. Tonight: 17 of 20, three new cards on right of way at junctions, each quoting the article it rests on, due back after 1, 2, 4, 7, 15 and 30 days. Then one line: "Last five sets average 86 against a pass mark of 90, 36 days left, weakest section is signals."

## What are the steps?

1. **Syllabus** (`web`) Find the current official syllabus and the rule text behind it. Outline the sections with the share of the exam each carries, and note the article or section number of every rule you will cite.
   - Without `web`: Work from the person's bank and any syllabus text they paste. Mark every rule you could not confirm as unconfirmed, and say the set was built without checking the current rules.
   - **You confirm**: Right licence type and region?
2. **Intake** (`files`) Read the person's question bank and bring every item to one shape: question, options, correct answer, syllabus section. If they offer screenshots or an export of an app's question bank, decline it and write questions from the syllabus instead.
   - Without `files`: Ask the person to paste the questions into the chat, twenty or so at a time, or work from the syllabus alone.
   - **Only when**: The person has a question bank
3. **Plan** `app.py plan` returns the cards due today, the new cards from recent misses and the set size. Build today's set: those cards first, then fresh questions from the bank or written from the syllabus, spread across the sections with more from the weakest two.
4. **Mock** Ask one question at a time with its options and wait for the answer, with no hints. Say right or wrong and give the rule in one line with its source. For a card, record the result with `app.py grade CARD_ID again|hard|good|easy`.
   - **Goes back to Plan**: Weak topics show up
5. **File** For every fresh question answered wrong, `app.py card add --front "question and options" --back "answer, the rule, why the chosen option is wrong" --tag SECTION --source "rule citation"`. One miss, one card.
   - **Only when**: A question was answered wrong
6. **Wrap** Give the score, the two weakest sections and how many cards are due tomorrow, then `app.py log UNIT_ID --title "Mock 12: 18/20" --tag score=90`. State readiness from the last five scores against the pass mark, the cards still in the lowest box (`box0` in `app.py stats`), and the days left; once a week run a full-length timed set under the real exam's rules.

## What does it ask you, once?

- Which exam, and on what date? For a driving test, say which part and which licence class.
- How does the real exam work: how many questions, how many minutes, and what score passes?
- Do you have a question bank of your own, such as a handout from your school or a textbook's exercises, or should I write questions from the official syllabus?
- How many questions a day, and at what time?

## How does it learn what you like?

Each answer, right or wrong; each card graded again, hard, good or easy; and the score of every set.

It tunes: when each missed question returns, which sections get more questions, how many questions a day, the readiness estimate.

## Which algorithm runs the loop?

**Knowledge tracing**. The same method as Duolingo's half-life regression (Settles and Meeder, 2016) on top of Anki-style spaced review, cut down to one person.

1. Features per card: how often it was right and how often it was missed
2. Half-life h = 2^(θ·x) days
3. Recall now p = 2^(−days since last review / h)
4. Order: weakest first; mastery per tag is the mean of p

It learns from: Every `grade` moves θ one gradient step toward what really happened.

## What does it check before delivering?

- No question comes from Jiakaobaodian's or any other app's question bank: each one is from the person's own file or was written from a cited rule.
- Every explanation names the rule and where it is published, or is marked unconfirmed.
- Every question answered wrong today is a card, and every card asked today was graded.
- The readiness estimate states the scores it is based on and the pass mark, and is never given as a promise of passing.
- Each question has exactly one correct option, checked against the rule before it is asked.

## What stays in Jiakaobaodian?

The app's own question bank, its videos and exam-room simulations, the road-test lessons and exam booking. The agent drills theory from the syllabus or your own material; it cannot teach you to drive, and its estimate is not a result.

## What does the agent need?

Required: `write`. Better with: `web`, `files`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold jiakaobaodian --out SKILLS_DIR
```

Full blueprint: [`catalog/jiakaobaodian.json`](../../skills/anyapp-to-personalagents/catalog/jiakaobaodian.json)

## Why is Jiakaobaodian in the list?

- **Use:** No current user figure was found. A search returned only app store listings. (source: not disclosed)
- **Official connector:** No official MCP server or agent connector found. Checked on 2026-12-15.

## Other apps with the same loop

[Baicizhan](baicizhan.md) · [Zuoyebang](zuoyebang.md) · [Duolingo](duolingo.md) · [Kindle](kindle.md) · [Anki](anki.md)
