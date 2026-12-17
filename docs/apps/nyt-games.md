<img src="../icons/nyt-games.svg" alt="" width="56" height="56">

# Turn NYT Games into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate NYT Games. It rebuilds what the app is for:** Sets you a personal puzzle every day: a mini crossword, a word ladder or a groups-of-four grid written from your own interests at your vocabulary level, delivered as one page with the solution at the end and tuned by how long you took.

[简体中文](nyt-games.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/nyt-games.html) · Loop: `feed` · Blueprint: `catalog/nyt-games.json`

![Workflow for NYT Games: Plan → Build → Verify → Solve → Render → Deliver](../flows/nyt-games.svg)

## What job does it do for you?

A small daily puzzle, hard enough to be satisfying and short enough to finish over coffee.

## What do you say, and what do you get?

- **You say:** Make me a daily puzzle of my own, like the NYT ones but about birdwatching, Spanish cooking and typography. The Mini takes me about two minutes.
- **You get:** One page every morning at 07:30: on Monday a 5 by 5 crossword with WREN and SERIF in the grid, on Tuesday a five-step word ladder, on Wednesday 16 kitchen and type words to sort into four groups. The solution is a card at the end, and after you report "4 min, too easy" the next clues get harder.

## What are the steps?

1. **Plan** Take the brief from `app.py plan`: the interest to draw on, the target solve time and the difficulty. Pick the type, rotating between mini crossword, word ladder and groups of four unless the ratings favor one.
   - **You confirm**: Difficulty and theme
2. **Build** Write the puzzle from scratch: a 5 by 5 crossword in which every across and down entry is a real word with a clue of your own, a ladder of four to seven steps that changes one letter at a time, or 16 entries that sort into four groups of four with one tempting overlap. Take at least a third of the answers from the person's interest.
3. **Verify** (`web`) Confirm the spelling and meaning of every answer in a dictionary, and every fact used in a clue in a reference source.
   - Without `web`: Use only common words and facts you are sure of, and replace any clue that rests on a fact you cannot confirm.
   - **Goes back to Build**: An answer is not a real word
4. **Solve** Solve the puzzle cold from what the solver will see: every crossing letter agrees, every ladder step is a real word, and the 16 entries sort into the four groups in only one way. Rebuild until there is exactly one solution, and confirm that no grid, clue or word group is taken from a published puzzle.
   - **Goes back to Build**: More than one solution
5. **Render** Write `puzzle.json` with the grid as lines of text, the clues as lists and the solution as a flip card at the end, then run `kit.py page --in puzzle.json --out puzzle.html`.
6. **Deliver** Send the page with one line on today's theme and `app.py log` it with `--tag type=crossword` or the type it was. Ask for the solve time and a 1-5 rating, then `app.py rate last STARS --note "6 min, too easy"`.

## What does it ask you, once?

- Which subjects should the puzzles draw on? Name three to six: your field, hobbies, places, shows.
- Which language, and how wide is your vocabulary in it: everyday, well-read or specialist?
- Which kinds do you like (mini crossword, word ladder, groups of four), and how many minutes should one take?

## How does it learn what you like?

The solve time against the target, a 1-5 rating, and words such as too easy, too hard or more like this.

It tunes: how hard the words and clues are, the target solve time, which puzzle types appear more, which interests the themes come from.

## Which algorithm runs the loop?

**Recommender**. The same method as the recall, ranking and re-ranking pipeline behind the YouTube, TikTok and Toutiao feeds, cut down to one person.

1. Recall: queued requests, series in progress, interests and any candidates passed in
2. Score: affinity × freshness × length fit × series boost
3. Explore: Thompson sampling on each topic's Beta posterior, so untried topics still get turns
4. Re-rank: maximal marginal relevance, so one topic does not fill the whole day

It learns from: Stars per unit, notes such as "too long", and every `pick`.

## What does it check before delivering?

- The puzzle has exactly one solution, and the solution on the page solves it.
- Every answer is a real word or name confirmed in a dictionary or reference, at the person's vocabulary level.
- The puzzle is original: no grid, clue or word group is copied from the New York Times or any other published puzzle, and the page does not use their names or look.
- No answer repeats one used in the last 30 puzzles.
- The solution comes last on the page and stays hidden until tapped.

## What stays in NYT Games?

Wordle, Connections, Spelling Bee and the Crossword themselves, their editors' puzzles, your streaks and the friends you compare with. This is a second puzzle about your own world; it never reproduces or predicts theirs.

## What does the agent need?

Required: `write`. Better with: `web`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold nyt-games --out SKILLS_DIR
```

Full blueprint: [`catalog/nyt-games.json`](../../skills/anyapp-to-personalagents/catalog/nyt-games.json)

## Why is NYT Games in the list?

- **Use:** Games were played over 11.2 billion times in 2025, Wordle alone 4.2 billion times (AP story, January 2026). No Games-only user or subscriber figure is published; The New York Times as a whole had 13.76 million subscribers, 13.22 million of them digital-only, in the third quarter of 2026 (reported 4 November 2026). ([source 1](https://wtop.com/consumer-news/2026/01/this-just-in-from-the-new-york-times-its-first-2-player-game-and-an-evolving-business-model/) · [source 2](https://www.niemanlab.org/2026/11/the-new-york-times-stays-on-track-to-reach-15-million-subscribers-by-the-end-of-2027/))
- **Official connector:** No official MCP server or agent connector found. Checked on 2026-12-15.

## Other apps with the same loop

[Bilibili](bilibili.md) · [Dedao](dedao.md) · [Fanqie Novel](fanqie.md) · [Moji Weather](moji-weather.md) · [Toutiao](toutiao.md) · [Xiachufang](xiachufang.md) · [Ximalaya](ximalaya.md) · [Calm](calm.md) · [Google News](google-news.md) · [Nike Run Club](nike-run-club.md)
