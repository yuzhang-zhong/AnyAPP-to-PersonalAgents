# Simulation: 30,000 rounds per rule

[简体中文](simulation.zh-CN.md) · [Back to the README](../README.md)

Version 2.24 changes two rules: when the agent stops asking you to confirm something, and when a send-back becomes a lesson. Both were set by running simulated people through all 30 workflows, 30,000 rounds per rule, with the real runtime of the generated skills. `tools/simulate.py` reproduces every number here in about a minute per rule.

![Bar chart: 2.24 sends 6.5% of units wrong against 22.4% for 2.23, takes 0.98 minutes of attention per unit against 1.67, and asks 0.73 questions per unit against 1.06 when always asking](simulation.svg)

## What a round is

One round is one unit for one simulated person: an episode, a practice session, an album, a review, an answer. The agent side is not simulated. Each round calls the generated skill's own `app.py`: `plan` decides which confirmations to ask and which lessons to follow, `gate` records the answer, `back` records a send-back, `log` and `rate` close the round. Each person stays for up to 100 rounds, at the rhythm their blueprint sets (daily, three times a week, monthly, or about every five days for on-demand skills), and may leave earlier.

## The person model

Every number below is an assumption. They are written down so they can be argued with, and the sensitivity check further down shows which conclusions depend on them.

- **Taste.** At each taste gate the agent's proposal is off with a chance that starts at 30 to 55% and falls as the agent reads back what you changed. It levels out at a floor: 2 to 12% for 70% of person-gate pairs (a taste the agent can learn), 15 to 40% for the rest (a choice that depends on the day, such as which question you mean). About once every 60 rounds your taste shifts and the chance goes back up.
- **Attention.** A question takes 0.5 minutes, 1.5 more if you edit. A consent question takes 0.5.
- **Question fatigue.** Being asked again about something you approved k times in a row costs 0.1 minutes more per approval, and you approve it unread with a chance of 5% per approval, up to 50%.
- **Misses.** A skipped gate whose proposal was off delivers a wrong unit. If the agent said what it assumed, you catch it 60% of the time and fixing it takes 3 minutes; otherwise 6.
- **Send-backs.** Each back edge fires 8 to 35% of runs, cut to 35% of that while a lesson for that edge is in the brief. After three in one run the agent delivers as is and the unit is flawed.
- **Stars and leaving.** Stars start at 4.5, lose 1.8 for a miss, 1 for a flaw and 0.3 per minute past 2. Each round 0.3% of people leave anyway, plus 6% after a miss, 3% after a flaw and 1% per minute past 3.

## What 2.23 got wrong

1. **It trusted too fast.** Three approvals in a row is easy to get by luck on a choice that is right 70% of the time. After that the gate went quiet, and 22.4% of units arrived wrong.
2. **A wrong unit taught it nothing.** There was no way to record "you didn't ask, and it was wrong", so a skipped gate stayed skipped.
3. **Lessons were counted in days.** A weekly or on-demand skill rarely sends work back twice in 30 days, so it rarely learned, and a lesson that worked expired, after which the same send-back came back.

Always asking avoids the first two, but it costs 48% more of your time, and in the model people start approving unread: every one of its 3.7% wrong units is a question that was waved through.

## The 2.24 rules

- **Ask while you still change it.** `plan` estimates the chance that you change the proposal at each taste gate from your recent answers (newer answers weigh more, by 0.85 per step, with a weak prior of 50%). It skips the question once at least 3 answers put that chance at 25% or below.
- **Say what was assumed.** A skipped gate is still shown: the delivery says what the agent chose there.
- **A correction counts double.** `app.py gate STAGE missed` records a correction made after the fact. It counts as two changes, so the next run asks again.
- **Spot check.** Every tenth run the gate asks anyway.
- **Lessons by runs.** A send-back that happens twice in the last 30 runs becomes a lesson, and it stays while the same edge sent anything back in the last 30 runs.
- Consent gates (sending, sharing, cancelling, paying) still ask every time.

## Results

30,000 rounds per rule, seed 2026. Full output in [simulation.json](simulation.json).

| Rule | Units wrong | Questions per unit | Minutes per unit | Send-backs per unit | Stars | Left before round 100 |
|---|---|---|---|---|---|---|
| 2.23: stop after 3 approvals in a row | 22.4% | 0.36 | 1.67 | 0.18 | 3.82 | 90% |
| Always ask | 3.7% | 1.06 | 1.45 | 0.11 | 4.35 | 52% |
| **2.24** | **6.5%** | **0.73** | **0.98** | **0.11** | **4.31** | **57%** |

Against 2.23, the new rules cut wrong units by 71%, send-backs by 40% and your time per unit by 42%. Against always asking, they take a third less of your time and ask 31% fewer questions, for 0.04 fewer stars.

What each part is worth, taking one part out of 2.24 at a time:

| Without | Units wrong | Minutes per unit | Send-backs per unit |
|---|---|---|---|
| Nothing (2.24) | 6.5% | 0.98 | 0.11 |
| The `missed` correction | 16.7% | 1.15 | 0.11 |
| Saying what was assumed | 6.5% | 1.07 | 0.11 |
| The spot check | 6.6% | 0.97 | 0.11 |
| Lessons by runs (days instead) | 6.6% | 1.01 | 0.16 |
| Lessons at all | 6.5% | 1.04 | 0.28 |

The correction matters most. The spot check made no measurable difference here, because the model always reports a correction; it stays as a cheap guard against people who quietly put up with a wrong unit.

## How sure

The threshold was chosen from a sweep of 96 settings (decay, threshold, prior, minimum answers, spot-check interval) at 6,000 rounds each, then rerun with the cost of a wrong unit doubled and halved and the cost of a question doubled and halved. In all four, the 25% threshold beat both 2.23 and always asking. It was the best setting when a wrong unit costs twice as much or a question half as much. When a wrong unit costs half as much or a question twice as much, a 35% threshold would save another 12% of your time, at the price of more wrong units (8.5%).

The model does not cover: a problem that goes away (so a lesson could outstay its use), people who never report a wrong unit, or the quality of the work itself. Who leaves is noisy, about ±5 points between runs.

## Run it

```bash
python3 tools/simulate.py --rounds 30000 --jobs 4 --policies "current,streak3,always" --json out.json
python3 tools/simulate.py --rounds 6000 --policies "adaptive:max_off=0.15,min_answers=5" --miss-cost 2
python3 tools/simulate.py --chart out.json      # redraws docs/simulation.svg
```

`--policies` takes the names in `POLICIES` or `adaptive:KEY=VALUE,...` for any setting of `GATE_POLICY` in the runtime.
