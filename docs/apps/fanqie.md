<img src="../icons/fanqie.svg" alt="" width="56" height="56">

# Turn Fanqie Novel into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate Fanqie Novel. It rebuilds what the app is for:** Writes a serial novel for one reader: a new chapter each night in the genre and tone you pick, held together by a canon file of characters, world rules and open threads, and steered by one line from you.

[简体中文](fanqie.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/fanqie.html) · Loop: `feed` · Blueprint: `catalog/fanqie.json`

![Workflow for Fanqie Novel: Plan → Write → Check → Canon → Voice → Deliver](../flows/fanqie.svg)

## What job does it do for you?

Have a next chapter waiting every night, without hunting for a book worth following.

## What do you say, and what do you get?

- **You say:** Every novel I follow on Fanqie gets abandoned halfway. Write one just for me: a historical mystery with a woman coroner as the lead, one chapter every night at ten, nothing too tragic.
- **You get:** At 22:00 each night a chapter of about 2,400 Chinese characters, starting with "Chapter 1: The third coffin", and a `canon.md` that already lists 5 characters, 4 world rules and 3 open threads. Reply "let her find the letter tomorrow" and chapter 2 does exactly that. An MP3 of each chapter if a voice engine is installed.

## What are the steps?

1. **Plan** Take the brief from `app.py plan`; a queued request is the reader's steer for tonight and comes first. Read `canon.md` and the end of the last chapter, then outline three to five beats that move one open thread forward and end on a reason to come back.
   - **You confirm**: Approve the chapter beats
2. **Write** Write the chapter in the chosen genre and tone at the length in the brief, about 230 English words or 400 Chinese characters per minute of reading. Open inside a scene, keep each character's way of speaking as the canon describes it, and give the chapter a number and a title.
3. **Check** Read the chapter against `canon.md`: names, ages, relationships, world rules, the timeline and who knows what. Fix every contradiction, and cut anything on the reader's never list and anything that echoes a published novel.
   - **Goes back to Write**: Breaks the canon
   - **Goes back to Plan**: The chapter ends without a hook
4. **Canon** Update `canon.md`: add each new character, place and rule with the chapter that set it, mark threads opened or closed, and add a one-line summary of this chapter. Never rewrite an earlier fact; if the story has to change one, write down the reason inside the story.
5. **Voice** (`tts`) If the reader asked for audio, `kit.py tts --in chapter-040.md --out chapter-040.mp3` reads the chapter in one steady narrator voice. Add `--lang zh` or `--lang en` when the language guess is wrong.
   - Without `tts`: Deliver the chapter as a read-aloud page with `kit.py page` and say that no voice engine is installed. `pip install edge-tts` adds one.
   - **Only when**: The reader asked for audio
6. **Deliver** Send the chapter with its number and title, plus the audio if there is one. Record it with `app.py log UNIT_ID --title "..." --file chapter-040.md`, ask for a 1-5 rating and one line on what should happen next, and store that line with `app.py queue add`.

## What does it ask you, once?

- What genre and what tone? You can name two or three stories you loved; they set the feel and are never copied.
- Who is the lead and what do they want? One sentence is enough, or leave it to me.
- What should this story never contain? For example gore, a lead who only suffers, or a cliffhanger every single night.
- What time should the chapter arrive, how many minutes of reading, and do you want it read aloud?

## How does it learn what you like?

A 1-5 rating per chapter, words such as too long or too slow, and the one-line requests the reader queues for the next chapter.

It tunes: what happens in the next chapter, chapter length, pace and tone, which threads and characters get more room.

## Which algorithm runs the loop?

**Recommender**. The same method as the recall, ranking and re-ranking pipeline behind the YouTube, TikTok and Toutiao feeds, cut down to one person.

1. Recall: queued requests, series in progress, interests and any candidates passed in
2. Score: affinity × freshness × length fit × series boost
3. Explore: Thompson sampling on each topic's Beta posterior, so untried topics still get turns
4. Re-rank: maximal marginal relevance, so one topic does not fill the whole day

It learns from: Stars per unit, notes such as "too long", and every `pick`.

## What does it check before delivering?

- No name, age, relationship, world rule or date in the chapter contradicts `canon.md`.
- If the reader queued a request, the chapter carries it out and the request can be pointed to in the text.
- `canon.md` was updated after this chapter and lists every thread that is still open.
- Length is within 15 percent of the brief, and nothing on the reader's never list appears.
- No character, plot or passage is taken from Fanqie or any published novel.

## What stays in Fanqie Novel?

The library of novels by real authors, the audiobooks, the rankings and the comment threads. The agent writes one new story for you; it never copies, summarises or continues a novel you are reading there.

## What does the agent need?

Required: `write`. Better with: `tts`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold fanqie --out SKILLS_DIR
```

Full blueprint: [`catalog/fanqie.json`](../../skills/anyapp-to-personalagents/catalog/fanqie.json)

## Why is Fanqie Novel in the list?

- **Use:** A trade article reports 245 million monthly active users in September 2025, up 11.4 percent year on year, and about 145 million daily active users in 2026 with no month given. The article names no data source for either figure, and the monthly figure is more than a year old. ([source](https://www.woshipm.com/operate/6480718.html))
- **Official connector:** No official MCP server or agent connector found. Checked on 2026-12-15.

## Other apps with the same loop

[Bilibili](bilibili.md) · [Dedao](dedao.md) · [Moji Weather](moji-weather.md) · [Toutiao](toutiao.md) · [Xiachufang](xiachufang.md) · [Ximalaya](ximalaya.md) · [Calm](calm.md) · [Google News](google-news.md) · [Nike Run Club](nike-run-club.md) · [NYT Games](nyt-games.md)
