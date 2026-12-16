# Blueprint schema v2

A blueprint is one JSON file that describes the loop behind one app, rebuilt for one person.
`anyapp.py new ID --name NAME --loop LOOP --out FILE` writes a skeleton, in both languages for
the catalog or in one with `--lang en` or `--lang zh`. Replace every `TODO`, then run
`anyapp.py validate FILE`, which names the fields that still hold one. This page lists every field and the exact rules that
`validate` enforces. `anyapp.py show ximalaya --json` prints a complete example.

## Text fields

A text field is either a non-empty string, or an object that has both `en` and `zh`, each a
non-empty string. Write both languages. The engine shows the person's language and falls back
to `en`. A blueprint that still contains the letters `TODO` anywhere, in any field, fails.
The text never says he or she (他, 她) about the person or anyone else whose gender it does not
know: write the person, they, 用户 or 对方. `validate` names any field that does; the worked
`example` is left alone, since its story may name someone.

## Fields

| Field | Rule | What it is for |
|---|---|---|
| `schema` | must be `2` | schema version |
| `id` | lowercase words joined by hyphens (`^[a-z0-9]+(?:-[a-z0-9]+)*$`); in the catalog the file name must be `<id>.json` | names the state folder `~/.anyapp/<id>/` and the default skill name `my-<id>` |
| `app.name` | non-empty string | the app's usual name |
| `app.name_local` | optional string or `null`, not checked | local name, used by `find` and in titles |
| `app.aliases` | optional list of strings, not checked | other spellings that `find` should match |
| `app.region` | `CN`, `US` or `GLOBAL` | where most of its users are |
| `app.category` | non-empty string | a few words, for example `audio and podcasts` |
| `app.usage` | text | a usage figure with its date, or a plain statement that none is published. Optional when the blueprint sets `lang` (written for one person) |
| `app.usage_source` | non-empty string | a URL, or `not disclosed`. Optional with `lang`, like `app.usage` |
| `app.connector` | text | whether an official connector or MCP server exists |
| `app.checked` | `YYYY-MM-DD` | the day the usage and connector facts were checked |
| `verdict` | `rebuild` or `companion` | `rebuild`: the agent makes the value itself. `companion`: the agent works on the person's own files or records next to the app |
| `loop` | `feed`, `coach`, `studio`, `ledger` or `guide` | which engine behavior the skill uses (see below) |
| `job` | text | what people use the app for, in one sentence |
| `behavior` | text | what the agent does instead. Start with a verb. It opens the generated skill description |
| `stays_in_app` | text | what the skill does not replace |
| `unit.name` | text | one delivered thing: episode, session, review |
| `unit.format` | `audio`, `video`, `page`, `cards`, `deck`, `text`, `file`, `image`, `calendar` or `table` | the final form of a unit |
| `unit.size` | `min`, `default`, `max` are numbers with min <= default <= max; `unit` is a non-empty string such as `minutes` | the default size and the limits that feedback may never cross |
| `ask_once` | list of 2 to 5 text items | questions for the first run only |
| `sources` | list of at least 1 text item | where material may come from |
| `caps.required` | list of capability names; must include `write` | without these the skill cannot run |
| `caps.preferred` | list of capability names; none may also be in `required` | better with these, still runs without |
| `stages` | list of 3 to 8 objects | the work, in order (see Stages) |
| `state.profile` | object (may be empty) | defaults copied into the person's profile on first run |
| `state.arms` | optional list of slugs | extra things to learn from ratings, for example `style` |
| `rhythm.trigger` | `schedule`, `on-demand` or `event` | when the loop runs |
| `rhythm.default` | text, required when the trigger is `schedule` | the default timing, for example `daily 07:00` |
| `feedback.signal` | text | what the person is asked for after a unit |
| `feedback.tunes` | non-empty list (write text items) | what that signal changes |
| `checks` | list of 2 to 6 text items | tests a unit must pass before delivery |
| `example.ask` | text | a request a person would type. It closes the generated skill description |
| `example.result` | text | what they get back |

The generated description is cut at 1000 characters. `<` and `>` are removed from it and `"`
becomes `'`, so keep `behavior` and `example.ask` short and free of those characters.

## Stages

Each stage is an object:

- `id`: a slug, unique in the blueprint.
- `do`: text. One instruction to the agent. Name the exact `app.py` or `kit.py` command when there is one.
- `needs`: optional list of capability names. Every name must appear in `caps.required` or `caps.preferred`.
- `fallback`: an object keyed by capability name. Every key must be in this stage's `needs`, and every
  value is text. A need that is in `caps.preferred` must have a fallback. A need that is in
  `caps.required` does not need one.

