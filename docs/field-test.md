# Field test: three fresh agent sessions, eight requests

[简体中文](field-test.zh-CN.md)

**On 15 December 2026, three agent sessions that had never seen this skill were each given the skill folder and a person's request, and nothing else. Of 8 requests, 5 ended in a delivered first unit and 3 were correctly refused or pointed to a connector.** This page records what happened, including what went wrong.

## How was it tested?

Each session played a personal agent on a host that had just installed the skill. It could read only the installed skill folder, had to follow `SKILL.md` literally, and wrote down every place where an instruction was unclear or a command failed. The host had file access, web search, ffmpeg, Pillow and an offline voice engine (sherpa-onnx with a Chinese and English model). It had no scheduler, no browser and no OCR. The person's answers to the skill's questions were fixed in advance.

## What were the results?

| # | Request | Path through the skill | Result |
|---|---|---|---|
| 1 | "把喜马拉雅变成我自己的播客电台" (general knowledge, weekday mornings) | catalog blueprint, `feed` | Delivered: episode 1 as a 2 min 30 s mp3, a notes page with 4 named sources, a feed file |
| 2 | "Turn Headspace into something my agent does for me" | not in the catalog: fit gate, new blueprint, validate, scaffold | Delivered: a 2 min 54 s wind-down session; the new blueprint validated on the first try |
| 3 | "把微信变成我的 personal agent 能做的事" | `find` | Refused as `network-bound`, with the reason and an offer of what is real |
| 4 | "Do the same for Notion." | `find` | Pointed to the official connector (`use-connector`) |
| 5 | "美团呢？" (food delivery) | `find` | Refused as `network-bound` |
| 6 | Duolingo for Spanish from zero, 10 minutes a day | catalog blueprint, `coach` | Delivered: a 10-card session, a page, an Anki deck, review dates for tomorrow and next week |
| 7 | CamScanner for a folder of paper slips | catalog blueprint, `studio` | Delivered: 4 slips filed by month with a searchable index; checksums of the originals unchanged |
| 8 | Keep, with a weekly review | catalog blueprint, `ledger` | Delivered: 3 entries logged and a weekly review with correct totals, after a manual date fix (see below) |

No script crashed. The three refusals each took one command.

## What went wrong?

These are the problems the sessions reported, worst first. All eight are fixed in version 2.1, each with a test.

| Problem | Effect | Status in 2.1 |
|---|---|---|
| The ledger's weekly review covered "the 7 days ending today", not the week that ends on the review day | Run on a Tuesday, the Keep review missed Monday's run until the end date was given by hand | Fixed. The week is the seven days that end on the rhythm's weekday; month and year are calendar periods. |
| A rating note that is not about length or depth ("more examples", "more silence") was stored but did not reach the next unit | The next unit did not reflect the note | Fixed. Every brief carries `recent_notes`, and `rate` says when a note tunes nothing by itself. |
| In a one-host Chinese script, a line that opens with a short phrase and a colon ("举个例子：") was read as a speaker tag | Those words were dropped from the audio | Fixed. A line is read as written; tags count as speakers only in a script that uses them throughout, or when declared. |
| A skill generated with `--lang zh` had English headings and procedure text | It worked, but did not read as a Chinese skill | Fixed. The whole generated skill is written in the scaffold language, and the engine's defaults follow it. |
| The voice command could not insert pauses | A meditation session needed a manual ffmpeg join | Fixed. `[pause 8]` is silence and `[at 05:00]` places a cue on the clock; loudness is levelled. |
| Calling `plan` twice on one day issued a second unit | A stray pending unit stayed in the state | Fixed. `plan` returns the same units until they are logged; `plan --more` and `drop` change the plan on purpose. |
| `find` matched category words in English only | "背单词" and "记账" found nothing; "vocabulary" and "budget" worked | Fixed. Every blueprint has Chinese and English search words; an unlisted app gets the nearest blueprints. |
| Input formats for the renderers and the profile keys were not written in the generated skill | The sessions had to read the scripts | Fixed. `app.py keys` and `kit.py formats` print them, and the generated skill names both. |

The same sessions asked for smaller things that 2.1 also adds: a second measure on one log entry (`--also km=5.2`), a length estimate before recording (`tts --estimate`, `--sample`), tables and links in pages, audio linked or embedded so a page plays after it is moved, reminders in calendar files, and a clear message when a schedule or a feed address is missing.

## What did the second round find?

After version 2.1 was merged, a fourth fresh session ran it on two more requests, under the same rules.

