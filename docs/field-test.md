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

These are the problems the sessions reported, worst first. They are tracked for the next release.

| Problem | Effect | Status |
|---|---|---|
| The ledger's weekly review covers "the 7 days ending today", not the week that ends on the review day | Run on a Tuesday, the Keep review missed Monday's run until the end date was given by hand | open |
| A rating note that is not about length or depth ("more examples", "more silence") is stored but does not reach the next unit | The next unit does not reflect the note | open |
| In a one-host Chinese script, a line that opens with a short phrase and a colon ("举个例子：") is read as a speaker tag | Those words are dropped from the audio | open |
| A skill generated with `--lang zh` has English headings and procedure text | It works, but does not read as a Chinese skill | open |
| The voice command cannot insert pauses | A meditation session needed a manual ffmpeg join | open |
| Calling `plan` twice on one day issues a second unit | A stray pending unit stays in the state | open |
| `find` matches category words in English only | "背单词" and "记账" find nothing; "vocabulary" and "budget" work | open |
| Input formats for the renderers and the profile keys are not written in the generated skill | The sessions had to read the scripts | open |

## What was not tested?

- A full agent turn on OpenClaw and Hermes Agent. Both hosts load the skill and three generated skills (validators pass, skills listed as ready), but no model key was available to run a conversation there.
- A scheduled run. The test host had no scheduler, so rhythm was exercised by asking for a given date.
- Audio against script, word for word. The host had no speech recognition.