A fallback says what to do without the tool and what to tell the person. It must still produce a unit.

A blueprint has 3 to 10 stages. They form a graph, not a list:

- `after`: optional list of earlier stage ids that must finish before this one starts. Leave it out to follow
  the stage before. Two stages with the same `after` can run at the same time (`plan` returns `waves` when any
  wave holds more than one stage). `[]` makes a stage a starting point.
- `when`: optional text. The stage runs only when this holds; otherwise it is skipped and the stages after it go
  on. At least one stage must run every time.
- `repeat`: optional `{"until": text, "max": 2..8}`. The stage runs again until the condition holds, at most
  `max` rounds, such as research that keeps going until every claim has a source.

Every blueprint has at least one gate and at least one back edge:

- `gate`: where the person confirms before the work goes on. `{"kind": "taste" | "consent", "ask": text}`.
  A `taste` gate is for a matter of judgement (the series outline, which photos to keep, which roles to apply
  for). It asks until the person rarely changes the proposal: `plan` estimates that chance from their recent
  answers (newer answers count more) and skips the question once at least 3 answers put it at 15% or below.
  A skipped gate is still shown: the agent says in the delivery what it chose, and when the person corrects it
  afterwards it records `app.py gate STAGE missed`, which counts double and brings the question back. Every
  tenth run it asks anyway. A `consent` gate is for anything that reaches other people or cannot be undone
  (sending, sharing, cancelling) and asks every time. The agent records the answer with
  `app.py gate STAGE ok|edit|no|missed --note TEXT`; `plan` puts each gate in the brief with `ask: true|false`,
  `change_chance`, the reason it is skipped, and the person's recent edits. These numbers come from
  30,000 simulated rounds; see [docs/simulation.md](../../../docs/simulation.md).
- `back`: where a later stage sends work back to an earlier one. `{"to": EARLIER_STAGE_ID, "when": text}`, or a
  list of up to 3 of them when one check can send work to different places. `to` must name a stage that leads to
  this one. The agent records a send-back with
  `app.py back FROM TO --reason TEXT`. When the same send-back happens twice within the last 30 runs, `plan`
  returns it under `lessons`, so the earlier stage can avoid it on the first pass. Runs, not days, so a weekly
  skill learns as fast as a daily one. A lesson stays while the same edge sent anything back in the last 30 runs
  (and counts the last 60), because a lesson that works makes its send-backs rare.

## The app's own algorithm

`native` names how the original app ranks or schedules things and sets the engine to match:

- `name`: text, the idea in a few words, such as "Interest-tag feed" or "Half-life regression".
- `does`: text, how the app does it.
- `here`: text, what that means for this one person.
- `settings`: engine defaults for this app. Allowed keys by loop: `feed` takes `half_life_days` (0.05 to 3650),
  `diversity` (0 to 1), `explore` (0 to 1) and `series_boost` (1 to 3); `coach` takes `target_recall`
  (0.7 to 0.97); `studio` takes `explore` (0 to 1); `ledger` takes `z` (2 to 6); `guide` takes `learn_rate`
  (0.01 to 0.5).

The person's own `rank` settings in the profile win over these. `app.py rank` and `app.py engine` report the
settings in use under `tuned_after`.

## The five loops

Every loop has `init`, `profile`, `interest`, `queue`, `plan`, `log`, `rate`, `stats`, `today`,
`streak`, `export` and `reset`. The table shows what `plan` returns and which extra commands matter.

| Loop | `app.py plan` returns | Commands the loop relies on |
|---|---|---|
| `feed` | one brief per unit (`per_day` of them, or `--n`): unit id, topic, why it was picked, size, depth, titles to avoid repeating. `plan --ask "X"` adds a brief for a request made just now. A brief also carries `so_far` (title and summary of earlier units on its topic) and, once an outline is stored with `series set TOPIC --title T --episode ... --episode ...`, `series` (episode n of N, `this`, `next`; `finished` when the outline is used up). An outline stored after `plan` shows on the next `plan` or `plan --show` | `queue add`, `interest`, `series set`, `log`, `rate` |
| `guide` | the same briefs as `feed`; runs on demand. `plan --ask "QUESTION"` gives the question its own brief (`asked` is its unit id, the brief carries it as `request`) and lists requests saved earlier as `saved` | `plan --ask`, `queue add`, `log`, `rate` |
| `coach` | one session brief: cards that are due, new cards up to `new_per_day`, the streak | `card add`, `card import`, `due`, `grade`, `log` |
| `ledger` | a `review` block (due or not, period, window) and one brief when a review is due | `add`, `review`, `log`, `rate` |
| `studio` | no briefs; the list of open jobs | `job new`, `job done`, `job list`, `log`, `rate` |