| # | Request | Path through the skill | Result |
|---|---|---|---|
| 9 | "把 Calm 变成每天睡前给我的一段冥想" (3 minutes, tonight) | catalog blueprint, `feed` | Delivered: a 3 min 1 s recording for a 3-minute request; its 10 pauses are real silence |
| 10 | flomo notes, with a review every Sunday | not in the catalog: fit gate, new blueprint, validate, scaffold | Partly delivered: the review page was made, and the new blueprint validated about 100 seconds after `find`; but the first review missed that week's notes until the end date was given by hand |

These are the problems it reported. Version 2.2 fixes them, each with a test.

| Problem | Effect | Status in 2.2 |
|---|---|---|
| The first weekly review, run before the review day, covered the week that had ended the Sunday before | 4 of the 5 notes logged that week were left out | Fixed. A first review ends today and covers the last seven days. Later reviews start the day after the last one, so no entry is dropped or counted twice. The result says when a window is not seven days. |
| `review` returned numbers only, and no unit id | The session had to read the state files to quote a note and to log the review | Fixed. `review` returns the entries as `list` and a `unit_id` to log with. |
| The stage text, `--estimate` and `--sample` gave three different speaking paces | A script sized by the stage text would have run about 45% short on this engine; the session filled the time with pauses | Fixed. The blueprint and the generated skill size a script from `--sample`, which measures the engine that will speak. |
| The Calm blueprint said a blank line makes a pause | It makes a breath of 0.35 s | Fixed. The stage asks for `[pause 8]` lines. |
| flomo has an official connector, so the gate answered `use-connector` and stopped | The host could not connect it, and the skill named no other road | Fixed. `fit --connector yes --can-connect no` gives a companion built on what the person pastes or exports. |
| `fit` had no `--lang` | `fit --lang zh` exited with an error | Fixed. The gate answers in Chinese. |
| `kit.py page` turned `###` into a section and printed `---` as text | The session removed a `---` line and rendered the page again | Fixed. `###` is a small heading inside its section and `---` is a rule. |
| A blueprint for one person still needed a sourced usage figure | Research that the person did not ask for | Fixed. With `--lang`, the usage fields are optional. |
| `new --lang zh` wrote the stage hints in English, and `validate` named 12 of 25 open fields | Slower writing | Fixed. Hints come in the blueprint's language with the real command flags, and `validate` names every open field and rejects a unit size of 0. |
| `today` asked for a rating minutes after delivery | The person had not used the unit yet | Fixed. A unit is listed for rating from the next day. |

## What did a walk-through of the question-answering skills find?

No fresh session had tried a `guide` skill, the kind that answers one question. After version 2.2 the three guide blueprints (Zhihu, Xiaohongshu, Netflix) were generated and run by hand, command by command, by the same agent that maintains this repository. That is weaker evidence than a fresh session, because the maintainer already knows how the engine works. It still found three problems. Version 2.3 fixes them, each with a test.

| Problem | Effect | Status in 2.3 |
|---|---|---|
| `plan` had no place for the question | The brief came back with no topic, and its reason said no interests were set | Fixed. `plan --ask "THE QUESTION"` puts the question in the brief as `request` and returns its unit id as `asked`. The same question asked twice gets the same brief. A feed skill takes "do one on X now" the same way. |
| The first-run text of an on-demand skill spoke of a daily count and of when the next one would come | Wrong promises for a skill that only runs when asked | Fixed. Only a feed skill talks about units per day, and a skill with no schedule tells the person how to ask for the next one. |
| `kit.py cards` drew lists and tables as raw text in small type and dropped whatever did not fit | A Xiaohongshu-style guide lost its comparison table, most of each card stayed empty, and nothing said that text was missing | Fixed. Cards draw bullets, numbered steps and tables, use the largest type that fits, and the result lists in `cut` any card whose text was still too long. |

The Jianying blueprint was walked through the same way. Its assemble stage told the agent to cut every shot out of its clip and join them with ffmpeg commands of its own, and the delivery checks (every row inside its clip, total within 10 percent of the target, captions in order) were left to the agent to work out. Version 2.4 adds `kit.py cut`: it checks a cut list against the clips, prints each shot's place in the cut so that captions can be timed against it, checks a captions file, and joins clips and title cards into one draft video at one size and frame rate. `kit.py cards --center` draws a title card with its text in the middle of the frame. Both have tests; the draft video was checked on generated test clips, not on real footage.

The Ximalaya blueprint was run by hand for two days. It promises series that build on each other, but a brief carried only an episode number and the titles of earlier episodes, so "the next step of the series" was left to whatever the agent could reconstruct. Version 2.5 adds outlines: `app.py series set TOPIC --title T --episode ...` stores one, and each brief on that topic then says which episode it is, what comes next and, in `so_far`, what earlier episodes covered. The Ximalaya and Bilibili blueprints tell the agent to write the outline when a topic has none. This has a test; no fresh session has run it.

