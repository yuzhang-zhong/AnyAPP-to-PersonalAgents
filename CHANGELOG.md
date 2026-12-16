# Changelog

What changed in each version of AnyApp to Personal Agents. [简体中文](CHANGELOG.zh-CN.md). How each fix was found and checked is in [docs/field-test.md](docs/field-test.md).

## 2.24.0 · 16 December 2026

- When to ask is now set by simulation. `tools/simulate.py` runs simulated people through all 30 workflows with the real runtime, 30,000 rounds per rule, and the rules below come from it. Method, assumptions and results: [docs/simulation.md](docs/simulation.md).
- A taste check now asks while you still change it: `plan` estimates how often you change the proposal from your recent answers and skips the question once at least 3 answers put it at 25% or below. 2.23 stopped after 3 approvals in a row, which in the simulation sent 22.4% of units out wrong; 2.24 sends 6.5%, and takes 42% less of your time per unit than 2.23 and a third less than asking every time.
- A skipped check is shown: the agent says in the delivery what it chose. A correction afterwards is recorded with the new answer `app.py gate STAGE missed`, counts double and brings the question back. Every tenth run asks anyway.
- Lessons are counted in runs, not days: a send-back that happens twice in the last 30 runs becomes a lesson and stays while it keeps happening now and then. Weekly and on-demand skills now learn, and send-backs fall by a third.
- The brief shows `change_chance` for each taste check.

## 2.23.0 · 16 December 2026

- Every workflow now has places where the person confirms and places where the work goes back. A blueprint stage can carry a `gate` (a `taste` check, which stops asking after three approvals in a row and asks again after an edit, or a `consent` check, which asks every time) and a `back` edge to an earlier stage with the condition that triggers it. All 30 blueprints have both, and `validate` requires them.
- New commands in every generated skill: `app.py gate STAGE ok|edit|no` and `app.py back FROM TO --reason`. The brief from `plan` says which gates to ask and why one is skipped, and a send-back that happens twice in 30 days comes back as a lesson for the earlier stage. `graph` draws confirm and back edges and reports the inner loops and the steps before you first see the work.
- App icons on the cards, the overview, the flow diagrams and every app page, from Simple Icons (CC0), with lettered tiles for the apps it does not cover.
- Fewer words on the diagrams: no step numbers, one line for the confirmation, a short label on each back edge, and the English versions carry no Chinese names.
- Fixes from the review of 2.22.0: practice ranks only cards that are due; anomaly alerts keep currencies and units apart, use only earlier entries as the baseline and call a price change only on a steady recurring charge; learned guide weights reset when the stated weights change; an option missing a hard limit is left out; `export` includes the engine, picks, gates and send-backs.
- Grey text on the diagrams and the project page now meets WCAG AA contrast, and the search box shows a visible focus ring.

## 2.22.0 · 16 December 2026

- One quiet palette for every diagram: warm paper, black ink and grey, with app names in a book serif. The five loop colours are gone; the loop name says which loop it is.
- Cards show the app's other name next to its region, so the title never collides with it, and steps spread across the whole card.
- The project page uses the same paper, ink and serif headings, with outlined buttons, a plain search line and folding FAQ answers.
- Every workflow is now modelled as a graph: rhythm and sources feed an engine, the engine drives the stages, the stages make the unit, the person reacts, and the reaction goes through memory back to the engine. `anyapp.py graph APP` and the generated skill's `app.py graph` print it as JSON, Mermaid or DOT, with the steps to feedback and any preferred capability that has no fallback.
- Every generated skill carries a ranking engine borrowed from a large platform and cut down to one person: a recommender for feeds (Thompson sampling, freshness, length fit, series continuation and an MMR re-rank for variety), half-life regression for practice, a style bandit for studios, robust anomaly alerts and price-change checks for ledgers, and learning to rank with hard limits for guides. New commands `rank`, `pick` and `engine`; `grade` now trains the recall model and `pick` trains the feed, studio and guide rankers.
- The flow diagrams draw the loop as a graph with the engine box and the feedback arc, and name the method and where it comes from. Cards show the engine in their top line and the feedback arc above the steps. App pages and the home page have a section on the algorithm behind each loop.