Notes on the engine:

- Topics: queued requests are served first. After that the engine picks among the person's
  interests, favoring topics they rated well and making an immediate repeat less likely.
- `rate UNIT_ID|last STARS --note "..."` takes 1 to 5 stars. Notes such as "too long", "too short",
  "too hard" or "too shallow" (or 太长, 太短, 太难, 太浅) move the size by 12 percent inside
  `unit.size.min` and `max`, or the depth by one step from -2 to 2. In feed and guide loops a depth
  note moves only the depth of the rated unit's topic (`topic_depth`), so "too hard" about physics
  leaves history as it was; each brief carries the depth for its own topic.
- `card import FILE` adds many cards at once. A card whose front matches one already kept, ignoring case, is
  listed under `duplicates`, a row missing a side under `incomplete`, and with `--max-words N` a back longer than N
  words under `long_backs` and left out until it is shortened (a Chinese character counts as 0.6 of a word, so
  25 words is about 40 characters). Importing the fixed file again adds only what is new.
- `grade CARD_ID again|hard|good|easy` moves a card through review intervals of 1, 2, 4, 7, 15 and 30 days.
- `review` compares the period (`week` or `month`) with the one before and checks goals.
- `import FILE.csv` adds every row of an export to the ledger at once: it finds the date, amount, category and
  merchant columns by their usual names (or `--at-column` and the like), leaves out rows already in the ledger,
  lists the rows it skipped (`--skip REGEX`) or could not read, and returns sums that show nothing was lost.
  `--value 1`, `--also-column UNIT=NAME` and `--where NAME=TEXT` cover exports such as a reading list.
- `recurring` groups ledger entries by merchant (the note without numbers and punctuation) and lists those with three
  or more charges at a steady interval (weekly to yearly) whose amount jumps by more than `--tolerance` (15 percent)
  at most once, as a price change does: amount, interval, next expected date (calendar months for monthly and
  longer), cost per year, `price_change` (from, to, since) and `overdue`; the yearly total leaves overdue ones out. Merchants with a pattern it cannot name are listed under `irregular`; `--out FILE.csv` writes the table.
- `progress NEXT.json` checks a training plan (the same sessions file as `kit.py ics`) against the seven days
  before it: minutes come from each entry's unit or its `--also` minutes, effort from `effort` entries, and a
  session kept from last week's check with nothing recorded that day counts as missed. The plan may add at most
  `--cap` percent (10) to last week's minutes, and none after a mean effort above `--hard` (8) or a missed session;
  `--last`, `--effort` and `--missed` stand in when the numbers are not in a ledger.
- `job new` records a checksum of every input, and `job done` reports any input that changed. With `--index FILE.csv` it also checks that every input appears exactly once in the index's original-file column (`original file`, `原文件`, or the one named with `--column`) and that no new name repeats.
- `today` says what is due and which commands to run next. A scheduler should call it first.

### The ranking engine and the graph

Every loop also has `rank`, `pick`, `engine` and `graph`. Each loop borrows one method from a large
platform and cuts it down to one person. `engine` prints the method in plain words.

| Loop | Method | `rank` orders | `pick` and `grade` teach it |
|---|---|---|---|
| `feed` | recommender: recall, then score by a Thompson sample of the topic's ratings, freshness (half-life `rank.half_life_days`, 3), length fit and series continuation, then an MMR re-rank (`rank.diversity`, 0.3) so one topic cannot fill the list | the candidates in a JSON or CSV file (`rank FILE`), or the person's topics | `pick ID` counts a click as half a good rating for that topic |
| `coach` | half-life regression, as in spaced-repetition apps: each card's chance of recall is 2^(-days/h), with h learned from right and wrong answers | cards by the risk of forgetting, with mastery per tag | every `grade` updates the model weights |
| `studio` | a Thompson bandit over the values of each tag in `state.arms` | the next style to try for each tag | `pick` adds a click to that value |
| `ledger` | robust z-scores against the median and MAD per kind and merchant (`rank.z`, 3.5), price changes for steady charges, and a weekly trend for kinds with four or more active weeks out of eight | alerts in the window (`--since`, 30 days) | nothing; it reads the entries |
| `guide` | learning to rank: hard limits from `criteria` (`min`, `max`), direction-aware normalisation, then a weighted sum | the options in `rank FILE` | `pick ID` moves the weights toward what the chosen option is good at |

