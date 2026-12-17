<img src="../icons/moji-weather.svg" alt="" width="56" height="56">

# Turn Moji Weather into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate Moji Weather. It rebuilds what the app is for:** Writes a "today for me" brief: it reads a public forecast and turns it into decisions for your own day, such as what to wear for the 8:10 bike commute and whether Saturday's hike still holds, each with the number behind it.

[简体中文](moji-weather.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/moji-weather.html) · Loop: `feed` · Blueprint: `catalog/moji-weather.json`

![Workflow for Moji Weather: Plan → Day → Forecast → Decide → Write → Check → Heads up → Deliver](../flows/moji-weather.svg)

## What job does it do for you?

Know what today's weather means for what I am about to do.

## What do you say, and what do you get?

- **You say:** I open Moji Weather every morning and still have to work out what it means. I live in Beijing and ride to work at 8:10. Just tell me at 6:45 what to wear and whether to take rain gear, and whether Saturday's hike in the Fragrant Hills is still on.
- **You get:** At 06:45 a four-line brief: "Ride at 8:10: 3°C, feels like minus 1, north wind force 4. Windproof jacket and gloves. No rain before 19:00, leave the raincoat at home. Air quality index 62, fine for riding. Saturday's hike holds for now: 20 percent chance of rain, checked again Friday at 18:00." The source and its 06:00 issue time are on the last line.

## What are the steps?

1. **Plan** Take the brief from `app.py plan`. Its topic is the decision to lead with and a queued request, such as Saturday's hike, comes first. List today's decision points from the profile with the place and the hour of each.
2. **Day** Read the day's fixed points from the profile and any message: commute hours, outdoor plans, who needs dressing. Each becomes a place and an hour to check.
3. **Forecast** (`web`) Fetch the public forecast for each place and hour on the list: temperature, feels-like, chance and amount of rain, wind, air quality and any official warning. Note the source and the time it was issued. Save the notes as `forecast.json`: `source`, `issued` with its time zone, `places` holding each place's hours (`time`, `temp`, `feels`, `rain_pct`, `rain_mm`, `wind`, `aqi`) and `warnings` (`place`, `kind`, `level`, `issuer`, `from`, `until`).
   - Without `web`: Ask the person to paste today's forecast for their places and work from that. If they cannot, send one line saying the forecast could not be checked today, and give no advice from memory.
4. **Decide** Turn each decision point into one decision using the forecast for that hour and the person's own thresholds in the profile: layers and rain gear for the commute, go, move or cancel for each plan. For a plan more than two days out, say it holds for now and name when it will be checked again. Put the decision points and the profile thresholds in `points.json` and run `kit.py weather --forecast forecast.json --points points.json --out brief.txt`: it takes each point's hours, picks clothes and rain gear by those thresholds, marks plans to reconsider when rain, wind or air passes them, puts warnings first and draws a first brief to edit. Any problem it lists, such as a stale forecast or a point with no forecast hour, is fixed before writing.
   - **You confirm**: Do these calls match your day?
5. **Write** Write the brief: one line per decision, the decision first and then the hour and the numbers behind it. Lead with any official warning, add the one thing that could change today, and end with the source and issue time. Keep it under 150 English words or 250 Chinese characters.
6. **Check** Compare every number in the brief with the forecast notes, and every hour with the person's schedule. Remove any line that rests on a forecast older than twelve hours or on no forecast at all.
   - **Goes back to Forecast**: Forecast older than 12 hours
7. **Heads up** Send one line now: when the rain starts, for how long, and what to take. The full brief follows.
   - **Only when**: Rain falls in a commute window
8. **Deliver** Send the brief as plain text. `app.py log UNIT_ID --title "..." --summary "..."`, and in the evening ask for a 1-5 rating and whether the clothing advice was too warm or too cold, then store it with `app.py rate last STARS --note "..."`.

## What does it ask you, once?

- Where do you live and work, and how and when do you travel between them?
- What do you do outdoors in a normal week: running, laundry on the balcony, school runs, weekend trips?
- Do you feel the cold or the heat more than most people, and is there an air quality level above which you change plans?
- What time should the brief arrive?

## How does it learn what you like?

A 1-5 rating per brief, and words such as I was cold, I did not need the raincoat, or too many lines.

It tunes: how warm the clothing advice runs, the chance of rain at which rain gear is advised, which decisions appear every day, how many lines the brief has.

## Which algorithm runs the loop?

**Recommender**. The same method as the recall, ranking and re-ranking pipeline behind the YouTube, TikTok and Toutiao feeds, cut down to one person.

1. Recall: queued requests, series in progress, interests and any candidates passed in
2. Score: affinity × freshness × length fit × series boost
3. Explore: Thompson sampling on each topic's Beta posterior, so untried topics still get turns
4. Re-rank: maximal marginal relevance, so one topic does not fill the whole day

It learns from: Stars per unit, notes such as "too long", and every `pick`.

## What does it check before delivering?

- Every temperature, percentage, wind level and air quality value in the brief matches the forecast notes for that place and hour.
- The brief names the forecast source and its issue time, and the forecast is no more than twelve hours old.
- When an official warning is in force for one of the person's places, the brief leads with it, names who issued it and never advises going out against it.
- Every line is a decision about this person's day, not a general description of the weather.
- If no forecast could be read, the message says so and contains no advice.

## What stays in Moji Weather?

The live radar map, minute-by-minute rain alerts where you are standing, typhoon tracks and push warnings. The agent reads a published forecast once or twice a day; for weather that is changing right now, look at the app or the official warning.

## What does the agent need?

Required: `write`. Better with: `web`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold moji-weather --out SKILLS_DIR
```

Full blueprint: [`catalog/moji-weather.json`](../../skills/anyapp-to-personalagents/catalog/moji-weather.json)

## Why is Moji Weather in the list?

- **Use:** No verified current figure was found. A press article dated 9 October 2026 claims 160 million monthly active users and a user base of 700 million, with no date and no source for either number, so both are low confidence. ([source](https://www.ctdsb.net/s522_202610/1629453.html))
- **Official connector:** No official MCP server or agent connector found. Checked on 2026-12-15.

## Other apps with the same loop

[Bilibili](bilibili.md) · [Dedao](dedao.md) · [Fanqie Novel](fanqie.md) · [Toutiao](toutiao.md) · [Xiachufang](xiachufang.md) · [Ximalaya](ximalaya.md) · [Calm](calm.md) · [Google News](google-news.md) · [Nike Run Club](nike-run-club.md) · [NYT Games](nyt-games.md)