## 2.21.0 · 16 December 2026

- The README is about a third of its old length. It opens with badges and links, shows one example, then all 30 apps as a gallery of small workflow cards grouped by loop; install, how it works and the FAQ follow, with the FAQ folded.
- New diagram style for the overview, the 30 workflow diagrams and the new cards in `docs/cards/`: editorial type, hairlines, numbered steps and one quiet colour per loop, instead of coloured boxes and gradients.
- The project page has a proper first screen (headline, core goal, Install and GitHub buttons, the overview), a searchable card grid and a folded FAQ.
- `docs/llms-full.txt` holds the site map and all 30 app pages in English and Chinese, so a model can read the whole catalog in one fetch.

## 2.20.0 · 16 December 2026

- The README and the site open with the project's core goal, and the test history moved here from the README's FAQ.
- The site's home page has a visible FAQ with matching FAQPage structured data, the version, author and keywords; `llms.txt` has a key-facts block and the same FAQ.
- The `kit.py` section of the README lists every check the workshop runs, grouped by what it protects.
- Plugin metadata points to the repository's exact address.

## 2.19.0 · 15 December 2026

- `kit.py roundtable` checks a Zhihu roundtable answer: three or four positions, each with holders, evidence, an opened source and its weakest point; every dispute marked as facts, forecasts or values; what would change the answer; a recommendation only when asked for.

## 2.18.0

- `kit.py paper` checks Toutiao's morning paper before it is sent: sources and report times, stories older than 24 hours, single-source stories, repeats of recent editions, and teaser words in headlines.

## 2.17.0

- The Chinese text of 14 blueprints no longer calls the person he or she, and `validate` refuses it.

## 2.16.0

- `kit.py weather` turns Moji Weather's forecast notes into the day's decisions, refuses a forecast older than twelve hours and puts official warnings first.

## 2.15.0

- `kit.py costs` adds up the Xiaohongshu guide's cost card from a price table and checks it against the budget.

## 2.14.0

- `app.py recurring` finds Rocket Money subscriptions in the ledger: steady charges from one merchant, the next charge date, the cost per year, price rises and charges that stopped.

## 2.13.0

- Anki and Kindle card imports list repeated cards, rows missing a side and answers that run too long.

## 2.12.0

- `app.py progress` checks a Keep or Nike Run Club plan against the week before: at most 10 percent more minutes, and no rise after a hard week or a missed session.

## 2.11.0

- `app.py import` adds a whole bank or card export to the Rocket Money ledger, leaves out rows already recorded and lists every row it skipped.

## 2.10.0

- `kit.py shopping` builds the Xiachufang shopping list from the recipes, adds up amounts and searches every recipe for the person's allergens.

## 2.9.0

- Depth is kept per topic: "too hard" about one subject no longer makes the others simpler.

## 2.8.0

- The YouTube watch plan's cuts and timestamps are checked against the transcript, and the CamScanner index against the files that went in.

## 2.7.0

- Google Photos album pages show the photos; `kit.py photos` orders them and marks soft and look-alike shots; `kit.py pdf` joins scanned pages.

## 2.6.0

- `kit.py compare` lists the numbers and agreed terms that differ between an edit or a translation and its source.

## 2.5.0

- A podcast or lesson series has a stored outline, so each episode knows which one it is and what came before.

## 2.4.0

- `kit.py cut` checks a Jianying cut list and joins the rough cut.

## 2.3.0

- Fixes from walking through the question-answering skills (Zhihu, Xiaohongshu, Netflix) by hand.

## 2.2.0

- Fixes what a fourth fresh agent session found on a bedtime meditation and an app outside the catalog.

## 2.1.0

- Fixes the eight problems three fresh agent sessions found on eight requests; adds `llms.txt`.

## 2.0.0

- The skill is rebuilt around app loops (feed, coach, studio, ledger, guide), with 30 blueprints, a fit gate, a generator, a runtime with memory, and a workflow diagram per app.