`rank --dry-run` leaves no trace. `graph --format json|mermaid|dot` prints the loop as a graph:
rhythm and sources feed the engine, the engine drives the stages, the stages make the unit, the
person reacts, the reaction goes to memory, and memory steers the next run. `anyapp.py graph APP`
prints the same graph from a blueprint, with `steps_to_feedback`, `stages_by_capability` and
`unguarded` (preferred capabilities with no fallback) to show where a workflow can be shortened or
made safer.

Profile keys the engine reads from `state.profile`: `per_day` (feed and guide, default 1),
`new_per_day` (coach, default 10), `review_period` (`week`, `month` or `year`), `goals` (ledger,
keyed by entry kind: a number is a daily minimum, or `{"target": N, "per": "day|week|total|entry",
"direction": "at_least|at_most"}`), `rhythm`, `size`, `depth`, `language`, `style` and `hosts`
(the last two are copied into every brief). `app.py keys` prints the keys a loop reads, with an
example for each. Any other key is stored for the agent to read, and setting it returns a
warning in case it was a misspelling.

The engine reads `rhythm.default` in either language. It understands:

| Written as | Read as |
|---|---|
| `daily 07:30`, `每天 07:30`, or a bare `21:30` | every day |
| `weekdays 07:30`, `工作日 07:30` | Monday to Friday |
| `weekly sun 20:00`, `every Sunday 20:00`, `每周日 20:00`, `weekly mon wed fri` | those days each week; Monday when no day is named |
| `monthly 1 09:00`, `monthly, on the 15th`, `每月15号 09:00` | that day each month; the 1st when no day is named |

A time written `HH:MM` is reported as `at`. Text the engine cannot read is treated as every day,
and `init` and `profile --set rhythm=...` return a warning so the agent can rewrite it.
`state.profile.rhythm`, when set, is read instead of `rhythm.default`. For a ledger, the weekly
review covers the seven days that end on the rhythm's weekday. The engine treats `event` like
`on-demand`: nothing is ever due by the calendar.

`state.arms` names tags. When a unit is logged with `log ... --tag style=dialogue`, its rating is
grouped under that tag and `stats` reports the mean stars per value.

## Capabilities

`kit.py caps` probes the machine and merges what the agent declares with `--have`.

| Name | True when | Meaning |
|---|---|---|
| `write` | always | the agent can write text and save files in its workspace |
| `files` | always | the agent can read and write the person's local files |
| `tts` | a speech backend is usable (edge-tts, sherpa-onnx, piper, say, espeak-ng or espeak), or declared | text can be turned into speech |
| `ffmpeg` | `ffmpeg` is on the PATH | mixed audio segments can be joined and images turned into a video |
| `image` | Pillow can be imported, or declared | PNG cards can be drawn, or the agent has its own image tool |
| `ocr` | `tesseract` is on the PATH, or declared | text can be read out of images |
| `schedule` | declared only: a `crontab` on the PATH does not start an agent turn | the host can run the skill at a set time |
| `web` | declared | the agent can search the web and fetch pages |
| `browser` | declared | the agent can drive a browser |
| `vision` | declared | the agent can look at images |
| `message` | declared | the agent can send the person a message on its own |

`web`, `browser`, `vision`, `schedule` and `message` belong to the agent, so the agent declares
them: `kit.py caps --have web,schedule`. `--have` also accepts `image`, `ocr` and `tts` for an
agent that has its own tool. It rejects any other name.

## How fallbacks resolve at plan time

1. On the first run the generated skill calls `kit.py caps --have ... --save STATE_FOLDER`, where
   STATE_FOLDER is the `home` path that `app.py init` printed. This writes `caps.json` into the state folder.
2. `app.py plan` reads `caps.json` and returns every stage with `do` in the person's language,
   its `needs`, and `degraded`.
3. For each stage, every need that is false in `caps.json` goes into `missing`. The stage gets
   `degraded: true`, a `fallback` object with the text for each missing capability that has one,
   and a `blocked` list with the missing capabilities that have none. Only a required capability
   can end up in `blocked`.
