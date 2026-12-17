<img src="../icons/baicizhan.svg" alt="" width="56" height="56">

# Turn Baicizhan into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate Baicizhan. It rebuilds what the app is for:** Builds your word list from what you actually read: paste an article, paper or subtitle file and it picks the words you probably do not know, makes each a card with a memory hook and the sentence you met it in, and brings them back on a spaced schedule.

[简体中文](baicizhan.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/baicizhan.html) · Loop: `coach` · Blueprint: `catalog/baicizhan.json`

![Workflow for Baicizhan: Intake → Cards → Picture → Verify → Session → Wrap](../flows/baicizhan.svg)

## What job does it do for you?

Build English vocabulary a little every day and have the words stay.

## What do you say, and what do you get?

- **You say:** Baicizhan keeps giving me words I never see. Here is the paper I have to present on Friday. Make my word list from it.
- **You get:** A list of 31 candidate words from the paper; you strike out 9. The other 22 become cards, for example "ablation: removing one part of a model to see what it contributes", with the sentence from section 4. Twelve new words a day at 21:00, with missed ones back the next day.

## What are the steps?

1. **Intake** Read the text and pick the words and phrases this person probably does not know, judged by their level and by the cards they already have. Show the list and let them strike out the ones they know.
   - **You confirm**: Are these the words you want?
2. **Cards** For each remaining word, `app.py card add --front WORD --back "..." --example "the sentence from the text" --tag TOPIC --source "title of the text"`. The back holds the meaning in this context and one memory hook: a word root, a sound-alike or a vivid image. `new_per_day` in the profile sets how many new words come up each day; the rest wait their turn.
3. **Picture** (`image`) For each word, draw one picture that shows its meaning, without the word on it, with `kit.py cards`. A word that cannot be pictured gets its example sentence instead.
   - Without `image`: Describe each picture in one line instead and say that no image tool is installed.
4. **Verify** (`web`) Check each new card's meaning, part of speech and pronunciation against a learner's dictionary, and correct any memory hook that rests on a false word origin.
   - Without `web`: Keep the meanings you are sure of, mark the others as unconfirmed on the card, and label every word-root hook as a memory aid, not etymology.
   - **Goes back to Cards**: A sentence misuses the word
5. **Session** `app.py plan` returns the cards due today and the new ones that fit. Show each word inside its original sentence, wait for the meaning, then show the back and record `app.py grade CARD_ID again|hard|good|easy`.
   - **Repeats, up to 3 rounds**: until Every missed word is right once
6. **Wrap** Say how many words were reviewed, which were missed and how many are due tomorrow, then `app.py log` the session. On request, `app.py export` the cards to a file and `kit.py deck --in cards.json --out deck` to make a deck Anki can import.

## What does it ask you, once?

- What do you read in English, and what is it for: an exam, papers in your field, work, shows?
- What is your level? An exam score, or tell me three words from your last reading that you had to look up.
- How many new words a day, and when do you review?

## How does it learn what you like?

Each word is graded again, hard, good or easy, and the words the person strikes from a proposed list show their real level.

It tunes: when each word returns, how many new words a day, how hard a word must be to get picked, which kind of memory hook is used.

## Which algorithm runs the loop?

**Knowledge tracing**. The same method as Duolingo's half-life regression (Settles and Meeder, 2016) on top of Anki-style spaced review, cut down to one person.

1. Features per card: how often it was right and how often it was missed
2. Half-life h = 2^(θ·x) days
3. Recall now p = 2^(−days since last review / h)
4. Order: weakest first; mastery per tag is the mean of p

It learns from: Every `grade` moves θ one gradient step toward what really happened.

## What does it check before delivering?

- Every card's word comes from a text the person supplied, and the card quotes the sentence it appeared in.
- The meaning on the card is the one used in that sentence, confirmed against a dictionary or marked unconfirmed.
- No word is added twice, and no word the person struck out is added.
- Every card shown in the session was graded.

## What stays in Baicizhan?

Baicizhan's picture cards, its ready-made exam word books, the check-in calendar and study groups. This deck holds only words from your own reading.

## What does the agent need?

Required: `write`. Better with: `web`, `image`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold baicizhan --out SKILLS_DIR
```

Full blueprint: [`catalog/baicizhan.json`](../../skills/anyapp-to-personalagents/catalog/baicizhan.json)

## Why is Baicizhan in the list?

- **Use:** About 18.5 million active users at the end of September 2026, from a press post that cites an unnamed data platform; treat it as low confidence. ([source](https://tech.ifeng.com/c/8wgP7j0esXS))
- **Official connector:** No official MCP server or agent connector found. Checked on 2026-12-15.

## Other apps with the same loop

[Jiakaobaodian](jiakaobaodian.md) · [Zuoyebang](zuoyebang.md) · [Duolingo](duolingo.md) · [Kindle](kindle.md) · [Anki](anki.md)