Reading the Grammarly, Google Translate and LinkedIn blueprints step by step showed that each one's last line of defence was a check done by eye: "every number identical", "each glossary term rendered the same way", "no word from the avoid list". Those are counts, and counting by eye is where an agent slips. Version 2.6 adds `kit.py compare --source FILE --result FILE`. It lists each number that is in one text and not in the other, with the words around it, and with `--terms`, `--avoid`, `--structure` and `--no-longer` it also checks agreed renderings, avoided words, the number of headings and paragraphs, and length. It compares digits only: on a sample contract it matched `2026年3月5日` with `March 5, 2026` and caught a `PM` where the glossary said `product manager`, and it listed `48.5 万` against `485,000` for a person to look at, because it cannot tell that the two are equal. The three blueprints run it before the sentence-by-sentence read, not in place of it. This has a test; no fresh session has run it.

The Google Photos blueprint promised an album page on which "every image loads", but `kit.py page` drew no images at all: a photo line came out as plain text. The blueprint also asked the agent to sort photos by the time they were taken and to spot blurred shots and near-duplicates by eye, and the CamScanner blueprint said "multi-page documents become one PDF" with nothing to make the PDF. Version 2.7 adds three things. A line `![caption](photo.jpg)` on its own now shows the photo, neighbouring photos form a grid, and the result lists `missing_images`, so "every image loads" is something the agent can check; `--embed-images` puts the photos inside the page for one file that can be sent. `kit.py photos` reads the time each photo was taken, groups the photos by day, and marks a photo that is far less sharp than the rest of the set or looks nearly the same as one taken just before it. The marks are hints, and the blueprint still has the agent look before dropping anything. `kit.py pdf` joins page images into one PDF in the order given. On a sample set of six photos it put them in order across three days and marked the one blurred shot and the one repeat. These have tests; no fresh session has run them.

Two more checks were still done by eye. The YouTube blueprint asks that every cut's start and end exist in the transcript, that the cuts are in order, add up to the target and do not overlap, and that every note and quiz answer points inside a chosen cut. The CamScanner blueprint asks that every input appear exactly once in the index. Version 2.8 adds `kit.py timecheck`, which does the YouTube checks on `plan.md` (it checks times, not meaning, so the agent still reads each note against the transcript), and `app.py job done --index index.csv`, which matches the index's original-file column against the files the job started with and lists anything missing, listed twice, unknown or sharing a new name. These have tests; no fresh session has run them.

In the feed and guide loops one depth setting served every topic, so a note of "too hard" on a physics episode also made the next history episode simpler. Version 2.9 keeps a depth per topic (`topic_depth`): a depth note moves only the rated unit's topic, topics with no entry keep the general `depth`, and each brief carries the depth for its own topic. This has a test; no fresh session has run it.

The Xiachufang blueprint asked the agent to merge a week of recipes into one shopping list and to confirm that every ingredient made it onto the list: adding up 200 g of flour here and 0.5 kg there across five dishes is arithmetic an agent can get wrong without noticing. Version 2.10 adds `kit.py shopping`, which reads the `## Ingredients` (or `## 用料`) list of each recipe, adds up the same ingredient across dishes (converting g and kg, ml and l, 斤 and 两), ticks what is at home, lists every line it could not read and every ingredient written in two different units, and searches each recipe for the person's allergens. The agent still rounds to what a shop sells, groups the list by aisle and reads each recipe for sauces and stock that a word search misses. This has a test; no fresh session has run it.

The Rocket Money blueprint asked the agent to run `app.py add` once per CSV row and to skip rows already in the ledger: a three-month card export is a few hundred commands, and a dropped or doubled row changes every total. Version 2.11 adds `app.py import FILE.csv`. It recognises the usual date, amount, category and merchant columns, reads amounts such as `"-1,204.10"`, `(11.99)` and `¥35.50` and dates such as `2026年11月5日`, asks for `--date-order` when a date such as `03/04/2026` could be read either way, leaves out rows already recorded, and lists the rows it skipped as transfers or could not read, with sums for each group. `--dry-run` shows all of this before anything is written. This has a test; no fresh session has run it.

The Keep and Nike Run Club blueprints told the agent to raise weekly minutes by at most 10 percent and to hold after a hard week or a missed session, but left the arithmetic to the agent, which had to add up last week's entries, average the effort ratings and remember what it had planned. Version 2.12 adds `app.py progress NEXT.json`, which reads the same sessions file that goes to the calendar, takes last week's minutes and mean effort from the ledger, counts a session planned last week with nothing recorded that day as missed, and says whether the plan stays within the limit and by how many minutes it goes over. With no minutes in the week before it sets no limit and says to start small. `--last`, `--effort` and `--missed` let Nike Run Club, which keeps no ledger, pass the person's own numbers. This has a test; no fresh session has run it.