4. The plan also carries `caps_known` and a top-level `degraded`.
5. If no `caps.json` exists, `caps_known` is false and no stage is degraded. The engine then
   assumes every tool is present, so run the probe first.

The agent follows the `fallback` text for a degraded stage and tells the person what was
different. `anyapp.py check ID --have web,...` shows the same result before a skill is
scaffolded: `runnable`, `missing_required`, `full_quality` and one entry per stage.

## Worked example: one filled stage

The skeleton gives a feed blueprint this stage:

```json
{"id": "research", "do": {"en": "TODO: gather material from the sources.", "zh": "TODO"},
 "needs": ["web"], "fallback": {"web": {"en": "TODO: what to do offline ...", "zh": "TODO"}}}
```

Filled in for a weekly reading digest, with `"caps": {"required": ["write"], "preferred": ["web"]}`:

```json
{
  "id": "research",
  "do": {
    "en": "Find three or more independent sources for the topic in the brief. Note each fact with its source and date.",
    "zh": "为任务单里的主题找三个以上相互独立的来源，每个事实记下出处和日期。"
  },
  "needs": ["web"],
  "fallback": {
    "web": {
      "en": "Work from the files the person gave and from settled knowledge. Say at the top that nothing was checked online.",
      "zh": "只用用户给的文件和已有定论的知识来写，并在开头说明没有联网查证。"
    }
  }
}
```

`web` is preferred, so the fallback is required. On a machine where the agent did not declare
`web`, `app.py plan` returns this stage as:

```json
{"id": "research", "do": "Find three or more independent sources ...", "needs": ["web"],
 "degraded": true, "missing": ["web"],
 "fallback": {"web": "Work from the files the person gave ..."}, "blocked": []}
```

## Renderers

Stages hand their output to `kit.py`. Promise only what is here. `kit.py formats COMMAND` prints
a complete input example for each.

