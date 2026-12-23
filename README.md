<div align="center">

# AnyApp to Personal Agents

**Turn any app into a component of your personal agent.**<br>
Name an app and your agent makes its own version for you. It does the research, writes, records the audio, remembers what you liked and delivers on your schedule. There are 30 worked examples from China and the United States, from Ximalaya to Duolingo.

[![Agent Skill](https://img.shields.io/badge/Agent_Skill-SKILL.md-1c1917?style=flat-square)](skills/anyapp-to-personalagents/SKILL.md)
[![Version 2.25.0](https://img.shields.io/badge/version-2.25.0-3451b2?style=flat-square)](CHANGELOG.md)
[![Tests](https://github.com/yuzhang-zhong/AnyAPP-to-PersonalAgents/actions/workflows/test.yml/badge.svg)](https://github.com/yuzhang-zhong/AnyAPP-to-PersonalAgents/actions/workflows/test.yml)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B,_no_dependencies-2f6f4f?style=flat-square)](#use-it-without-an-agent)
[![MIT license](https://img.shields.io/badge/License-MIT-78716c?style=flat-square)](LICENSE)
[![Open Source in this Town](https://opensource-inthistown.com/badge/in-this-town.svg)](https://opensource-inthistown.com/#anyapp)

**[Project page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/)** · [Try it](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/try.html) · [The 30 workflows](#30-apps-30-workflows) · [Install](#install) · [Changelog](CHANGELOG.md)

**English** · [简体中文](README.zh-CN.md)

</div>

<p align="center"><img src="docs/overview.svg" width="100%" alt="AnyApp to Personal Agents: name an app, get a blueprint and your own skill; you confirm where your taste matters, and every redo becomes a lesson. All 30 apps grouped into five loops: feed, coach, studio, ledger and guide."></p>

**Core goal:** a personal agent with this one skill installed can take any app you name and hand you that app's result, made for you, in the same conversation. It works from public sources and your own files, so it never needs your account in the app.

## One example

> *"Turn Ximalaya into my own station: 20 minutes every morning on behavioral economics and how chips are made."*

Your agent finds the Ximalaya blueprint, asks four questions once (subjects, when you listen, one host or two, which language) and writes a new skill, `my-ximalaya`. Then it makes the first episode right away. It plans the series, reads primary sources, writes a script meant to be heard, checks each claim against its notes, records it and sends you the audio with show notes. You rate it from 1 to 5, and tomorrow's episode takes the rating into account. Ximalaya's own shows stay on Ximalaya; your agent writes new ones.

<a name="what-does-each-app-look-like-as-a-workflow"></a>

## 30 apps, 30 workflows

<!-- flows:start -->
Each card is one app drawn as the workflow your agent runs. Steps stacked in one column run at the same time. A ring is where you confirm, a hollow dot runs only sometimes, a curled arrow repeats, and a dashed arc sends work back. Click a card for the full graph.

**Feed loop** · something new, made for you, on a rhythm · 11 apps

<p>
  <a href="docs/apps/bilibili.md"><img src="docs/cards/bilibili.svg" width="32%" alt="Bilibili as a personal agent workflow: Plan → Research → Script → Check → Draw → Voice → Cut → Deliver"></a>
  <a href="docs/apps/dedao.md"><img src="docs/cards/dedao.svg" width="32%" alt="Dedao as a personal agent workflow: Plan → Research → Write → Check → Card → Voice → Deliver → Next"></a>
  <a href="docs/apps/fanqie.md"><img src="docs/cards/fanqie.svg" width="32%" alt="Fanqie Novel as a personal agent workflow: Plan → Write → Check → Canon → Voice → Deliver"></a>
  <a href="docs/apps/moji-weather.md"><img src="docs/cards/moji-weather.svg" width="32%" alt="Moji Weather as a personal agent workflow: Plan → Day → Forecast → Decide → Write → Check → Heads up → Deliver"></a>
  <a href="docs/apps/toutiao.md"><img src="docs/cards/toutiao.svg" width="32%" alt="Toutiao as a personal agent workflow: Plan → Gather → Trending → Select → Write → Check → Deliver"></a>
  <a href="docs/apps/xiachufang.md"><img src="docs/cards/xiachufang.svg" width="32%" alt="Xiachufang as a personal agent workflow: Plan → Research → Write → Check → Shop → Render → Deliver"></a>
  <a href="docs/apps/ximalaya.md"><img src="docs/cards/ximalaya.svg" width="32%" alt="Ximalaya as a personal agent workflow: Plan → Research → Write → Check → Notes → Voice → Deliver"></a>
  <a href="docs/apps/calm.md"><img src="docs/cards/calm.svg" width="32%" alt="Calm as a personal agent workflow: Listen → Care → Plan → Write → Check → Voice → Deliver"></a>
  <a href="docs/apps/google-news.md"><img src="docs/cards/google-news.svg" width="32%" alt="Google News as a personal agent workflow: Plan → Gather → Compare → Alert → Write → Check → Deliver"></a>
  <a href="docs/apps/nike-run-club.md"><img src="docs/cards/nike-run-club.svg" width="32%" alt="Nike Run Club as a personal agent workflow: Plan → Easy → Guidance → Script → Voice → Deliver → Adapt"></a>
  <a href="docs/apps/nyt-games.md"><img src="docs/cards/nyt-games.svg" width="32%" alt="NYT Games as a personal agent workflow: Plan → Build → Verify → Solve → Render → Deliver"></a>
</p>

**Coach loop** · practice that remembers what you got wrong · 6 apps

<p>
  <a href="docs/apps/baicizhan.md"><img src="docs/cards/baicizhan.svg" width="32%" alt="Baicizhan as a personal agent workflow: Intake → Cards → Picture → Verify → Session → Wrap"></a>
  <a href="docs/apps/jiakaobaodian.md"><img src="docs/cards/jiakaobaodian.svg" width="32%" alt="Jiakaobaodian as a personal agent workflow: Syllabus → Intake → Plan → Mock → File → Wrap"></a>
  <a href="docs/apps/zuoyebang.md"><img src="docs/cards/zuoyebang.svg" width="32%" alt="Zuoyebang as a personal agent workflow: Read → Solve → Hints → Explain → File → Review"></a>
  <a href="docs/apps/duolingo.md"><img src="docs/cards/duolingo.svg" width="32%" alt="Duolingo as a personal agent workflow: Intake → Verify → Plan → Session → Speak → Wrap"></a>
  <a href="docs/apps/kindle.md"><img src="docs/cards/kindle.svg" width="32%" alt="Kindle as a personal agent workflow: Intake → Notes → Digest → Cards → Plan → Session → Wrap"></a>
  <a href="docs/apps/anki.md"><img src="docs/cards/anki.svg" width="32%" alt="Anki as a personal agent workflow: Outline → Cards → Verify → Session → Export → Wrap"></a>
</p>

**Studio loop** · your own files turned into finished work · 7 apps

<p>
  <a href="docs/apps/camscanner.md"><img src="docs/cards/camscanner.svg" width="32%" alt="CamScanner as a personal agent workflow: Intake → Read → Sort → File → Index → Check → Deliver"></a>
  <a href="docs/apps/jianying.md"><img src="docs/cards/jianying.svg" width="32%" alt="Jianying as a personal agent workflow: Intake → Log → Captions → Cards → Cut → Assemble → Deliver"></a>
  <a href="docs/apps/google-photos.md"><img src="docs/cards/google-photos.svg" width="32%" alt="Google Photos as a personal agent workflow: Intake → Choose → Caption → Page → Video → Deliver"></a>
  <a href="docs/apps/google-translate.md"><img src="docs/cards/google-translate.svg" width="32%" alt="Google Translate as a personal agent workflow: Intake → Terms → Translate → Verify → Check → Deliver"></a>
  <a href="docs/apps/grammarly.md"><img src="docs/cards/grammarly.svg" width="32%" alt="Grammarly as a personal agent workflow: Intake → Edit → Verify → Check → Deliver → Learn"></a>
  <a href="docs/apps/linkedin.md"><img src="docs/cards/linkedin.svg" width="32%" alt="LinkedIn as a personal agent workflow: Intake → Match → Employer → Write → Prep → Check → Deliver"></a>
  <a href="docs/apps/youtube.md"><img src="docs/cards/youtube.svg" width="32%" alt="YouTube as a personal agent workflow: Fetch → Intake → Map → Cut → Notes → Quiz → Deliver"></a>
</p>

**Ledger loop** · your records, reviewed on a rhythm · 3 apps

<p>
  <a href="docs/apps/keep.md"><img src="docs/cards/keep.svg" width="32%" alt="Keep as a personal agent workflow: Capture → Review → Write → Guidance → Render → Deliver"></a>
  <a href="docs/apps/goodreads.md"><img src="docs/cards/goodreads.svg" width="32%" alt="Goodreads as a personal agent workflow: Capture → Record → Review → Write → Next → Deliver"></a>
  <a href="docs/apps/rocket-money.md"><img src="docs/cards/rocket-money.svg" width="32%" alt="Rocket Money as a personal agent workflow: Capture → Recurring → Review → Write → Cancel notes → Deliver"></a>
</p>

**Guide loop** · a decision researched and argued for you · 3 apps

<p>
  <a href="docs/apps/xiaohongshu.md"><img src="docs/cards/xiaohongshu.svg" width="32%" alt="Xiaohongshu as a personal agent workflow: Clarify → Research → Rank → Write → Check → Render → Deliver"></a>
  <a href="docs/apps/zhihu.md"><img src="docs/cards/zhihu.svg" width="32%" alt="Zhihu as a personal agent workflow: Clarify → Research → Steelman → Write → Check → Deliver"></a>
  <a href="docs/apps/netflix.md"><img src="docs/cards/netflix.svg" width="32%" alt="Netflix as a personal agent workflow: Tonight → History → Candidates → Write → Check → Deliver → Watched"></a>
</p>
<!-- flows:end -->

What each app becomes, with an example request, is in the [catalog table](skills/anyapp-to-personalagents/references/catalog.md). Why these 30, with usage figures and the connector check, is in [docs/selection.md](docs/selection.md).

Examples: [personal podcast (Ximalaya)](docs/apps/ximalaya.md), [trip-specific language course (Duolingo)](docs/apps/duolingo.md), [Kindle highlights to flashcards](docs/apps/kindle.md), [training log and next-week plan (Keep)](docs/apps/keep.md).

Machine-readable: [llms.txt](docs/llms.txt) · [llms-full.txt](docs/llms-full.txt).

**Left out on purpose.** 39 apps are listed as out of scope in [`_excluded.json`](skills/anyapp-to-personalagents/catalog/_excluded.json), each with a reason and a source. `network-bound` apps are worth something because of other people, live stock or payments (WeChat, Taobao, Uber). `use-connector` apps already have an official MCP server or connector (Notion, Gmail, Spotify, Amap). If you ask for WeChat, the skill tells you why it can't help and offers what it can: a drafted message, or a summary of a chat export you provide.

<a name="how-do-i-install-it"></a>

## Install

| Host | Command |
|---|---|
| OpenClaw | `git clone` this repository, then `openclaw skills install ./AnyAPP-to-PersonalAgents/skills/anyapp-to-personalagents` |
| Hermes Agent | `hermes skills install yuzhang-zhong/AnyAPP-to-PersonalAgents/skills/anyapp-to-personalagents` |
| Claude Code | `claude plugin marketplace add yuzhang-zhong/AnyAPP-to-PersonalAgents`, then `claude plugin install anyapp-to-personalagents@anyapp-to-personalagents` |
| Codex, Cursor, Gemini CLI | `gh skill install yuzhang-zhong/AnyAPP-to-PersonalAgents anyapp-to-personalagents --agent codex --scope user` (GitHub CLI 2.90+) |
| Any other host | copy `skills/anyapp-to-personalagents/` into its skills folder |

Then ask: *"Turn Duolingo into a course for my Osaka trip"*, or *"把喜马拉雅变成我自己的播客电台"*. Notes per host are in [`references/hosts.md`](skills/anyapp-to-personalagents/references/hosts.md).

## How it works

1. **Fit gate.** One question decides: what would you miss if the app were gone? If it's content, practice or a decision, the answer is `rebuild`. If it's work on your own files or records, it's `companion`. If it's other people, stock or payments, it's `network-bound`, and the skill turns it down.
2. **Blueprint.** One JSON file per app answers seven questions: the job, the unit, the sources, the stages, the memory, the rhythm and the feedback. It also says what is better left to the app. Every optional tool has a fallback: with no voice engine, you get a page to read instead.
3. **A graph, not a checklist.** Each workflow has its own shape. In Toutiao, gathering your topics and reading the trending list happen side by side. Calm adds a care step only when a session points to something heavier. Anki repeats a review round until the due cards are done. Sources feed an engine, the engine writes a brief, the stages make one unit, you react, and your reaction steers the next brief. `anyapp.py graph ximalaya --format mermaid` draws it.
4. **The app's own algorithm, scaled down to one person.** Each loop has an engine taken from large platforms, and each app tunes that engine after its own ranking idea: Toutiao's interest tags make news go stale in half a day, Bilibili's series boost keeps you on a collection, Duolingo's half-life regression sets how often words come back.

   | Loop | Engine | Borrowed from |
   |---|---|---|
   | Feed | Recall, score, explore, re-rank (Thompson sampling, freshness decay, MMR) | YouTube, TikTok, Toutiao |
   | Coach | Half-life regression on every card, trained by each grade | Duolingo, Anki |
   | Studio | A bandit over style choices, trained by your stars | CapCut templates, ad creative tests |
   | Ledger | Robust z-scores per merchant, price-change and trend alerts | Bank and budgeting apps |
   | Guide | Weighted criteria with hard limits; weights learned from what you pick | Airbnb and Booking search |

5. **You stay in charge.** Each workflow stops for you where your taste matters, like the series outline or which roles to apply for. Once you've accepted a choice a few times, it stops asking, tells you what it assumed, and starts asking again as soon as you correct it. Anything that sends, shares or cancels asks every time. When a later step sends work back to an earlier one, such as a check that finds an unsourced claim, `app.py back` records it. If the same send-back happens twice in 30 runs, it becomes a lesson in the next brief, so the earlier step gets it right first time. These rules were tuned on [30,000 simulated rounds](docs/simulation.md).
6. **Your own skill.** `anyapp.py scaffold` writes a standalone skill with two scripts. `app.py` is the memory and the engine: your profile, series outlines, spaced review, period reviews, and `rank`, `pick`, `engine`, `gate`, `back` and `graph`. `kit.py` is the workshop: speech, pages, cards, video, Anki decks, calendars, feeds and PDFs, plus checks that run before anything is delivered (facts against sources, numbers that must add up, your own files in order).

State lives in `~/.anyapp/<id>/` on your machine. `app.py export` shows all of it and `app.py reset --yes` deletes it.

| Approach | Needs the app and your account? | Where it fits |
|---|---|---|
| Computer-use or browser agent | Yes | Tasks that exist only inside the app |
| MCP server or connector | Yes, and the vendor has to ship one | Notion, Gmail, Spotify, Amap |
| **AnyApp to Personal Agents** | **No** | Apps whose value is content, practice, a decision, or work on your own files |

## Use it without an agent

The scripts are plain Python 3.9+ with no dependencies.

```bash
cd skills/anyapp-to-personalagents
python3 scripts/anyapp.py list                              # the 30 blueprints
python3 scripts/anyapp.py find "微信"                        # excluded, with the reason
python3 scripts/anyapp.py check ximalaya --have web         # which stages degrade here
python3 scripts/anyapp.py graph ximalaya --format mermaid   # the loop as a graph
python3 scripts/anyapp.py scaffold ximalaya --out ~/skills  # write the standalone skill
```

To add an app that is not listed, run `anyapp.py fit`, then `anyapp.py new`, fill in the blueprint, `validate` it and `scaffold` it. [`references/method.md`](skills/anyapp-to-personalagents/references/method.md) walks through the seven questions and [`references/blueprint.md`](skills/anyapp-to-personalagents/references/blueprint.md) documents every field. Pull requests with new blueprints are welcome.

## FAQ

<details>
<summary><b>What is AnyApp to Personal Agents?</b></summary>

An open-source agent skill, MIT licensed, that turns an app into a component of a personal agent. It ships 30 blueprints for widely used apps in China and the United States, and a generator that writes a standalone skill for each.
</details>

<details>
<summary><b>Which apps are a good fit?</b></summary>

Apps whose value is something made for you or done with your own material: content to read, watch or hear (Ximalaya, Toutiao, Calm), practice that remembers your mistakes (Duolingo, Anki, Jiakaobaodian), a decision researched for you (Zhihu, Xiaohongshu, Netflix), work on your own files (CamScanner, Jianying, Google Photos) and records reviewed on a rhythm (Keep, Rocket Money). They often feel local but need research, writing and several steps.
</details>

<details>
<summary><b>Is there an MCP server for Ximalaya, Duolingo, Kindle, Keep or Bilibili?</b></summary>

On 15 December 2026 we found no official MCP server or agent connector for any of the 30 apps in the catalog. That is why each one is in it. Apps that do have one are listed as `use-connector`.
</details>

<details>
<summary><b>Does it control the app or copy its content?</b></summary>

No. Your agent works from public sources and files you provide, and paid or licensed content stays in the app. Each blueprint has a `stays_in_app` line listing what the app still does better. The skills do not post, send, pay, book or apply for you.
</details>

<details>
<summary><b>Why is WeChat not supported?</b></summary>

People use WeChat because their contacts are there, and an agent can't rebuild that. Marketplaces, ride-hailing and payments are left out for the same reason.
</details>

<details>
<summary><b>Which personal agents does it work with, and has it been tested?</b></summary>

Any agent that loads Agent Skills folders. It loads on OpenClaw 2026.12.12 and Hermes Agent 0.19.0 and follows the Claude Code and Codex layouts. 161 tests run on Python 3.9 and 3.13 on every change, and fresh agent sessions given only the skill folder handled ten requests, as written up in the [field test](docs/field-test.md).
</details>

<details>
<summary><b>What does it need, and where is my data?</b></summary>

Python 3.9 or later for the generated skill. An agent that cannot run Python can still follow any blueprint by hand, with the state kept in one Markdown file; [this Osaka language course](skills/anyapp-to-personalagents/references/example-duolingo-osaka.md) shows what that looks like. A speech engine, ffmpeg and Pillow are optional. Without them you get pages and text, and the agent tells you what it left out. Your data stays in `~/.anyapp/`. The scripts make no network calls, except that the optional `edge-tts` engine sends script text to Microsoft's speech service; set `ANYAPP_TTS_BACKENDS` to a local engine or `none` to avoid that.
</details>

## Project layout

```
skills/anyapp-to-personalagents/   the skill: SKILL.md, catalog/ (30 blueprints), references/, scripts/
tests/                             161 tests, standard library only
docs/                              project page, the try-it page, per-app pages, diagrams and cards, llms.txt, llms-full.txt
tools/build_site.py                draws the diagrams and pages from the catalog
tools/simulate.py                  runs simulated people through the 30 workflows (docs/simulation.md)
```

## Cite and license

Cite with [`CITATION.cff`](CITATION.cff), or: Zhong, Y. (2026). *AnyApp to Personal Agents* (version 2.25.0). https://github.com/yuzhang-zhong/AnyAPP-to-PersonalAgents

MIT. App names and icons are trademarks of their owners and are used only to say which job each blueprint rebuilds. This project is not affiliated with any of them. Icons come from [Simple Icons](https://simpleicons.org/) (CC0), [Arcticons](https://github.com/Arcticons-Team/Arcticons) (CC BY-SA 4.0) and [Tabler Icons](https://tabler.io/icons) (MIT).