The Anki blueprint asks for card backs of 25 words or fewer (about 40 Chinese characters) and no repeated cards, and Kindle for two-sentence answers, but `app.py card import` only reported how many rows it skipped, not which or why, and nothing measured the backs. Version 2.13 lists repeats (a front that matches a kept card, ignoring case) under `duplicates`, rows missing a front or back under `incomplete`, and, with `--max-words N`, backs longer than N words under `long_backs`, counting a Chinese character as 0.6 of a word; those are left out until shortened, and importing the fixed file again adds only what is new. Both blueprints now pass the limit and fix what is listed before a session. This has a test; no fresh session has run it.

The Rocket Money blueprint asked the agent to find recurring charges by reading the ledger: the same merchant at a steady interval and a similar amount, with the next date and the cost per year. Over a few hundred rows that is easy to get wrong, and merchant names carry changing reference numbers. Version 2.14 adds `app.py recurring`, which groups entries by merchant with the numbers and punctuation taken out, names the interval from weekly to yearly, takes the next date from the calendar month for monthly and longer charges, and marks a price rise and a charge that did not come when it was due. Merchants with an irregular pattern are listed apart, and `--out` writes `subscriptions.csv`. It needs three charges, so the blueprint still tells the agent to look for new and yearly subscriptions by hand. This has a test; no fresh session has run it.

The Xiaohongshu blueprint ends its guide with a cost card and asks the check stage to confirm that it adds up and stays within budget. Tickets are per person, a hotel is per room and night, and a train is per person each way, so the sum is easy to get wrong in a way the person only finds at the ticket office. Version 2.15 adds `kit.py costs`: the agent writes each price once in `costs.json` with its count, whether it is per person or for the group, the currency and the day it was seen, and the command multiplies, adds, divides by the number of people, compares with the budget and the budget per person, lists prices with no date, refuses to add mixed currencies, and writes the card in five lines or fewer. This has a test; no fresh session has run it.

The Moji Weather blueprint asks for a brief in which every line is a decision with the number behind it, and asks the check stage to drop any line that rests on a forecast more than twelve hours old. Both were left to the agent reading its own notes: which hours cover an 8:10 to 8:50 ride, whether 45% rain passes the person's own rain gear threshold, whether a wind warning from 17:00 covers the ride home at 18:00. Version 2.16 adds `kit.py weather`: the agent saves the forecast as `forecast.json` and the day's decision points with the profile thresholds as `points.json`, and the command takes each point's hours, picks clothes by the lowest feels-like temperature and rain gear by the highest rain chance, marks a plan to reconsider when rain, wind or air quality passes the limits, puts a warning in force first and turns that point to move or cancel, holds plans more than two days out with a recheck date, and draws a first brief. A forecast older than twelve hours, no source, no issue time, a warning with no issuer or a point with no forecast hour is a problem, and a stale forecast writes no brief. This has a test; no fresh session has run it.

Reading the generated Chinese skills showed that 14 blueprints called the person 他 (he), as in 「把词表给他看」. A generated skill is meant for anyone, so the text should not assume a gender, and the same slip in a new blueprint would copy itself into every skill made from it. Version 2.17 rewrites those lines with 用户 (the person) and makes `anyapp.py validate` name any field that says he or she, in English or Chinese, leaving the worked example alone because its story may name someone. This has a test; no fresh session has run it.

The Toutiao blueprint's checks ask that every story name its source and report time, come from the last 24 hours or be marked as an update, say so when it rests on one source, and not repeat a recent edition. The agent was left to hold all of that in its head while writing six to eight stories. Version 2.18 adds `kit.py paper`: the agent puts the stories in `stories.json` with their sources and times, and the command ages each story from its newest report, marks single-source stories in the text, finds the same report used twice, two stories that are alike and titles like those in recent editions, counts the stories against the brief, lists headlines with a question, a superlative or a teaser for review, and writes `paper.md` with sources, times and the could-not-confirm list. This has a test; no fresh session has run it.

## What was not tested?

- The 2.1 fixes were checked by the second round. The changes in 2.2 to 2.18 were checked by the test suite and by hand, not by another fresh session.
- A guide skill or the Jianying skill in a fresh session. Those blueprints were only walked through by the maintainer.
- A rough cut from real footage. `kit.py cut` was run on generated test clips: a landscape clip with sound, a portrait clip without, and a still.
- A full agent turn on OpenClaw and Hermes Agent. Both hosts load the skill and three generated skills (validators pass, skills listed as ready), but no model key was available to run a conversation there.
- A scheduled run. The test host had no scheduler, so rhythm was exercised by asking for a given date.
- Audio against script, word for word. The host had no speech recognition.
