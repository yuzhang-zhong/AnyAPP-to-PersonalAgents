<img src="../icons/zhihu.svg" alt="" width="56" height="56">

# Turn Zhihu into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate Zhihu. It rebuilds what the app is for:** Convenes a roundtable on one hard question: three or four named positions, each with its best evidence, a map of where they disagree and why, and what would change the answer.

[简体中文](zhihu.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/zhihu.html) · Loop: `guide` · Blueprint: `catalog/zhihu.json`

![Workflow for Zhihu: Clarify → Research → Steelman → Write → Check → Deliver](../flows/zhihu.svg)

## What job does it do for you?

Understand a hard question by reading how informed people answer it and where they disagree.

## What do you say, and what do you get?

- **You say:** Give me the Zhihu roundtable on this: I am 32 and work in backend engineering. Is a part-time master's degree still worth it?
- **You get:** A page with a three-sentence short answer, four positions (the credential view, the opportunity-cost view, the career-switch view, the employer-policy view) with sources, a map showing that two of the disputes are about forecasts and one about values, and the three facts about your own case that would decide it.

## What are the steps?

1. **Clarify** Restate the question in one sentence and name what kind it is: a matter of fact, a forecast, or a choice of values. Ask only for a detail that would change which positions matter. Then take the brief from `app.py plan --ask "THE QUESTION"`.
   - **You confirm**: Is this the question you mean?
2. **Research** (`web`) Find three or four positions that informed people actually hold, including the one you find least convincing. For each, note who holds it, its best evidence and its weakest point, with sources. Keep them in `roundtable.json`: `question`, `kind` (fact, forecast or values), and for each position `name`, `holders`, `claim`, `evidence` (each with `text` and a `source` with `title`, `url` and `opened: true` once you have read it) and `weakest`.
   - Without `web`: Lay out the positions from what you know, name them by school of thought instead of by person, and open by saying no sources were checked for this answer.
3. **Steelman** (`web`) Take the position you find least convincing and find its strongest case: the best source its holders cite and the fact that would change your mind.
   - Without `web`: Work from what the person gave you and say in the delivery that nothing was checked online.
4. **Write** Write the answer: the short version in three sentences, then each position stated as its holders would state it, then the disagreement map that says whether each dispute is about facts, forecasts or values, then what evidence would change the answer. Add a recommendation only if the person asked for one. Put the short version in `short`, each dispute in `disputes` (`about`, `between` with two or more position names, `kind`), the evidence that would change the answer in `would_change`, any recommendation in `recommendation` and your own view, if any, in `own_view`. Then run `kit.py roundtable --in roundtable.json --out answer.md`, adding `--recommend` when they asked for one, `--no-web` when nothing could be checked, and `--min-words`/`--max-words` from the brief.
5. **Check** Test each position: would someone who holds it accept this wording? Remove any source you did not open, and any sentence that settles a value dispute by assertion. `kit.py roundtable` lists as problems fewer than three or more than four positions, a position with no holder, claim, evidence, opened source or weakest point, a source marked unopened, a dispute with no kind or naming an unknown position, an empty `would_change`, a short version over three sentences, and a recommendation nobody asked for. Under `review` it lists positions much thinner than the fullest one and words such as obviously that settle a point by assertion; fix each and run it again.
   - **Goes back to Research**: A position has no source
   - **Goes back to Clarify**: It is really two questions
6. **Deliver** `kit.py page --in answer.md --out answer.html`, send it with the short version in the message. `app.py log` with `--tag domain=...` and ask for a 1-5 rating and which position they want pushed further.

## What does it ask you, once?

- What is your background, so the answer starts at the right level?
- Do you usually want a recommendation at the end, or only the map of positions?
- Which kinds of sources do you trust most: papers, practitioners, official data?

## How does it learn what you like?

A 1-5 rating per answer, plus words such as too long, too basic, or just tell me what you would do.

It tunes: answer length, starting level, whether a recommendation is included, which kinds of sources lead.

## Which algorithm runs the loop?

**Learning to rank**. The same method as the pairwise learning to rank behind Airbnb and Booking search results, cut down to one person.

1. Filter: an option that breaks a hard limit is left out, with the reason
2. Normalise: each criterion to 0–1, in the direction that is better
3. Score: weighted sum, with what each criterion contributed

It learns from: Every `pick` moves weight toward the criteria on which the chosen option beat the ones ranked above it.

## What does it check before delivering?

- At least three positions are presented, each with a named holder or school and at least one source that was opened.
- Each disagreement is labelled as being about facts, forecasts or values.
- The answer states what evidence would change it.
- The agent's own view, if given, is marked as its own and kept apart from the positions.

## What stays in Zhihu?

Real people answering from experience, the comment threads under their answers, following authors, and asking the crowd. The agent never invents a personal experience or answers as if it were a named person.

## What does the agent need?

Required: `write`. Better with: `web`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold zhihu --out SKILLS_DIR
```

Full blueprint: [`catalog/zhihu.json`](../../skills/anyapp-to-personalagents/catalog/zhihu.json)

## Why is Zhihu in the list?

- **Use:** No current monthly user figure is published. The company reports 14.1 million average monthly subscribing members in the third quarter of 2026. ([source](https://stock.10jqka.com.cn/20261124/c682171617.shtml))
- **Official connector:** No official MCP server confirmed. Zhihu runs a data open platform and a command-line tool for developers; third-party wrappers of that platform exist. Checked on 2026-12-15.

## Other apps with the same loop

[Xiaohongshu](xiaohongshu.md) · [Netflix](netflix.md)
