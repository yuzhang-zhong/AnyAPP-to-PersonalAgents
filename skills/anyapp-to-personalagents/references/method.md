# Method: unbundle the app into a loop

An app looks like screens. Underneath it is a loop that someone runs on the user's behalf. To rebuild it, answer seven questions. Each maps to a blueprint field.

| # | Question | Field | Ximalaya example |
|---|---|---|---|
| 1 | What job does the person hire the app for? | `job` | Fill commutes with audio that teaches something, without choosing what to play |
| 2 | What is one unit of what they get? | `unit` | One episode, audio, 12 minutes |
| 3 | Where does the raw material come from, without the app? | `sources` | Web research in primary sources; files the person hands over; the station's own history |
| 4 | What steps turn material into a unit? | `stages` | plan, research, write, check, voice, deliver |
| 5 | What must be remembered between units? | `state` | Subjects and weights, series so far, ratings, length and depth |
| 6 | When does it run? | `rhythm` | Every day at 07:00 |
| 7 | How does it learn what this person likes? | `feedback` | A 1 to 5 rating and a few words tune subjects, length and depth |

Then two honest lines:

- `stays_in_app`: what the agent does not replace. For Ximalaya: audiobooks, licensed shows, the hosts you follow.
- `checks`: what must be true before a unit is delivered. If you cannot test it, it is not a check.

## Pick the loop by the unit, not by the app's category

| Loop | The unit is | Engine gives you | Typical apps |
|---|---|---|---|
| **feed** | something fresh to consume | topic picking by weighted chance that follows ratings, a request queue, size and depth tuning | podcasts, news, video lessons, serial fiction, menus, puzzles |
| **coach** | a practice session | cards with spaced review (1, 2, 4, 7, 15, 30 days), a daily cap on new cards, streaks | languages, vocabulary, exam drills, homework help |
| **studio** | one finished artefact from the person's files | job records with checksums of inputs and outputs | scanning, editing, translation, photo albums, CVs |
| **ledger** | a review of what the person recorded | entries, period totals, change against the last period, goals | training logs, reading logs, spending |
| **guide** | one researched answer | briefs, history to build on, ratings | "which one", "how do I", "what do we watch" |

One app can hold two loops. Kindle is a store (network-bound) and a pile of highlights (a coach). Build the part that fits and name the rest.

## What makes a rebuilt loop better than the app

Write the blueprint so that at least two of these are true, or the person is better served by the app itself:

- **It starts from their life.** The Duolingo rebuild teaches the sentences for the trip they booked. The Baicizhan rebuild takes words from the paper they are reading.
- **It crosses sources the app cannot.** A morning paper that reads primary documents, not one publisher.
- **It has a point of view on quality.** Checks that the app's feed does not apply: every claim sourced, nothing repeated, the length they asked for.
- **It remembers across units.** Series that build, a canon file for a serial story, a style sheet for an editor.
- **It ends.** A deck of 30 cards they will finish, a shortlist of three, a 20-minute cut of a three-hour video.

## Capabilities and fallbacks

Write stages for the best case, then give every optional capability a fallback that still delivers something useful:

| Missing | A fallback that still delivers |
|---|---|
| `web` | work from the person's files and settled knowledge; open by saying nothing was freshly checked |
| `tts` | a read-aloud page with the script; say how to add a voice engine |
| `ffmpeg` | cards and a page in place of the video |
| `image` | a page in place of card images |
| `vision` | ask the person to type or paste the text; or local OCR |
| `schedule` | run on demand; `app.py today` says what is due |

A capability goes in `caps.required` only when no honest version of the unit exists without it. A studio loop requires `files`. Almost nothing else is required.

## Worked example: an app that is not in the catalog

"Make me my own Headspace."

1. Value: content to hear (guided sessions). Not other people, not inventory. Connector: none found. `fit --value content --connector no` gives `rebuild`, loop `feed`.
2. `new headspace --name Headspace --loop feed --out /tmp/headspace.json`.
3. Seven questions: job, wind down or focus in ten minutes; unit, one guided session, audio, 10 minutes; sources, published breathing and attention techniques, the person's own words about their day; stages, plan, write (slow, second person, long pauses marked), check, voice, deliver; state, which techniques helped, preferred voice and length; rhythm, daily at the time they name; feedback, rating plus "too fast" or "too long".
4. `stays_in_app`: the named teachers and courses. Safety line: this is relaxation, not treatment; on serious distress, point to a professional.
5. `validate`, `scaffold`, run the first session now.

## Worked example: an app that should be refused

"Turn WeChat into a skill."

Value: other people being there. `fit --value people` gives `network-bound`. Say: WeChat is its network, and an agent cannot rebuild that or act inside it. Offer what is real: draft a message for the person to send, or summarise a chat export they provide. Stop there.