| Command | Makes | Main options |
|---|---|---|
| `tts --in SCRIPT --out FILE` | speech. Every line is read exactly as written; `A:` and `B:` are speakers only in a script that uses such tags throughout | `--lang`, `--rate`, `--voices A=..,B=..`, `--speakers A,B`, `--estimate` (length without recording), `--sample` (measure this engine's pace), `--no-normalize` |
| `page --in FILE.md --out FILE.html` | one self-contained page: headings, lists, tables, links, photos (`![caption](photo.jpg)` on its own line), flip cards (`Q:` / `A:`), a checklist (`- [ ]`). The result lists `missing_images` | `--audio FILE` (kept relative when beside the page), `--embed-audio` and `--embed-images` (one file that works anywhere) |
| `deck --in CARDS.json --out NAME` | an Anki import file and a printable sheet; reads the engine's own `cards.json`, with examples | `--tag`, `--title` |
| `ics --in EVENTS.json --out FILE.ics` | calendar events | per event: `repeat` (`daily`, `weekdays`, `weekly`, `monthly`) or `rrule`, `alarm_minutes` |
| `cards --in FILE --out DIR` | swipeable PNG cards (needs `image`) | `--width`, `--height`, `--center` (title cards for a video) |
| `video --images ... --audio FILE --out FILE.mp4` | a slideshow over a voice track (needs `ffmpeg`) | `--seconds` |
| `cut --in CUTLIST.csv --out FILE.mp4` | a rough cut: the shots of a cut list (`file,in,out,seconds,note`), clips and stills, joined at one size and frame rate (needs `ffmpeg`). The result's `timeline` gives each shot's place in the cut | `--check`, `--target`, `--captions FILE.srt`, `--width`, `--height`, `--fill` |
| `feed --in FEED.json --out feed.xml` | a podcast feed | `--base-url` (without it the result is marked `degraded`: no app can subscribe to a local file) |
| `photos --images FILE_OR_FOLDER...` | nothing: it reads photos and returns them in the order taken, by day, with `soft` on a photo far less sharp than the rest and `like` on one that looks nearly the same as an earlier one (needs `image`; without it, file times only) | `--out FILE.json`, `--within SECONDS` |
| `timecheck --transcript FILE --plan FILE.md` | nothing: it checks that each time range in the plan (`12:30-15:10`) is near a line of the transcript, the ranges are in order and do not overlap, every other timestamp (notes, `A:` answers) falls inside a range, and the ranges add up to the target | `--target MINUTES`, `--within`, `--questions N`, `--slack SECONDS` |
| `costs --in COSTS.json` | a cost table checked: each `amount` times `qty`, times `--people` when `per` is person; the total and the share per person against `--budget` and `--budget-per-person`; unpriced items and mixed currencies are problems, prices with no `seen` date are listed; the cost card has at most four item lines and a total | `--people N`, `--budget N`, `--budget-per-person N`, `--out card.md` |
| `paper --in STORIES.json` | a news paper checked and written: each story needs a source with an outlet and a report time; with `--now`, a story whose newest report is older than `--max-age` hours is a problem unless it has `update`; the same report in two stories, two stories alike, a title like one in `--recent` and more stories than `--max` are problems; a story from one outlet is marked single source; headlines with a question, a superlative or a teaser are listed under `review_headlines`; `paper.md` carries each story with its sources and times and the could-not-confirm list | `--now T`, `--max-age 24`, `--max N`, `--recent FILE`, `--alike 0.6`, `--need-unconfirmed`, `--lang en\|zh`, `--out paper.md` |
| `roundtable --in ROUNDTABLE.json` | a roundtable answer checked and written: fewer than `--min` or more than `--max` positions, a position with no name, holder, claim, evidence, opened source (unless `--no-web`) or weakest point, a source with `opened: false`, a dispute with no `kind` (fact, forecast or values) or naming an unknown position, an empty `would_change`, a short version over `--short-sentences`, a recommendation without `--recommend` (or none with it) and a length outside `--min-words`/`--max-words` are problems; much thinner positions and words that settle a point by assertion go under `review`; `answer.md` carries the short version, each position, the dispute table, what would change the answer and the sources opened | `--min 3`, `--max 4`, `--short-sentences 3`, `--recommend`, `--no-web`, `--min-words N`, `--max-words N`, `--lang en\|zh`, `--out answer.md` |
| `weather --forecast FORECAST.json --points POINTS.json` | a forecast turned into decisions: for each point the hours from its start to its end at its place, the lowest feels-like temperature picks the clothes (three degrees colder with `--feels-cold`), the highest rain chance against `rain_gear_above_percent` picks rain gear, a plan with rain of 60% or 5 mm, wind at `--wind-limit` or air above `--aqi-limit` is marked reconsider, a warning in force at that place and hour comes first and turns the point to move or cancel, and a plan further out than `--horizon` days holds for now with a recheck date; a forecast older than `--max-age` hours, a missing source or issue time, a warning with no issuer and a point with no forecast hour are problems | `--now T`, `--max-age 12`, `--horizon 2`, `--rain-gear PCT`, `--aqi-limit N`, `--wind-limit N`, `--feels-cold`, `--lang en\|zh`, `--out brief.txt` |
| `shopping --recipes A.md B.md ...` | one shopping list from the recipes' `## Ingredients` / `## 用料` lists: the same ingredient added up across dishes (g and kg, ml and l, 斤 and 两 converted), what is at home ticked, every line it could not read listed, and each avoided word searched in every recipe | `--home FILE`, `--avoid FILE`, `--out list.md` |
| `pdf --images PAGE1 PAGE2 ... --out FILE.pdf` | one PDF from page images, in the order given, each turned upright (needs `image`) | `--max-side` |
| `compare --source FILE --result FILE` | nothing: it checks an edit or a translation against its source. Numbers that are in one text and not the other (as digits, so `12,500` equals `12500` and a month name beside a digit counts as its number), word counts, headings and paragraphs. Numbers written in words are not seen | `--avoid FILE` (words the result must not use), `--terms FILE` (`source = target` lines), `--structure`, `--no-longer` |

In a `tts` script, a line that holds only `[pause 8]` (or `[停顿 8]`) is eight seconds of silence,
and `[at 05:00]` waits until that clock time, for cues that must land on time (a guided run, a
timed drill). A blank line is a short gap. Write stage text that tells the agent to use these
markers instead of stage directions, which would be read aloud.

## The `lang` key

`scaffold --lang zh` writes `"lang": "zh"` at the top level of the generated `blueprint.json`.
The engine uses it for the profile's default language and for the rhythm text. Catalog
blueprints leave it out; `validate` accepts `en`, `zh` or no key. `new --lang zh` sets it on a
one-language blueprint, and `scaffold` without `--lang` follows it.

## Before you scaffold

1. `anyapp.py validate FILE` prints `"ok": true`.
2. `anyapp.py check FILE --have ...` shows `runnable: true`.
3. `anyapp.py scaffold FILE --out DIR` writes the skill. See `hosts.md` for the right `DIR`.
