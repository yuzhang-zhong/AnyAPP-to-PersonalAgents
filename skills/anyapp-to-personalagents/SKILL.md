---
name: anyapp-to-personalagents
description: "Turn any app into a component of a personal agent, for one person. Instead of operating the app, the agent rebuilds what the app is for: it researches, writes, renders, remembers and delivers on a rhythm. Use when the user names an app and wants their own version of it, for example 'turn Ximalaya into my own podcast station', 'make me a Duolingo for my Osaka trip', '把喜马拉雅变成我自己的播客', '给我做一个只属于我的 Keep', or asks what their agent could do in place of an app. Ships 30 ready blueprints for widely used apps in China and the US, a fit gate that says when an app cannot be rebuilt (WeChat) or already has an official connector, and a generator that writes a standalone skill with memory, spaced review and feedback learning."
license: MIT
version: 2.25.0
---

# AnyApp to Personal Agents

An app is a loop: a job someone hires it for, a unit it hands over, sources, a recipe, memory, and a rhythm. A personal agent does not need to tap through the app. It can run the loop itself, for one person, and often do it better because it knows that person.

This skill does three things:

1. **Fit gate.** Decide whether an app can be rebuilt at all.
2. **Blueprint.** Describe the rebuilt loop: 30 are ready in `catalog/`, and any other app gets one from a skeleton.
3. **Scaffold.** Write a standalone skill for that app, with an engine that remembers, schedules and learns, then deliver the first result in the same turn.

Never sign in to, scrape or automate the app, and never copy its paid or licensed content. Everything is made new from public sources and from what the person gives you.

All commands below run from this skill's folder. `python3 scripts/anyapp.py --help` lists them. They print JSON.

## 1. Read the request

Find two things in what the person said: **the app**, and **what they want out of it**. "Turn Ximalaya into my own station about economics" names both. If they only name the app, take the job from the blueprint and say what you assumed. If they name no app ("what can you do instead of my apps?"), show the catalog: `python3 scripts/anyapp.py list --lang zh` or `--lang en`.

Answer in the person's language. Blueprints carry English and Chinese; pass `--lang zh` for a Chinese speaker.

## 2. Look the app up

```bash
python3 scripts/anyapp.py find "喜马拉雅"
```

`find` takes a name ("Ximalaya", "喜马拉雅") or what the app does ("podcast", "背单词"). Add `--lang zh` to read the results in Chinese. Every result has a `next` line; do what it says.

- **`matches`**: the app is listed. `python3 scripts/anyapp.py show ID --lang zh` prints the blueprint. Go to step 4.
- **`excluded`**: the app is left out on purpose. Tell the person the `reason` in one or two sentences and offer what `instead` says. When the verdict is `use-connector`, `how` says where to connect it. Do not build a copy.
- **`similar`**: the app is not listed, but these blueprints do the same kind of job. If you do not know the app, first find out what it does (ask, or look it up), then `python3 scripts/anyapp.py find "Headspace" --like meditation`. Use the nearest blueprint as it is when it fits what the person asked for; otherwise go to step 3 and model the new blueprint on it.
- **Nothing**: go to step 3.

## 3. Fit gate, for an app that is not listed

Ask one question: **what does the person get from this app that they would miss?**

| `--value` | The value is | Verdict | What to do |
|---|---|---|---|
| `content` | things to read, watch or hear | `rebuild` as a **feed** | make it for them, on a rhythm |
| `practice` | drills, lessons, cards, quizzes | `rebuild` as a **coach** | write the exercises, keep the schedule |
| `decision` | an answer, a recommendation, a plan | `rebuild` as a **guide** | research it and lay it out |
| `own-files` | work done on their own files | `companion` as a **studio** | do the work next to the app |
| `own-records` | sense made of what they log or export | `companion` as a **ledger** | review what they export or report |
| `people` | other people being there (chat, friends, sellers) | `network-bound` | cannot be rebuilt; say so |
| `inventory` | live supply: rides, rooms, stock, deliveries | `network-bound` | cannot be rebuilt; say so |
| `payments` | moving money | `network-bound` | must not be rebuilt; say so |
| `device` | hardware or sensors only the app reaches | `network-bound` | cannot be rebuilt; say so |

The order is fixed:

1. The value decides `rebuild`, `companion` or `network-bound`.
2. For `rebuild` and `companion`, check whether the app has an official connector or MCP server (its developer site, the host's connector directory). If it has one, the verdict becomes `use-connector`: connect that, and build only what the connector cannot do. If this host cannot connect it, say so with `--can-connect no`: the verdict falls back to `companion`, built on what the person pastes or exports, and you tell the person once that the connector is the better road when their host can use it.
3. `network-bound` stays `network-bound` even with a connector. The connector is then how the agent reaches the real people, stock or money (the result says so in `route`); it does not make the app rebuildable.

```bash
python3 scripts/anyapp.py fit --value practice --connector no
python3 scripts/anyapp.py fit --value own-records --connector yes --can-connect no --lang zh
python3 scripts/anyapp.py fit --values        # the nine values, one line each
```

For `rebuild` or `companion`, make a blueprint. Start from the nearest one that exists: `python3 scripts/anyapp.py list --loop LOOP` lists the finished blueprints of the loop `fit` named (or `python3 scripts/anyapp.py find "what the app does"`), then `python3 scripts/anyapp.py show NEAREST --json` shows one in full.

```bash
python3 scripts/anyapp.py new my-app --name "App Name" --loop coach --lang en --out /tmp/my-app.json
```

`--lang en` or `--lang zh` writes the blueprint in the person's language only, which halves the writing and drops the usage figure, since a blueprint for one person needs none; leave it out only for a blueprint meant for the shared catalog, which needs both languages and a sourced usage line. Replace every `TODO`; `python3 scripts/anyapp.py validate /tmp/my-app.json` names the fields that still hold one. `python3 scripts/runtime/kit.py formats` shows what the renderers can make (speech with timed pauses, pages, card images, slideshow video, rough cuts from a cut list, Anki decks, calendar files, podcast feeds), so the stages only promise what exists. A blueprint has one unit. An app that hands over two different things (a daily lesson and a weekly test) is two blueprints, or one blueprint whose second size is made on request with `app.py plan --size N`. `references/method.md` gives the seven questions to answer and `references/blueprint.md` explains each field. Then `python3 scripts/anyapp.py validate /tmp/my-app.json` until it is clean. Use the file path wherever a command below takes an ID.

Most apps are a mix. Rebuild the part that is content, practice, a decision or the person's own material, and name the part that stays in the app. Douyin's feed of other people's videos is network-bound; "explain one thing to me in a one-minute video every morning" is a feed you can build.

## 4. Check what this machine can do

```bash
python3 scripts/anyapp.py check ID --have WHAT_THIS_HOST_HAS --lang zh
```

Replace `WHAT_THIS_HOST_HAS` with the capabilities you, the agent, really have, joined by commas, from: `web` (search and fetch), `browser`, `vision`, `schedule`, `message`. For example `--have web` for an agent that can search but cannot schedule; leave `--have` out if you have none. The rest is probed (speech, ffmpeg, image drawing, OCR). The speech probe reads the environment it runs in, so run `check` in the same shell, with the same variables, that will later run `kit.py tts`.

- `runnable: false`: a required capability is missing. Say which one and stop.
- `needs_telling: true` with a `rhythm` entry: the blueprint runs on a schedule and nothing here can schedule. The result is not lower grade (`full_quality` is about the stages only), but the person must hear the sentence in `rhythm.say`.
- A stage with a `fallback`: the loop still runs with a lower-grade output. Tell the person in one line what will be different, for example "no voice engine here, so episodes come as read-aloud pages", and carry on.

## 5. Scaffold the app's own skill

```bash
python3 scripts/anyapp.py scaffold ID --out SKILLS_DIR --lang zh
```

`SKILLS_DIR` is where this host keeps skills, so the new skill is found next time (`references/hosts.md` lists the folder for OpenClaw, Hermes, Claude Code and Codex). If you cannot write there, use a folder in the workspace and tell the person where it is.

The result is a folder `my-ID/` with its own `SKILL.md`, the blueprint, and two scripts: `app.py` (profile, planning, series outlines, history, ratings, spaced review, ledger reviews, job records) and `kit.py` (speech, pages with photos, card images, slideshow video, rough cuts from a cut list, Anki decks, calendar files, podcast feeds, a check of an edit or a translation against its source, photos put in order with blurred and look-alike shots marked, scanned pages joined into one PDF, a check of a watch plan's times against its transcript, and a shopping list added up from recipes).

Each skill also carries a ranking engine borrowed from a large platform and cut down to one person: a recommender for a feed, a forgetting model for practice, a style bandit for a studio, anomaly alerts for a ledger, and learning to rank for a guide. The blueprint's `native` block tunes it the way the original app ranks things, such as Toutiao's news going stale in half a day. Stages form a graph: `plan` says which can run at the same time (`waves`), which run only when a condition holds (`only_when`) and which repeat until done (`repeat`). `app.py rank` orders candidates, `app.py pick ID` teaches it, `app.py engine` explains it, and `app.py graph` (or `anyapp.py graph ID` before scaffolding) prints the loop as a graph whose feedback edge runs back to the engine. Every workflow also has gates where the person confirms (`app.py gate`) and back edges where a later step sends work back to an earlier one (`app.py back`); a send-back that repeats becomes a lesson in the next brief. A taste gate asks while the person still changes what it proposes; when the brief says `ask: false`, say in the delivery what was assumed, and record a later correction with `app.py gate STAGE missed`.

If the person wants one result and no habit ("just this once"), or this host cannot run Python, skip the scaffold and run the blueprint by hand, as the next section says.

### Without Python

Every blueprint is plain JSON, so the loop runs without any script. Find the app in `references/catalog.md`, open `catalog/ID.json`, ask its `ask_once` questions and run its `stages` in order, keeping each `gate`, `back` edge and `fallback` as written. Where a stage names an `app.py` or `kit.py` command, do that work yourself and keep the state in one file, `~/.anyapp/ID/state.md`: the profile answers, the cards or history, ratings and a short log. In a coach loop, move each card through review intervals of 1, 2, 4, 7, 15 and 30 days: again means tomorrow, hard keeps the interval, good moves to the next and easy skips one. Tell the person once what this leaves out: the learned ranking and recall models, automatic due lists, and the renderers. `references/example-duolingo-osaka.md` shows a full first session done this way.

## 6. Run it now

Open the new `SKILL.md` and follow its **First run** section in this same turn:

1. Ask the blueprint's `ask_once` questions in one message. Accept "you choose" and pick sensible defaults. Skip a question the person has already answered.
2. Make and deliver the first unit. Setup is not a result; the person asked for the thing. Where the skill answers a question (a guide), hand the question to the engine with `python3 scripts/app.py plan --ask "THE QUESTION"`, so the brief carries it.
3. Ask for a rating from 1 to 5 when the blueprint's stages say to. The engine uses it for the next one. Where a blueprint says to ask nothing at delivery (a bedtime wind-down), follow the blueprint and ask the next day.

If the blueprint has a schedule and the host can schedule, set it up and say how to stop it. If the host cannot, say so; the skill then runs whenever the person asks, and `python3 scripts/app.py today` reports what is due.

## Rules that hold for every app

- **Make, do not take.** New content from public sources and the person's own material. No scraping, no sign-ins, no re-voicing or copying of the app's shows, courses, question banks or recipes.
- **Name sources** for facts, and say what could not be checked.
- **The person's files stay theirs.** Studio loops never change an input file. State lives in `~/.anyapp/<id>/`; say where it is, and that `app.py export` shows it and `app.py reset --yes` deletes it.
- **Nothing leaves without a yes.** These skills draft, plan and render. They do not post, send, pay, book or apply.
- **Health, money and law**: give information, not a diagnosis or advice to act on; stop and point to a professional on pain, distress or anything with legal weight.
- **Degrade out loud.** When a tool is missing, use the stage's fallback and say what changed.

## The 30 ready blueprints

`references/catalog.md` (English) and `references/catalog.zh.md` (中文) list each app with the behavior it becomes. A few:

| App | Becomes |
|---|---|
| Ximalaya 喜马拉雅 | a private podcast station: researched, written and voiced each morning, in series |
| Duolingo | a language course built from your own trip, job or show, with spaced review |
| Keep | a training log that plans next week from what you actually did |
| Xiaohongshu 小红书 | a one-person guide for one decision, as swipeable cards |
| Kindle | your highlights as themed notes and a review habit |
| Rocket Money | a subscriptions audit and monthly review from your own bank export |
| CamScanner 扫描全能王 | a pile of scans filed, named and indexed |

## More

- `references/method.md`: how to unbundle an app into a loop, with worked examples.
- `references/blueprint.md`: every blueprint field and the engine commands for each loop.
- `references/hosts.md`: install and skill folders per host.
- `catalog/_excluded.json`: apps left out, with the reason and the date checked.
