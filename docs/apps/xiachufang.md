<img src="../icons/xiachufang.svg" alt="" width="56" height="56">

# Turn Xiachufang into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate Xiachufang. It rebuilds what the app is for:** Plans the week's dinners for your household: a menu from what you like and what is in season, one shopping list merged and sorted by aisle, and a step-by-step cook page for each dish with the timings written in.

[简体中文](xiachufang.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/xiachufang.html) · Loop: `feed` · Blueprint: `catalog/xiachufang.json`

![Workflow for Xiachufang: Plan → Research → Write → Check → Shop → Render → Deliver](../flows/xiachufang.svg)

## What job does it do for you?

Decide what to cook, buy the right things once, and get dinner on the table without thinking it through every evening.

## What do you say, and what do you get?

- **You say:** Do what I use Xiachufang for, but for the whole week: five dinners for three, one of us is allergic to peanuts, 40 minutes at most on weeknights, we shop on Saturday.
- **You get:** Every Saturday at 10:00: a five-dinner menu with no peanuts or peanut oil, a shopping list of about 24 items in five aisles, and five cook pages. Tuesday's braised chicken with potatoes has eight steps and a note to wash the greens while it simmers for 20 minutes.

## What are the steps?

1. **Plan** Take the brief from `app.py plan`: number of dinners, tastes that rated well and dishes from recent weeks to avoid. Choose the dishes so that perishable ingredients are shared across the week and the quick ones fall on busy nights.
   - **You confirm**: Approve the week's menu
2. **Research** (`web`) For each dish, compare two or more established recipes and settle quantities for this household, cooking times and safe internal temperatures for meat, poultry and fish.
   - Without `web`: Use only dishes you know well, keep to standard home methods, and say the quantities and timings were not checked against a published recipe.
   - **Repeats, up to 3 rounds**: until Every dish has two recipes that agree
3. **Write** Write a cook page per dish, `DISH.md`, with an `## Ingredients` list (one ingredient a line, with its amount) and numbered steps, each with its time and what to do while waiting. Then `kit.py shopping --recipes DISH.md ... --home pantry.txt --avoid avoid.txt --out list.md` merges the ingredients into one list with the amounts added up; round each to what a shop sells and group the list by aisle. Write the menu by day.
4. **Check** `kit.py shopping` with `--avoid` searches every recipe for each allergen and forbidden food, one a line in `avoid.txt`; it must report none, and `unparsed` must be empty. Then read each recipe once more for what a word search misses, such as sauces and stock made with them, and confirm each dish fits the time and equipment given.
   - **Goes back to Research**: An allergen slipped in
   - **Goes back to Plan**: Two dinners share the main ingredient
5. **Shop** `kit.py shopping --in DISH.md ... --out list.md` merges every ingredient into one list sorted by aisle, with amounts added up and pantry staples moved to the end.
6. **Render** `kit.py page --in DISH.md --out DISH.html` for each cook page, steps numbered with times.
7. **Deliver** Send the menu and the list on shopping day with the estimated number of items. `app.py log` the week with `--tag cuisine=...`, and after each dinner ask for a 1-5 rating: `app.py rate last 4 --note "..."`.

## What does it ask you, once?

- Does anyone at the table have an allergy or a food they must not eat? These are treated as hard limits.
- How many people eat, and how many dinners should I plan each week?
- What do you like to eat, what do you dislike, and how much time do you have on a weeknight?
- What equipment is in the kitchen, and which day do you shop?

## How does it learn what you like?

A 1-5 rating per week or per dish, plus words such as too much work, make it again, or the kids would not eat it.

It tunes: which cuisines and dishes return, how much effort a weeknight dish may take, how many dinners a week, portion sizes.

## Which algorithm runs the loop?

**Recommender**. The same method as the recall, ranking and re-ranking pipeline behind the YouTube, TikTok and Toutiao feeds, cut down to one person.

1. Recall: queued requests, series in progress, interests and any candidates passed in
2. Score: affinity × freshness × length fit × series boost
3. Explore: Thompson sampling on each topic's Beta posterior, so untried topics still get turns
4. Re-rank: maximal marginal relevance, so one topic does not fill the whole day

It learns from: Stars per unit, notes such as "too long", and every `pick`.

## What does it check before delivering?

- No dish contains an allergen or forbidden food the person named, checked ingredient by ingredient.
- Every ingredient in every recipe is on the shopping list or marked as already at home, with quantities that add up.
- Every step that involves heat has a time, and meat, poultry and fish have a doneness test or temperature.
- No dish repeats one from the last two weeks unless the person asked for it again.

## What stays in Xiachufang?

Browsing other cooks' photos and recipes, posting your own dish, the community and the shop. The agent writes its own recipe text; it never copies a recipe or a photo from Xiachufang.

## What does the agent need?

Required: `write`. Better with: `web`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold xiachufang --out SKILLS_DIR
```

Full blueprint: [`catalog/xiachufang.json`](../../skills/anyapp-to-personalagents/catalog/xiachufang.json)

## Why is Xiachufang in the list?

- **Use:** No current user figure is published; the searches run for this catalog found none. (source: not disclosed)
- **Official connector:** No official MCP server or agent connector found. Checked on 2026-12-15.

## Other apps with the same loop

[Bilibili](bilibili.md) · [Dedao](dedao.md) · [Fanqie Novel](fanqie.md) · [Moji Weather](moji-weather.md) · [Toutiao](toutiao.md) · [Ximalaya](ximalaya.md) · [Calm](calm.md) · [Google News](google-news.md) · [Nike Run Club](nike-run-club.md) · [NYT Games](nyt-games.md)
