# Simulation: 30,000 rounds per version

[简体中文](simulation.zh-CN.md) · [Back to the README](../README.md)

Version 2.25 is scored on one number with four parts: the workflow runs through, it keeps getting better for the same person, the app's own algorithm fits that person, and what arrives is something a person takes in and accepts. Simulated people use all 30 workflows through the real runtime of the generated skills, 30,000 rounds per version. `tools/simulate.py` reproduces every number here.

![Bar chart of the score and its four parts for 2.25, 2.25 without each app's own algorithm, 2.24 and always asking](simulation.svg)

## The score

Each part runs from 0 to 1, and the score is their average.

- **Runs normally.** 1 when the unit arrived as it should. 0 when it arrived wrong because a confirmation was skipped, arrived flawed after more than three send-backs, or could not be made because a step needs something the machine lacks and has no fallback.
- **Keeps improving.** How good the second half of each person's rounds was, counting 0 for every round after they stopped. It rewards learning and punishes driving people away.
- **Engine fits.** How well the loop's engine served this person, against what the simulated person really wants. Feeds: the true value of the three items `rank` puts first, over the best three possible. Practice: the share of cards the person still recalls. Studios: the share of style choices that are right. Guides: the true value of the top option over the best. Ledgers: how well the anomaly alerts match real anomalies (F1).
- **Fits how people think.** Whether a person takes the unit in. It drops when the unit is far from the size they like, when more items arrive at once than a person holds in mind, when a situation comes up that the workflow has no branch for, and a little when a step ran in its fallback form.

## The person model

Every number is an assumption, written down so it can be argued with.

- **Machine.** Each optional capability is present with a fixed chance: web 92%, scheduling 80%, messaging 70%, ffmpeg 65%, speech 60%, vision 60%, images 50%, OCR 50%, a browser 50%.
- **Taste.** At each taste check the agent's proposal is off with a chance that starts at 30 to 55% and falls as the agent reads back what was changed, down to 2 to 12% for most checks and 15 to 40% for choices that depend on the day. About once every 60 rounds a person's taste shifts.
- **Attention.** A question takes 0.5 minutes, 1.5 more with an edit. Being asked again after many approvals costs a little more each time, and people start approving unread.
- **Misses.** A skipped check whose proposal was off delivers a wrong unit. If the agent said what it assumed, the person catches it 60% of the time.
- **Send-backs.** Each back edge fires in 8 to 35% of runs, less while a lesson for it is in the brief.
- **Situations.** The case each conditional step is for comes up in 8 to 30% of a person's runs. A workflow with no branch for it handles it badly.
- **The app's own dynamics.** How fast items go stale, how much a series in progress matters, how much variety a person needs and how fast memory fades follow the app's `native` entry, with person-to-person spread of about a third. So "engine fits" checks that the engine uses those settings well and what a generic engine loses. It is not evidence that the description of the app is right.
- **Size.** Each person likes units of a size spread around the blueprint's default, and half of them say so when asked. A person holds 3 to 7 items in mind at once.
- **Stars and leaving.** Stars fall with misses, flaws, minutes spent and a poor fit. Each round 0.3% of people leave anyway, more after a miss, a flaw or a poor fit.

## Results

30,000 rounds per version, seed 2026. Full output in [simulation.json](simulation.json).

| Version | Score | Runs normally | Keeps improving | Engine fits | Fits how people think | Units wrong | Minutes per unit |
|---|---|---|---|---|---|---|---|
| **2.25** | **0.782** | **0.948** | **0.415** | **0.797** | **0.970** | **5.2%** | **1.11** |
| 2.25 asking as 2.24 did (25% threshold) | 0.772 | 0.933 | 0.380 | 0.807 | 0.970 | 6.7% | 0.96 |
| 2.24: straight-line workflows, generic engine | 0.736 | 0.935 | 0.326 | 0.727 | 0.957 | 6.4% | 0.93 |
| 2.25 without each app's own algorithm | 0.765 | 0.948 | 0.399 | 0.745 | 0.969 | 5.2% | 1.11 |
| 2.23 confirmation rule (3 approvals in a row) | 0.661 | 0.774 | 0.093 | 0.811 | 0.968 | 22.5% | 1.64 |
| Always ask | 0.784 | 0.960 | 0.409 | 0.799 | 0.970 | 4.0% | 1.46 |
| Show 1 item at a time | 0.776 | 0.948 | 0.410 | 0.778 | 0.970 | 5.2% | 1.11 |
| Show 5 items at a time | 0.768 | 0.948 | 0.383 | 0.791 | 0.950 | 5.1% | 1.10 |
| Never ask the size you like | 0.743 | 0.949 | 0.326 | 0.800 | 0.896 | 5.0% | 1.11 |

2.25 scores 0.782 against 0.736 for 2.24 (+6.2%). The gain has three sources:

- **Each app's own algorithm** raises "engine fits" to 0.797, against 0.745 for the same version with generic engine settings and 0.727 for 2.24.
- **Asking a little longer** (below) raises "runs normally" to 0.948 and "keeps improving" to 0.415, against 0.933 and 0.380 with the 2.24 threshold, for 0.16 more minutes per unit.
- **Branches for special cases and asking the size you like** raise "fits how people think" to 0.970, against 0.957 for 2.24.

Asking at every check scores 0.784 and takes 1.46 minutes per unit, +31.7% against 2.25.

"Keeps improving" stays low for every version, about 0.41. In the model most people stop before round 100 (54.1% for 2.25), and every round after they stop counts as 0. That is an honest limit of the model rather than something a rule fixes; it moves with the leaving rates above.

## When to stop asking

2.24 stopped asking at a taste check once the estimated chance that you change the proposal fell to 25%. Under the four-part score that was too early: a wrong unit costs a run, a few stars and sometimes the person. A sweep at 10,000 rounds per setting ([simulation-sweep.json](simulation-sweep.json)):

| Skip a taste check once the chance of a change is at most | Score | Units wrong | Minutes per unit | Questions per unit |
|---|---|---|---|---|
| 25% (2.24) | 0.777 | 6.8% | 0.98 | 0.77 |
| 20% | 0.790 | 6.0% | 1.04 | 0.83 |
| **15% (2.25)** | 0.793 | 5.3% | 1.13 | 0.91 |
| 15%, ask anyway every 5 runs | 0.796 | 5.3% | 1.15 | 0.92 |
| 10% | 0.795 | 4.5% | 1.27 | 1.00 |
| always ask | 0.791 | 4.2% | 1.49 | 1.11 |

2.25 stops at 15%. In the 30,000-round run above it scores 0.782 against 0.784 for asking every time, a difference inside the noise, and takes 24% less of your time. The differences between 10% and 15% are within the noise of a 10,000-round run (about ±0.005); 15% asks fewer questions. After three plain approvals the estimate is 14%, so a check you keep approving still goes quiet after three answers; one edit keeps it asking longer than before.

## What each lever does

- Show 1 item at a time: score 0.776 (-0.7%), fits how people think 0.970 against 0.970.
- Show 5 items at a time: score 0.768 (-1.8%), fits how people think 0.950 against 0.970.
- Never ask the size you like: score 0.743 (-5.0%), fits how people think 0.896 against 0.970.

## By app (2.25)

| App | Loop | Score | Engine fits | Fits how people think | Units wrong |
|---|---|---|---|---|---|
| CamScanner | studio | 0.898 | 0.951 | 0.987 | 0.0% |
| Grammarly | studio | 0.887 | 0.877 | 0.998 | 4.7% |
| Xiachufang | feed | 0.872 | 0.956 | 0.997 | 4.8% |
| Calm | feed | 0.868 | 0.967 | 0.953 | 5.3% |
| Toutiao | feed | 0.851 | 0.959 | 0.970 | 5.0% |
| Netflix | guide | 0.841 | 0.989 | 0.988 | 5.4% |
| Ximalaya | feed | 0.835 | 0.955 | 0.924 | 6.0% |
| Zhihu | guide | 0.830 | 0.990 | 0.971 | 6.0% |
| Moji Weather | feed | 0.829 | 0.978 | 0.975 | 4.8% |
| Google News | feed | 0.826 | 0.970 | 0.981 | 5.2% |
| Google Translate | studio | 0.826 | 0.831 | 0.987 | 6.2% |
| Nike Run Club | feed | 0.816 | 0.971 | 0.921 | 4.6% |
| Goodreads | ledger | 0.813 | 0.724 | 0.996 | 6.1% |
| Xiaohongshu | guide | 0.812 | 0.988 | 0.944 | 6.2% |
| YouTube | studio | 0.807 | 0.835 | 1.000 | 5.4% |
| Dedao | feed | 0.804 | 0.961 | 0.929 | 10.3% |
| Fanqie Novel | feed | 0.797 | 0.976 | 0.957 | 6.4% |
| Rocket Money | ledger | 0.781 | 0.653 | 0.990 | 0.0% |
| Jianying | studio | 0.780 | 0.850 | 0.920 | 5.0% |
| Google Photos | studio | 0.778 | 0.852 | 0.973 | 5.6% |
| NYT Games | feed | 0.773 | 0.963 | 0.968 | 5.2% |
| Bilibili | feed | 0.769 | 0.964 | 0.939 | 6.2% |
| LinkedIn | studio | 0.758 | 0.806 | 1.000 | 6.3% |
| Keep | ledger | 0.693 | 0.650 | 0.998 | 5.2% |
| Jiakaobaodian | coach | 0.671 | 0.400 | 0.981 | 5.3% |
| Anki | coach | 0.656 | 0.418 | 0.990 | 5.4% |
| Kindle | coach | 0.656 | 0.343 | 0.990 | 5.4% |
| Zuoyebang | coach | 0.653 | 0.363 | 0.947 | 5.2% |
| Duolingo | coach | 0.646 | 0.404 | 0.953 | 5.3% |
| Baicizhan | coach | 0.635 | 0.400 | 0.944 | 4.8% |

The lowest "engine fits" are Kindle (coach, 0.343), Zuoyebang (coach, 0.363), Baicizhan (coach, 0.400). For practice loops (coach) the measure is the share of cards still recalled, which stays well below 1 under any review schedule.

## Run it

```bash
python3 tools/simulate.py --rounds 30000 --jobs 4 --policies current,v224,no-native,always --json out.json
python3 tools/simulate.py --chart out.json      # redraws docs/simulation.svg
```

`--policies` takes the names in `POLICIES` in `tools/simulate.py`, or `adaptive:KEY=VALUE,...` for any setting of `GATE_POLICY`.
