<img src="../icons/xiaohongshu.svg" alt="" width="56" height="56">

# Turn Xiaohongshu into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate Xiaohongshu. It rebuilds what the app is for:** Writes a guide for one person and one decision: a set of swipeable cards with the picks, prices as seen and dated, a checklist and what to skip, all fitted to your budget, dates and taste.

[简体中文](xiaohongshu.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/xiaohongshu.html) · Loop: `guide` · Blueprint: `catalog/xiaohongshu.json`

![Workflow for Xiaohongshu: Clarify → Research → Rank → Write → Check → Render → Deliver](../flows/xiaohongshu.svg)

## What job does it do for you?

Before a trip, a purchase or a first try at something, find out what people who have done it would pick and what they would skip.

## What do you say, and what do you get?

- **You say:** Make me a Xiaohongshu-style guide for a weekend in Hangzhou on the 20th and 21st: two of us, about 1,500 yuan, no queues, we like tea and walking.
- **You get:** Nine cards: the two-day route on the cover, six picks with prices checked on 15 December, a skip card on the lakeside spots with long queues that weekend, a packing and booking checklist, and a cost total of about 1,420 yuan.

## What are the steps?

1. **Clarify** Restate the decision in one sentence with dates, people and budget. Ask only for a missing constraint that would change the picks. Then take the brief from `app.py plan --ask "THE DECISION IN ONE LINE"`.
   - **You confirm**: Budget, dates and must-haves
2. **Research** (`web`) Collect more options than the guide will use. For each, read the official page and two independent opinions, and note the price, the opening hours, the booking rule and the date you saw them.
   - Without `web`: Build the guide from what the person supplies and what you know, mark every price and opening time as unchecked, and list what they should confirm before going.
   - **Repeats, up to 3 rounds**: until There are twice as many options as picks
3. **Rank** Put the options in a file and run `app.py rank options.json`: options that break a limit are left out with the reason, the rest are scored on the person's criteria.
4. **Write** Write the cards in this order: a cover with the plan in one line, one card per pick with why it suits this person and the dated price, a card on what to skip and why, a checklist, a cost total. One idea per card, no more than five short lines. For the cost card, put every price in `costs.json` (item, amount, qty, per person or group, the day you saw it as `seen`, currency) and let `kit.py costs --in costs.json --people N --budget B --out cost.md` add it up and write the card.
5. **Check** Confirm every pick is open on the person's dates and within budget, the times between stops are realistic, and the cost card adds up: `kit.py costs` must return ok, with no unpriced item, no mixed currencies and nothing over budget, and every price in `undated` is looked up again or marked as undated on its card.
   - **Goes back to Research**: A place is closed or a price is stale
6. **Render** (`image`) `kit.py cards --in guide.json --out guide --width 1080 --height 1440` draws the swipeable cards. Also make `kit.py page` with the checklist and source links.
   - Without `image`: Deliver the whole guide as one page with `kit.py page`, one section per card.
7. **Deliver** Send the cards with the single most important tip in one line. `app.py log` with `--tag kind=...`, then ask for a 1-5 rating, and ask again after they have used the guide.

## What does it ask you, once?

- Which city are you based in, and who usually comes along?
- What is your usual budget level: careful, comfortable, or no limit for the right thing?
- What do you always avoid? Crowds, queues, early starts, spicy food, anything.

## How does it learn what you like?

A 1-5 rating when the guide arrives, and what actually worked once the person has used it.

It tunes: budget level assumed, how packed a day is planned, what goes on the skip list, how many cards a guide has.

## Which algorithm runs the loop?

**Learning to rank**. The same method as the pairwise learning to rank behind Airbnb and Booking search results, cut down to one person.

1. Filter: an option that breaks a hard limit is left out, with the reason
2. Normalise: each criterion to 0–1, in the direction that is better
3. Score: weighted sum, with what each criterion contributed

It learns from: Every `pick` moves weight toward the criteria on which the chosen option beat the ones ranked above it.

## What does it check before delivering?

- Every price and opening time carries the date it was seen and a source, or is marked unchecked.
- No pick breaks a constraint the person gave: dates, budget, people, things to avoid.
- The guide says what to skip and gives the reason.
- Nothing in the guide is a paid placement, and no pick rests on a single promotional post.

## What stays in Xiaohongshu?

Browsing for inspiration, other people's photos and notes, comments, following creators and posting your own. The agent never signs in to, scrapes or posts on Xiaohongshu.

## What does the agent need?

Required: `write`. Better with: `web`, `image`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold xiaohongshu --out SKILLS_DIR
```

Full blueprint: [`catalog/xiaohongshu.json`](../../skills/anyapp-to-personalagents/catalog/xiaohongshu.json)

## Why is Xiaohongshu in the list?

- **Use:** 245 million monthly active users, averaged over January to October 2026 (QuestMobile); 122 million daily in May 2026 (QuestMobile, cited by Nomura). ([source 1](https://www.digitaling.com/articles/1643879.html) · [source 2](https://m.gelonghui.com/p/5546176))
- **Official connector:** No official MCP server or agent connector found. A well-known community server drives a logged-in browser; this skill does not use it. Checked on 2026-12-15.

## Other apps with the same loop

[Zhihu](zhihu.md) · [Netflix](netflix.md)
