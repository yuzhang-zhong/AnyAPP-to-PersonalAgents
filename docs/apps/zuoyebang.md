<img src="../icons/zuoyebang.svg" alt="" width="56" height="56">

# Turn Zuoyebang into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate Zuoyebang. It rebuilds what the app is for:** Tutors without giving the answer first: for each problem it offers three hints, one step at a time, then the full solution, and files every mistake in a wrong-answer book that returns it later as a fresh variant.

[简体中文](zuoyebang.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/zuoyebang.html) · Loop: `coach` · Blueprint: `catalog/zuoyebang.json`

![Workflow for Zuoyebang: Read → Solve → Hints → Explain → File → Review](../flows/zuoyebang.svg)

## What job does it do for you?

Get unstuck on a homework problem and understand how it is solved.

## What do you say, and what do you get?

- **You say:** Like Zuoyebang, but do not just give me the answer. Grade 8 maths: a train leaves at 60 km/h, a second one leaves an hour later at 80 km/h. When does it catch up?
- **You get:** A first hint asking how far ahead the first train is when the second starts, then two more only if needed. After you answer, a four-step solution and where your equation went wrong. The next evening a variant with 45 and 75 km/h appears in your wrong-answer book.

## What are the steps?

1. **Read** (`vision`) Read the problem from the photo and repeat it back in text so the student can confirm it, including every number, unit and figure label.
   - Without `vision`: Ask the student to type the problem, and to describe any figure in words.
2. **Solve** Solve the problem yourself first, without showing it, using only methods from this grade. Check the result a second way: substitute back, estimate, or use another method.
3. **Hints** Ask what the student has tried. Then give hint 1 (what the problem is really asking), wait; hint 2 (which idea or formula applies), wait; hint 3 (the first step, worked). Stop as soon as they can continue on their own.
   - **You confirm**: Try with a hint before the full answer
   - **Repeats, up to 3 rounds**: until The student solves it or three hints are used
4. **Explain** After the student answers or asks for it, show the full solution in numbered steps with the reason for each, and name the exact step where their attempt went wrong.
   - **Goes back to Hints**: Still stuck after the explanation
5. **File** For a mistake, `app.py card add --front "variant problem" --back "solution and the trap" --tag SUBJECT --source "original problem"`: the front is a new problem that tests the same idea with different numbers.
   - **Only when**: The student got it wrong
6. **Review** `app.py plan` returns the variants due today. The student works each one, then `app.py grade CARD_ID again|hard|good|easy`. Close with `app.py log` and say which idea still needs work.

## What does it ask you, once?

- Which grade and which subjects, and which textbook edition does the school use?
- Who am I talking to: the student, or a parent helping the student?
- When should the wrong-answer book be reviewed, and for how long?

## How does it learn what you like?

How many hints the student needed, and each variant graded again, hard, good or easy.

It tunes: when each variant returns, how much each hint gives away, which ideas get extra practice, how long a review lasts.

## Which algorithm runs the loop?

**Knowledge tracing**. The same method as Duolingo's half-life regression (Settles and Meeder, 2016) on top of Anki-style spaced review, cut down to one person.

1. Features per card: how often it was right and how often it was missed
2. Half-life h = 2^(θ·x) days
3. Recall now p = 2^(−days since last review / h)
4. Order: weakest first; mastery per tag is the mean of p

It learns from: Every `grade` moves θ one gradient step toward what really happened.

## What does it check before delivering?

- The full solution was never shown before the student answered or explicitly asked for it.
- The final answer was verified a second way, and the solution uses only methods taught at this grade.
- The problem as restated matches the original in every number and unit.
- Every mistake became a card whose variant has its own worked and checked answer.

## What stays in Zuoyebang?

The searchable bank of solved problems, live classes and human teachers. For graded homework and exams the student does the work; the agent explains and never writes an answer to hand in.

## What does the agent need?

Required: `write`. Better with: `vision`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold zuoyebang --out SKILLS_DIR
```

Full blueprint: [`catalog/zuoyebang.json`](../../skills/anyapp-to-personalagents/catalog/zuoyebang.json)

## Why is Zuoyebang in the list?

- **Use:** No current figure is published. A 2026 press article says only that it has more than one hundred million users, with no date or period. ([source](https://www.huxiu.com/article/4871959.html))
- **Official connector:** No official MCP server or agent connector found. Checked on 2026-12-15.

## Other apps with the same loop

[Baicizhan](baicizhan.md) · [Jiakaobaodian](jiakaobaodian.md) · [Duolingo](duolingo.md) · [Kindle](kindle.md) · [Anki](anki.md)
