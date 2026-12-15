# AnyApp to Personal Agents: turn any app into a skill your personal agent runs

[![tests](https://github.com/yuzhang-zhong/AnyAPP-to-PersonalAgents/actions/workflows/test.yml/badge.svg)](https://github.com/yuzhang-zhong/AnyAPP-to-PersonalAgents/actions/workflows/test.yml) Version 2.19.0 · updated 15 December 2026 · MIT license

**AnyApp to Personal Agents is an open-source agent skill that turns any app into a skill your personal agent runs for you.** The agent does not tap through the app. It rebuilds what the app is for, for one person: it researches, writes, renders, remembers and delivers on a rhythm.

> An app is a loop: a job, a unit, sources, a recipe, memory and a rhythm. A personal agent can run that loop itself, and it knows you.

[简体中文](README.zh-CN.md) · [The 30 apps](#which-30-apps-are-included) · [30 workflow diagrams](#what-does-each-app-look-like-as-a-workflow) · [Install](#how-do-i-install-it) · [How the apps were chosen](docs/selection.md) · [Field test](docs/field-test.md)

![Overview: 30 apps grouped by the five loops a personal agent can run, from Ximalaya and Duolingo to Kindle and Keep](docs/overview.svg)

- **30 ready blueprints** for widely used apps: 15 from China, 15 from the United States and the rest of the world.
- **5 loop types** cover all of them: feed, coach, studio, ledger, guide.
- **A fit gate** that says no: 39 apps are listed as out of scope, with the reason and a source. WeChat is one of them.
- **A generator** that writes a standalone skill per app, with memory, spaced review and learning from your ratings.
- **Works on** OpenClaw, Hermes Agent, Claude Code and Codex. Python standard library only; speech, video and images are optional extras with written fallbacks.

## What does it do, in one example?

You say: *"Turn Ximalaya into my own station: 20 minutes every morning on behavioral economics and how chips are made."*

Your agent, with this skill:

1. Finds the Ximalaya blueprint. Its verdict is `rebuild`, its loop is `feed`.
2. Checks what the machine can do. No voice engine? It says episodes will come as read-aloud pages, and carries on.
3. Asks four questions once: subjects, when you listen, one host or two, which language.
4. Writes a new skill, `my-ximalaya`, into your agent's skills folder.
5. Makes the first episode now: plans the series, researches in primary sources, writes for the ear, checks every claim against its notes, voices it, and hands over audio plus show notes with sources.
6. Asks for a rating from 1 to 5. Tomorrow's episode uses it.

Nothing is taken from Ximalaya. No sign-in, no scraping, no re-voiced shows. The station is new, and it is yours.

## Which 30 apps are included?

Each row is one blueprint in [`catalog/`](skills/anyapp-to-personalagents/catalog). The last column is the behavior the app becomes when a personal agent runs it.

### China

| App | Loop | What your agent does |
|---|---|---|
| Baicizhan 百词斩 | coach | Builds your word list from what you actually read: paste an article, paper or subtitle file and it picks the words you probably do not know, makes each a card with a memory hook and the sentence you met it in, and brings them back on a spaced schedule |
| Bilibili 哔哩哔哩 | feed | Makes explainer video lessons for you alone: it scripts each lesson, draws the cards, records the voice and cuts them into a short video, as a series that starts from what you already know |
| CamScanner 扫描全能王 | studio | Takes a folder of scans and photos of paper and returns named, dated, searchable documents plus one table of what each contains: who sent it, the amount, the date that matters |
| Dedao 得到 | feed | Works through the books and big ideas you name: for each one it writes and voices a 20-minute digest and a one-page knowledge card, then picks the next from your list |
| Fanqie Novel 番茄小说 | feed | Writes a serial novel for one reader: a new chapter each night in the genre and tone you pick, held together by a canon file of characters, world rules and open threads, and steered by one line from you |
| Jiakaobaodian 驾考宝典 | coach | Drills you for a multiple-choice exam from the official syllabus or your own question bank: a mock set every day, each miss kept as a card with the rule behind it and brought back on a spaced schedule, and a readiness estimate before the exam date |
| Jianying 剪映 | studio | Makes the rough cut from your own clips: you hand over the footage with a transcript or a description, and it returns a cut list, a captions file, title cards and, where ffmpeg exists, an assembled draft video for you to finish in the app |
| Keep | ledger | Keeps your training log and plans the next week from it: you report each session in a sentence, and every Sunday it reviews the week and sets next week's sessions as cards and calendar events, with the load adjusted to how the last one felt |
| Moji Weather 墨迹天气 | feed | Writes a "today for me" brief: it reads a public forecast and turns it into decisions for your own day, such as what to wear for the 8:10 bike commute and whether Saturday's hike still holds, each with the number behind it |
| Toutiao 今日头条 | feed | Edits a morning paper for one reader: six to eight stories on your beats, each with what happened, why it matters to you and where it came from, and a plain note on what could not be confirmed |
| Xiachufang 下厨房 | feed | Plans the week's dinners for your household: a menu from what you like and what is in season, one shopping list merged and sorted by aisle, and a step-by-step cook page for each dish with the timings written in |
| Xiaohongshu 小红书 | guide | Writes a guide for one person and one decision: a set of swipeable cards with the picks, prices as seen and dated, a checklist and what to skip, all fitted to your budget, dates and taste |
| Ximalaya 喜马拉雅 | feed | Runs a private podcast station: each morning it researches, writes and voices new episodes on the subjects you follow, as series that build on each other |
| Zhihu 知乎 | guide | Convenes a roundtable on one hard question: three or four named positions, each with its best evidence, a map of where they disagree and why, and what would change the answer |
| Zuoyebang 作业帮 | coach | Tutors without giving the answer first: for each problem it offers three hints, one step at a time, then the full solution, and files every mistake in a wrong-answer book that returns it later as a fresh variant |

### United States and global

| App | Loop | What your agent does |
|---|---|---|
| Anki | coach | Turns any document into a deck you will actually finish: 20 to 40 atomic cards from a chapter or PDF, each checked against the source, with a daily review in chat and an export that Anki imports. If you use Anki, the deck goes there; if you do not, the agent is the reviewer |
| Calm | feed | Writes and voices a wind-down for you each night: a sleep story or a guided breathing session in a setting you choose, paced slowly and never the same twice. It is relaxation, not therapy, and it says so |
| Duolingo | coach | Builds a language course out of your own life: ten-minute sessions drawn from the trip, job or show you actually care about, with spaced review of every word you missed |
| Goodreads | ledger | Keeps your reading log: books come in from your Goodreads library export or from a line you send when you finish one, and each month it writes a review of books and pages, what you rated high and why, and the next three books with a reason for each; once a year it makes a year-in-books page |
| Google News | feed | Follows one story at a time for you: each story you track gets a running dossier with what changed since last time, a timeline, who said what with links, and what to watch next, and it stays silent when nothing changed |
| Google Photos | studio | Takes a folder of trip photos and returns a chosen album: the best 30 with captions, a day-by-day page and a short recap video, with the originals left untouched |
| Google Translate | studio | Translates a document the way you write: it keeps a personal glossary of your job titles, product names and preferred terms, works through the file section by section, and returns the translation, a list of the choices it made and anything it is unsure about. It is not a sworn or legal translation, and it says so |
| Grammarly | studio | Edits a draft in your own voice: returns a clean version and a short list of changes with reasons, and keeps a style sheet of the words you use and avoid that grows with every edit you accept or reject |
| Kindle | coach | Turns your Kindle highlights into book notes and a review habit: it sorts each book's highlights into themes, writes the notes, makes a card for every idea worth keeping and brings each card back at spaced intervals |
| LinkedIn | studio | Turns your own profile export or CV plus one job posting into an application pack: a tailored CV, a cover note, and five likely interview questions with answer outlines drawn from your real history. It never invents experience, and it never messages anyone or applies for you |
| Netflix | guide | Answers "what do we watch tonight": from the viewing history you downloaded, who is on the couch and how long you have, it gives a shortlist of three, each with one honest reason and where it streams as checked that day, and it learns from what you picked |
| Nike Run Club | feed | Makes a guided run for your ears: an audio session for each planned run, with a warm-up, intervals called out by the clock and encouragement in the tone you like, built from the runs you report and adjusted every week |
| NYT Games | feed | Sets you a personal puzzle every day: a mini crossword, a word ladder or a groups-of-four grid written from your own interests at your vocabulary level, delivered as one page with the solution at the end and tuned by how long you took |
| Rocket Money | ledger | Reads the bank or card CSV you export, finds every recurring charge, lists your subscriptions with the next charge date and the yearly cost, and writes a monthly review of spending against your goals |
| YouTube | studio | Turns one long video into a watch plan: from its transcript it picks the 20 minutes worth your time as a timestamped cut list, adds notes and a five-question quiz on one page, and sends you back to YouTube to watch only those parts |

Usage figures, sources and the connector check for every app are in [docs/selection.md](docs/selection.md), checked on 15 December 2026.

## What does each app look like as a workflow?

<!-- flows:start -->
Each picture is one complete workflow: what you say, the steps your agent takes, what you get, and the feedback it learns from. Click a picture for that app's page.

### Feed loop: something new, made for you, on a rhythm (11 apps)

#### Bilibili 哔哩哔哩

<a href="docs/apps/bilibili.md"><img src="docs/flows/bilibili.svg" alt="Workflow for Bilibili as a personal agent skill: Plan → Research → Script → Check → Render → Deliver" width="100%"></a>

Steps: Plan → Research → Script → Check → Render → Deliver. Generate it: `anyapp.py scaffold bilibili --out SKILLS_DIR`

#### Dedao 得到

<a href="docs/apps/dedao.md"><img src="docs/flows/dedao.svg" alt="Workflow for Dedao as a personal agent skill: Plan → Research → Write → Check → Voice → Deliver" width="100%"></a>

Steps: Plan → Research → Write → Check → Voice → Deliver. Generate it: `anyapp.py scaffold dedao --out SKILLS_DIR`

#### Fanqie Novel 番茄小说

<a href="docs/apps/fanqie.md"><img src="docs/flows/fanqie.svg" alt="Workflow for Fanqie Novel as a personal agent skill: Plan → Write → Check → Canon → Voice → Deliver" width="100%"></a>

Steps: Plan → Write → Check → Canon → Voice → Deliver. Generate it: `anyapp.py scaffold fanqie --out SKILLS_DIR`

#### Moji Weather 墨迹天气

<a href="docs/apps/moji-weather.md"><img src="docs/flows/moji-weather.svg" alt="Workflow for Moji Weather as a personal agent skill: Plan → Forecast → Decide → Write → Check → Deliver" width="100%"></a>

Steps: Plan → Forecast → Decide → Write → Check → Deliver. Generate it: `anyapp.py scaffold moji-weather --out SKILLS_DIR`

#### Toutiao 今日头条

<a href="docs/apps/toutiao.md"><img src="docs/flows/toutiao.svg" alt="Workflow for Toutiao as a personal agent skill: Plan → Gather → Select → Write → Check → Deliver" width="100%"></a>

Steps: Plan → Gather → Select → Write → Check → Deliver. Generate it: `anyapp.py scaffold toutiao --out SKILLS_DIR`

#### Xiachufang 下厨房

<a href="docs/apps/xiachufang.md"><img src="docs/flows/xiachufang.svg" alt="Workflow for Xiachufang as a personal agent skill: Plan → Research → Write → Check → Render → Deliver" width="100%"></a>

Steps: Plan → Research → Write → Check → Render → Deliver. Generate it: `anyapp.py scaffold xiachufang --out SKILLS_DIR`

#### Ximalaya 喜马拉雅

<a href="docs/apps/ximalaya.md"><img src="docs/flows/ximalaya.svg" alt="Workflow for Ximalaya as a personal agent skill: Plan → Research → Write → Check → Voice → Deliver" width="100%"></a>

Steps: Plan → Research → Write → Check → Voice → Deliver. Generate it: `anyapp.py scaffold ximalaya --out SKILLS_DIR`

#### Calm

<a href="docs/apps/calm.md"><img src="docs/flows/calm.svg" alt="Workflow for Calm as a personal agent skill: Listen → Plan → Write → Check → Voice → Deliver" width="100%"></a>

Steps: Listen → Plan → Write → Check → Voice → Deliver. Generate it: `anyapp.py scaffold calm --out SKILLS_DIR`

#### Google News

<a href="docs/apps/google-news.md"><img src="docs/flows/google-news.svg" alt="Workflow for Google News as a personal agent skill: Plan → Gather → Compare → Write → Check → Deliver" width="100%"></a>

Steps: Plan → Gather → Compare → Write → Check → Deliver. Generate it: `anyapp.py scaffold google-news --out SKILLS_DIR`

#### Nike Run Club

<a href="docs/apps/nike-run-club.md"><img src="docs/flows/nike-run-club.svg" alt="Workflow for Nike Run Club as a personal agent skill: Plan → Guidance → Script → Voice → Deliver → Adapt" width="100%"></a>

Steps: Plan → Guidance → Script → Voice → Deliver → Adapt. Generate it: `anyapp.py scaffold nike-run-club --out SKILLS_DIR`

#### NYT Games

<a href="docs/apps/nyt-games.md"><img src="docs/flows/nyt-games.svg" alt="Workflow for NYT Games as a personal agent skill: Plan → Build → Verify → Solve → Render → Deliver" width="100%"></a>

Steps: Plan → Build → Verify → Solve → Render → Deliver. Generate it: `anyapp.py scaffold nyt-games --out SKILLS_DIR`

### Coach loop: practice that remembers what you got wrong (6 apps)

#### Baicizhan 百词斩

<a href="docs/apps/baicizhan.md"><img src="docs/flows/baicizhan.svg" alt="Workflow for Baicizhan as a personal agent skill: Intake → Cards → Verify → Session → Wrap" width="100%"></a>

Steps: Intake → Cards → Verify → Session → Wrap. Generate it: `anyapp.py scaffold baicizhan --out SKILLS_DIR`

#### Jiakaobaodian 驾考宝典

<a href="docs/apps/jiakaobaodian.md"><img src="docs/flows/jiakaobaodian.svg" alt="Workflow for Jiakaobaodian as a personal agent skill: Intake → Syllabus → Plan → Mock → File → Wrap" width="100%"></a>

Steps: Intake → Syllabus → Plan → Mock → File → Wrap. Generate it: `anyapp.py scaffold jiakaobaodian --out SKILLS_DIR`

#### Zuoyebang 作业帮

<a href="docs/apps/zuoyebang.md"><img src="docs/flows/zuoyebang.svg" alt="Workflow for Zuoyebang as a personal agent skill: Read → Solve → Hints → Explain → File → Review" width="100%"></a>

Steps: Read → Solve → Hints → Explain → File → Review. Generate it: `anyapp.py scaffold zuoyebang --out SKILLS_DIR`

#### Duolingo 多邻国

<a href="docs/apps/duolingo.md"><img src="docs/flows/duolingo.svg" alt="Workflow for Duolingo as a personal agent skill: Intake → Verify → Plan → Session → Speak → Wrap" width="100%"></a>

Steps: Intake → Verify → Plan → Session → Speak → Wrap. Generate it: `anyapp.py scaffold duolingo --out SKILLS_DIR`

#### Kindle

<a href="docs/apps/kindle.md"><img src="docs/flows/kindle.svg" alt="Workflow for Kindle as a personal agent skill: Intake → Notes → Cards → Plan → Session → Wrap" width="100%"></a>

Steps: Intake → Notes → Cards → Plan → Session → Wrap. Generate it: `anyapp.py scaffold kindle --out SKILLS_DIR`

#### Anki

<a href="docs/apps/anki.md"><img src="docs/flows/anki.svg" alt="Workflow for Anki as a personal agent skill: Outline → Cards → Verify → Session → Export → Wrap" width="100%"></a>

Steps: Outline → Cards → Verify → Session → Export → Wrap. Generate it: `anyapp.py scaffold anki --out SKILLS_DIR`

### Studio loop: your own files turned into finished work (7 apps)

#### CamScanner 扫描全能王

<a href="docs/apps/camscanner.md"><img src="docs/flows/camscanner.svg" alt="Workflow for CamScanner as a personal agent skill: Intake → Read → File → Index → Check → Deliver" width="100%"></a>

Steps: Intake → Read → File → Index → Check → Deliver. Generate it: `anyapp.py scaffold camscanner --out SKILLS_DIR`

#### Jianying 剪映

<a href="docs/apps/jianying.md"><img src="docs/flows/jianying.svg" alt="Workflow for Jianying as a personal agent skill: Intake → Log → Cards → Cut → Assemble → Deliver" width="100%"></a>

Steps: Intake → Log → Cards → Cut → Assemble → Deliver. Generate it: `anyapp.py scaffold jianying --out SKILLS_DIR`

#### Google Photos 谷歌相册

<a href="docs/apps/google-photos.md"><img src="docs/flows/google-photos.svg" alt="Workflow for Google Photos as a personal agent skill: Intake → Choose → Caption → Page → Video → Deliver" width="100%"></a>

Steps: Intake → Choose → Caption → Page → Video → Deliver. Generate it: `anyapp.py scaffold google-photos --out SKILLS_DIR`

#### Google Translate 谷歌翻译

<a href="docs/apps/google-translate.md"><img src="docs/flows/google-translate.svg" alt="Workflow for Google Translate as a personal agent skill: Intake → Terms → Translate → Verify → Check → Deliver" width="100%"></a>

Steps: Intake → Terms → Translate → Verify → Check → Deliver. Generate it: `anyapp.py scaffold google-translate --out SKILLS_DIR`

#### Grammarly

<a href="docs/apps/grammarly.md"><img src="docs/flows/grammarly.svg" alt="Workflow for Grammarly as a personal agent skill: Intake → Edit → Verify → Check → Deliver → Learn" width="100%"></a>

Steps: Intake → Edit → Verify → Check → Deliver → Learn. Generate it: `anyapp.py scaffold grammarly --out SKILLS_DIR`

#### LinkedIn 领英

<a href="docs/apps/linkedin.md"><img src="docs/flows/linkedin.svg" alt="Workflow for LinkedIn as a personal agent skill: Intake → Match → Employer → Write → Check → Deliver" width="100%"></a>

Steps: Intake → Match → Employer → Write → Check → Deliver. Generate it: `anyapp.py scaffold linkedin --out SKILLS_DIR`

#### YouTube

<a href="docs/apps/youtube.md"><img src="docs/flows/youtube.svg" alt="Workflow for YouTube as a personal agent skill: Fetch → Intake → Map → Cut → Notes → Deliver" width="100%"></a>

Steps: Fetch → Intake → Map → Cut → Notes → Deliver. Generate it: `anyapp.py scaffold youtube --out SKILLS_DIR`

### Ledger loop: your records, reviewed on a rhythm (3 apps)

#### Keep

<a href="docs/apps/keep.md"><img src="docs/flows/keep.svg" alt="Workflow for Keep as a personal agent skill: Capture → Review → Write → Guidance → Render → Deliver" width="100%"></a>

Steps: Capture → Review → Write → Guidance → Render → Deliver. Generate it: `anyapp.py scaffold keep --out SKILLS_DIR`

#### Goodreads

<a href="docs/apps/goodreads.md"><img src="docs/flows/goodreads.svg" alt="Workflow for Goodreads as a personal agent skill: Capture → Record → Review → Write → Next → Deliver" width="100%"></a>

Steps: Capture → Record → Review → Write → Next → Deliver. Generate it: `anyapp.py scaffold goodreads --out SKILLS_DIR`

#### Rocket Money

<a href="docs/apps/rocket-money.md"><img src="docs/flows/rocket-money.svg" alt="Workflow for Rocket Money as a personal agent skill: Capture → Recurring → Review → Write → Cancel notes → Deliver" width="100%"></a>

Steps: Capture → Recurring → Review → Write → Cancel notes → Deliver. Generate it: `anyapp.py scaffold rocket-money --out SKILLS_DIR`

### Guide loop: a decision researched and argued for you (3 apps)

#### Xiaohongshu 小红书

<a href="docs/apps/xiaohongshu.md"><img src="docs/flows/xiaohongshu.svg" alt="Workflow for Xiaohongshu as a personal agent skill: Clarify → Research → Write → Check → Render → Deliver" width="100%"></a>

Steps: Clarify → Research → Write → Check → Render → Deliver. Generate it: `anyapp.py scaffold xiaohongshu --out SKILLS_DIR`

#### Zhihu 知乎

<a href="docs/apps/zhihu.md"><img src="docs/flows/zhihu.svg" alt="Workflow for Zhihu as a personal agent skill: Clarify → Research → Write → Check → Deliver" width="100%"></a>

Steps: Clarify → Research → Write → Check → Deliver. Generate it: `anyapp.py scaffold zhihu --out SKILLS_DIR`

#### Netflix 网飞

<a href="docs/apps/netflix.md"><img src="docs/flows/netflix.svg" alt="Workflow for Netflix as a personal agent skill: History → Tonight → Candidates → Write → Check → Deliver" width="100%"></a>

Steps: History → Tonight → Candidates → Write → Check → Deliver. Generate it: `anyapp.py scaffold netflix --out SKILLS_DIR`
<!-- flows:end -->

## Which apps can it not turn into a skill?

An app is left out when its value is something an agent cannot rebuild, or when the real thing is already available to agents.

| Verdict | Meaning | Examples |
|---|---|---|
| `network-bound` | The value is other people, live inventory or payments | WeChat, WhatsApp, Douyin and TikTok feeds, Meituan, Taobao, Uber, DiDi |
| `use-connector` | An official MCP server or connector exists; use it | Amap, Baidu Maps, WPS, Feishu, DingTalk, Spotify, Strava, Notion, Gmail, Canva |

The full list of 39, each with a reason, a source and what the agent can still do, is in [`catalog/_excluded.json`](skills/anyapp-to-personalagents/catalog/_excluded.json). Ask for WeChat and the skill says plainly that a network cannot be rebuilt, then offers what is real: a drafted message for you to send, or a summary of a chat export you provide.

## How does it work?

```mermaid
flowchart LR
    A["You name an app"] --> B{"Fit gate:<br/>what would you miss?"}
    B -- "content, practice,<br/>a decision" --> C["rebuild"]
    B -- "work on your files<br/>or records" --> D["companion"]
    B -- "people, inventory,<br/>payments" --> X["network-bound:<br/>say no, offer what is real"]
    B -- "official connector<br/>exists" --> Y["use-connector"]
    C --> E["Blueprint<br/>(30 ready, or write one)"]
    D --> E
    E --> F["Scaffold your own skill:<br/>SKILL.md + memory + renderers"]
    F --> G["First unit,<br/>same turn"]
    G --> H["Your rating"]
    H -- "tunes topics, length, depth" --> G
```

**1. Fit gate.** One question decides: what would you miss if the app were gone?

| You would miss | Verdict | Loop |
|---|---|---|
| content to read, watch or hear | rebuild | feed |
| practice and review | rebuild | coach |
| an answer to a question or a decision | rebuild | guide |
| work done on your own files | companion | studio |
| sense made of your own records | companion | ledger |
| other people, live inventory, payments | network-bound | none |

**2. Blueprint.** One JSON file per app answers seven questions: the job, the unit, the sources, the stages, the memory, the rhythm, the feedback. It also states what stays in the app and what must be true before anything is delivered. Every optional tool has a written fallback, so a missing voice engine means a read-aloud page and not a failure.

**3. Scaffold.** `anyapp.py scaffold` writes a standalone skill: a `SKILL.md`, the blueprint, and two scripts.

- `app.py` is the memory. It keeps your profile, picks topics by Thompson sampling over your ratings, holds the outline of each series so an episode knows what came before it, runs spaced review on Leitner intervals of 1, 2, 4, 7, 15 and 30 days, computes period reviews for ledgers, and records every studio job with checksums.
- `kit.py` is the workshop. It makes speech with whichever engine is installed, single-file HTML pages (photos included), card images, slideshow video and rough cuts with ffmpeg, Anki decks, calendar files and podcast feeds. It also checks an edit or a translation against its source (numbers, length and agreed terms), puts photos in the order they were taken with blurred and look-alike shots marked, joins scanned pages into one PDF, checks a video watch plan's times against the transcript, and adds up a week of recipes into one shopping list.

State lives in `~/.anyapp/<id>/` on your machine. `app.py export` shows all of it and `app.py reset --yes` deletes it.

## How is it different from computer-use agents, MCP connectors and automation?

| Approach | What it does | Needs the app and your account? | Where it fits |
|---|---|---|---|
| Computer-use or browser agent | Clicks through the app's screens as you | Yes | Tasks that exist only inside the app |
| MCP server or connector | Calls the app's official interface | Yes, and the vendor has to ship one | Apps that have one: Notion, Gmail, Spotify, Amap |
| RPA, shortcuts, macros | Replays fixed steps | Yes | Clicks that never change |
| **AnyApp to Personal Agents** | Rebuilds the app's loop: makes the content, keeps the memory, runs the rhythm | **No** | Apps whose value is content, practice, a decision, or work on your own files |

The four are complements. This skill covers the apps the other three cannot reach or should not touch: no vendor connector, terms that forbid automation, or content that is better made new for one person than fetched.

## What do the terms mean?

- **Personal agent**: an AI agent that works for one person over time, with memory and tools. OpenClaw, Hermes Agent, Claude Code and Codex are hosts for one.
- **Agent skill**: a folder with a `SKILL.md` and scripts that teaches an agent one job. Hosts load it when a request matches.
- **Loop**: what an app does for you again and again. This project names five: feed, coach, studio, ledger, guide.
- **Blueprint**: one JSON file that describes an app's loop: the job, the unit, sources, stages, memory, rhythm and feedback.
- **Fit gate**: the check that decides whether an app can be rebuilt (`rebuild`, `companion`) or not (`network-bound`, `use-connector`).
- **Unit**: one finished thing the loop delivers: an episode, a practice session, a filed document, a weekly review, a guide.

## How do I install it?

**OpenClaw**

```bash
git clone https://github.com/yuzhang-zhong/AnyAPP-to-PersonalAgents
openclaw skills install ./AnyAPP-to-PersonalAgents/skills/anyapp-to-personalagents
```

**Hermes Agent**

```bash
hermes skills install yuzhang-zhong/AnyAPP-to-PersonalAgents/skills/anyapp-to-personalagents
```

**Claude Code**

```bash
claude plugin marketplace add yuzhang-zhong/AnyAPP-to-PersonalAgents
claude plugin install anyapp-to-personalagents@anyapp-to-personalagents
```

**Codex, Cursor, Gemini CLI and others**, with GitHub CLI 2.90 or later:

```bash
gh skill install yuzhang-zhong/AnyAPP-to-PersonalAgents anyapp-to-personalagents --agent codex --scope user
```

Or copy `skills/anyapp-to-personalagents/` into your agent's skills folder. Details per host are in [`references/hosts.md`](skills/anyapp-to-personalagents/references/hosts.md).

Then ask your agent: *"Turn Duolingo into a course for my Osaka trip"*, or *"把喜马拉雅变成我自己的播客电台"*.

## Can I use it without an agent?

Yes. The scripts are plain Python 3.9+ with no dependencies.

```bash
cd skills/anyapp-to-personalagents
python3 scripts/anyapp.py list                    # the 30 blueprints
python3 scripts/anyapp.py find "微信"              # excluded, with the reason
python3 scripts/anyapp.py show keep               # one blueprint, readable
python3 scripts/anyapp.py check ximalaya --have web   # which stages degrade on this machine
python3 scripts/anyapp.py scaffold ximalaya --out ~/skills   # write the standalone skill
```

## How do I add an app that is not listed?

```bash
python3 scripts/anyapp.py fit --value practice --connector no
python3 scripts/anyapp.py new my-app --name "My App" --loop coach --lang en --out my-app.json
# replace every TODO (validate names the fields that still hold one), then:
python3 scripts/anyapp.py validate my-app.json
python3 scripts/anyapp.py scaffold my-app.json --out ~/skills
```

[`references/method.md`](skills/anyapp-to-personalagents/references/method.md) walks through the seven questions with worked examples. [`references/blueprint.md`](skills/anyapp-to-personalagents/references/blueprint.md) documents every field. Pull requests with new blueprints are welcome; `python3 -m unittest discover -s tests` must pass.

## FAQ

**What is AnyApp to Personal Agents?**
An open-source agent skill, MIT licensed, that turns an app into a skill a personal agent runs. It ships 30 blueprints for widely used apps in China and the United States, and a generator that writes a standalone skill for each.

**Is there an MCP server for Ximalaya, Duolingo, Kindle, Keep or Bilibili?**
On 15 December 2026 we found no official MCP server or agent connector for any of the 30 apps in the catalog. That is the reason each one is in it. The check and its sources are in [docs/selection.md](docs/selection.md). Apps that do have one are listed as `use-connector`.

**Has it been tested?**
Yes, in three ways. 136 automated tests pass on Python 3.9 and 3.13. The skill and the generated skills load on OpenClaw 2026.12.12 and Hermes Agent 0.19.0 (checked again with version 2.19). And on 15 December 2026 three fresh agent sessions, given only the skill folder and a person's request, handled 8 requests: 5 reached a delivered first unit, 3 of them with real audio, and 3 were correctly refused or pointed to a connector. Those sessions reported eight problems; version 2.1 fixes all eight. A fourth fresh session then ran version 2.1 on two more requests, a bedtime meditation and an app outside the catalog, and what it found is fixed in 2.2. Version 2.3 fixes three more problems, found by walking through the three question-answering skills (Zhihu, Xiaohongshu, Netflix) by hand, and version 2.4 gives the Jianying skill a tool that checks a cut list and joins the rough cut, in place of ffmpeg commands written by the agent. Version 2.5 gives a podcast or lesson series a stored outline, so each episode knows which one it is and what came before. Version 2.6 adds `kit.py compare`, which lists the numbers and agreed terms that differ between an edit or a translation and its source, for the Grammarly, Google Translate and LinkedIn skills. Version 2.7 lets the Google Photos skill put the photos on its album page (2.6 pages could show none) and gives the CamScanner skill a way to join pages into one PDF. Version 2.8 checks the YouTube watch plan's cuts and timestamps against the transcript and the CamScanner index against the files that went in. Version 2.9 keeps depth per topic: "too hard" about a physics episode no longer makes the history episodes simpler. Version 2.10 builds the Xiachufang shopping list from the recipes themselves, with amounts added up and every recipe searched for the person's allergens. Version 2.11 imports a whole bank or card export into the Rocket Money ledger in one command, leaves out rows already recorded, and lists every row it skipped or could not read. Version 2.12 checks a Keep or Nike Run Club training plan against the week before: at most 10 percent more minutes, and no rise after a hard week or a missed session. Version 2.13 makes Anki and Kindle card imports list repeated cards, rows missing a side and answers that run too long. Version 2.14 finds Rocket Money subscriptions in the ledger itself: steady charges from one merchant, with the next charge date, the cost per year, price rises and charges that stopped. Version 2.15 adds up the Xiaohongshu guide's cost card from a price table and checks it against the budget. Version 2.16 turns Moji Weather's forecast notes into the day's decisions, refuses a forecast older than twelve hours and puts official warnings first. Version 2.17 removes he and she about the person from the Chinese text of 14 blueprints and makes `validate` refuse them. Version 2.18 checks Toutiao's morning paper for sources, report times, repeats and single-source stories before it is sent, and version 2.19 checks Zhihu's roundtable answers for named holders, opened sources and the kind of each disagreement. What went wrong and how each was fixed is in [docs/field-test.md](docs/field-test.md).

**Is this an automation tool that controls apps?**
No. It never signs in to, scrapes or automates an app. It makes new content from public sources and from files you provide.

**Does it copy content from Ximalaya, Dedao, Duolingo or the others?**
No. Paid and licensed content stays in the app. Each blueprint has a `stays_in_app` line that says what the agent does not replace.

**Can an agent use WeChat for me? Why is WeChat not supported?**
WeChat's value is the people on it. An agent cannot rebuild a network. The same holds for marketplaces, ride-hailing and payments.

**Why are Notion, Gmail, Spotify and Amap not in the catalog?**
They have official MCP servers or connectors. Use those. This catalog is for apps that agents cannot reach yet.

**Which personal agents does it work with?**
Any agent that loads Agent Skills folders. It was installed and loaded on OpenClaw 2026.12.12 and Hermes Agent 0.19.0, and it follows the Claude Code and Codex skill layouts.

**What does it need?**
Python 3.9 or later. Optional: a speech engine for audio, ffmpeg for video, Pillow for card images. Without them the skill delivers pages and text and says what changed.

**Where is my data?**
On your machine, in `~/.anyapp/`. The scripts make no network calls, with one exception you can turn off: if the optional `edge-tts` voice engine is installed, the script text is sent to Microsoft's speech service to be voiced. Set `ANYAPP_TTS_BACKENDS` to a local engine, or to `none`, to keep everything local.

## Project layout

```
skills/anyapp-to-personalagents/
  SKILL.md              the method the agent follows
  catalog/              30 blueprints, _excluded.json, _index.json
  references/           method, blueprint schema, hosts, catalog pages (en, zh)
  scripts/anyapp.py     list, find, show, fit, new, validate, check, scaffold, build
  scripts/runtime/      app.py (memory and rhythm), kit.py (renderers)
tests/                  136 tests, standard library only
docs/selection.md       evidence for the 30 apps and the exclusions
docs/flows/             60 workflow diagrams (30 apps, English and Chinese)
docs/apps/              one page per app
docs/field-test.md      what three fresh agent sessions did with the skill
docs/llms.txt           a plain-text map of the project for language models
tools/build_site.py     draws the diagrams and pages from the catalog
```

## How do I cite it?

Use [`CITATION.cff`](CITATION.cff), or: Zhong, Y. (2026). *AnyApp to Personal Agents* (version 2.19.0). https://github.com/yuzhang-zhong/AnyAPP-to-PersonalAgents

## License

MIT. App names are trademarks of their owners and are used only to describe what each blueprint rebuilds. This project is not affiliated with any of them.
