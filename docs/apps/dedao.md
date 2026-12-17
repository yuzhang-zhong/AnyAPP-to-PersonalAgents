<img src="../icons/dedao.svg" alt="" width="56" height="56">

# Turn Dedao into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate Dedao. It rebuilds what the app is for:** Works through the books and big ideas you name: for each one it writes and voices a 20-minute digest and a one-page knowledge card, then picks the next from your list.

[简体中文](dedao.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/dedao.html) · Loop: `feed` · Blueprint: `catalog/dedao.json`

![Workflow for Dedao: Plan → Research → Write → Check → Card → Voice → Deliver → Next](../flows/dedao.svg)

## What job does it do for you?

Get the core of a serious book in the time of one commute, and keep something from it afterwards.

## What do you say, and what do you get?

- **You say:** Do a Dedao-style digest of Thinking, Fast and Slow for my commute, then keep going down my reading list.
- **You get:** A 20-minute audio digest built around the question "when can I trust my gut?", a one-page card with three ideas and one habit to try, sources listed. The next weekday brings the next book on your list.

## What are the steps?

1. **Plan** Take the brief from `app.py plan`; a book the person queued with `app.py queue add` comes first. Write the one question this digest will answer for them.
   - **You confirm**: This book and this angle?
2. **Research** (`web`) Read the supplied text, or gather at least three independent public sources on the book. Note the author's main claim, the three strongest arguments and the best objection, each with its source.
   - Without `web`: Work only from the text or notes the person supplied. If there are none, say this digest rests on recall alone, keep to what the book is well known for, and ask for the text.
3. **Write** Write a script for the ear in your own words: the question, the claim, three arguments with one concrete case each, the objection, and what the person can do with it. Then write the knowledge card: the claim in one sentence, three key ideas, one action, sources.
4. **Check** Compare the script with the notes. Remove any claim with no source, any passage that follows the book's wording closely, and any opinion of yours presented as the author's.
   - **Goes back to Research**: A quote is not in the book
5. **Card** Write the one-page knowledge card: the book's question, its answer in two sentences, three ideas with one example each, and one thing to try this week. `kit.py page --in card.md --out card.html`.
6. **Voice** (`tts`) `kit.py tts --in script.md --out digest.mp3` records the digest.
   - Without `tts`: Deliver the script and the card as one page with `kit.py page`, and say no voice engine is installed on this machine.
7. **Deliver** Send the audio and the card with one line on why this book now. `app.py log` it with `--tag field=...`, then ask for a 1-5 rating and whether to go deeper on this book or move on.
8. **Next** Name the next book: one that the person queued, or one this book argues with or builds on. Add it with `app.py queue add` and say in one line why it follows.
   - **You confirm**: Read this one next?

## What does it ask you, once?

- Which books or big ideas are on your list? Three is enough to start, and you can add more any time.
- Why are you reading them: for work, for a decision you face, or out of curiosity?
- When do you listen, and how often should a new digest arrive?
- Do you own the book or have notes on it? If so, share the file or your highlights.

## How does it learn what you like?

A 1-5 rating per digest, plus words such as too shallow, too long, or one more on this book.

It tunes: which fields the next books come from, digest length, depth, whether a book gets a second digest.

## Which algorithm runs the loop?

**Recommender**. The same method as the recall, ranking and re-ranking pipeline behind the YouTube, TikTok and Toutiao feeds, cut down to one person.

1. Recall: queued requests, series in progress, interests and any candidates passed in
2. Score: affinity × freshness × length fit × series boost
3. Explore: Thompson sampling on each topic's Beta posterior, so untried topics still get turns
4. Re-rank: maximal marginal relevance, so one topic does not fill the whole day

It learns from: Stars per unit, notes such as "too long", and every `pick`.

## What does it check before delivering?

- Every claim attributed to the author traces to a noted source, and the card lists the sources.
- No run of more than two sentences follows the book's own wording; quotations are short and marked.
- The script runs within 15 percent of the length in the brief.
- The card fits on one page and names one thing the person can do this week.

## What stays in Dedao?

Dedao's paid courses, its own book digests and its e-books. The agent writes a new digest from the book and public sources; it never copies or re-voices a Dedao lesson.

## What does the agent need?

Required: `write`. Better with: `web`, `tts`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold dedao --out SKILLS_DIR
```

Full blueprint: [`catalog/dedao.json`](../../skills/anyapp-to-personalagents/catalog/dedao.json)

## Why is Dedao in the list?

- **Use:** No current user figure is published; the searches run for this catalog found none. (source: not disclosed)
- **Official connector:** No official MCP server or agent connector found. Checked on 2026-12-15.

## Other apps with the same loop

[Bilibili](bilibili.md) · [Fanqie Novel](fanqie.md) · [Moji Weather](moji-weather.md) · [Toutiao](toutiao.md) · [Xiachufang](xiachufang.md) · [Ximalaya](ximalaya.md) · [Calm](calm.md) · [Google News](google-news.md) · [Nike Run Club](nike-run-club.md) · [NYT Games](nyt-games.md)
