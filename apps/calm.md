<img src="../icons/calm.svg" alt="" width="56" height="56">

# Turn Calm into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate Calm. It rebuilds what the app is for:** Writes and voices a wind-down for you each night: a sleep story or a guided breathing session in a setting you choose, paced slowly and never the same twice. It is relaxation, not therapy, and it says so.

[简体中文](calm.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/calm.html) · Loop: `feed` · Blueprint: `catalog/calm.json`

![Workflow for Calm: Listen → Care → Plan → Write → Check → Voice → Deliver](../flows/calm.svg)

## What job does it do for you?

Switch off at the end of the day and drift toward sleep with something calm in my ears.

## What do you say, and what do you get?

- **You say:** I fall asleep to Calm sleep stories but I have heard my favourites too many times. Make me a new one every night at 10:30, about 15 minutes, on a night train through Norway or somewhere like it.
- **You get:** At 22:30 a 15-minute MP3, "The night train to Narvik": about 1,500 words in a slow, steady voice that opens with one line saying this is relaxation, not therapy. The next night is a different setting, a lighthouse keeper's last round, and after you say "too much happening" the stories get quieter.

## What are the steps?

1. **Listen** Read what the person said today before anything else. If they mention weeks of poor sleep, panic, deep low mood or thoughts of harming themselves, say plainly that this is not therapy or medical care, encourage them to see a doctor or a mental health professional, and point to local emergency services or a crisis line if they may be in danger now.
2. **Care** Skip the story tonight. Say plainly that what they describe deserves more than an audio track, suggest talking to someone they trust or a doctor, and give a crisis line if they mention danger. Offer a short breathing track only if they ask.
   - **Only when**: Weeks of poor sleep, panic or low mood
3. **Plan** Take the brief from `app.py plan`; a queued request for tonight comes first. Choose story or breathing, the setting, and one slow line of movement through it, such as a train crossing a valley as the lights go out.
   - **You confirm**: Tonight's theme and length
4. **Write** Write for a slow voice. Start from about 100 English words or 170 Chinese characters for each minute of speech, and put every pause on its own line as `[pause 8]` (seconds); a blank line is only a breath. Voice engines differ by a third or more, so size the script with `kit.py tts --sample`, not by counting. Use the second person and the present tense, plain sensory detail and no plot tension, and let the sentences grow longer and quieter toward the end. For breathing, keep to gentle counts such as in for four and out for six, with no long holds, and say that breathing normally is always fine.
5. **Check** Read the script once as a tired listener. Cut anything that wakes the mind: surprise, danger, bright light, work, phones, clocks, questions to answer. Cut any claim that the session treats insomnia, anxiety or any condition, and anything on the person's leave-out list.
   - **Goes back to Write**: Too stimulating for bedtime
6. **Voice** (`tts`) `kit.py tts --in session.md --out tonight.mp3 --rate 0.85` records it in one soft, steady voice, slowed where the voice engine allows. Put each silence on its own line as `[pause 8]` (seconds); every other line is read exactly as written, so leave out stage directions. Before recording, `--sample` voices the opening, measures this engine's pace and gives `full_estimate_seconds` for the whole script; lengthen or trim until it matches the brief. If the measured pace is still fast for a wind-down, lower `--rate` (0.7 is fine) and say which rate you used. The sample is written beside the output as `tonight.sample.mp3`; do not send it. Keep the same voice every night unless the person asks for another.
   - Without `tts`: Deliver the script as a read-aloud page with `kit.py page`, which the phone's own screen reader can speak, and say that no voice engine is installed. `pip install edge-tts` adds one.
7. **Deliver** Send the audio with its title and length in one short line, and ask nothing at bedtime. Record it with `app.py log UNIT_ID --title "..." --file tonight.mp3 --topic SETTING`. The next day, ask for a 1-5 rating and one word such as too long or too busy, and store it with `app.py rate last STARS --note "..."`.

## What does it ask you, once?

- Which settings calm you? Name a few, such as rain on a cabin roof, a night train or a slow walk on a beach.
- A story to follow, guided breathing, or a mix of both?
- When do you go to bed, and how many minutes should a session last?
- Is there anything a session should leave out, such as water, heights, or being asked to hold your breath?

## How does it learn what you like?

A 1-5 rating the next day, and words such as too long, too much happening, or I was asleep before the end.

It tunes: which settings come back, session length, the balance of story and breathing, how much happens in a story.

## Which algorithm runs the loop?

**Recommender**. The same method as the recall, ranking and re-ranking pipeline behind the YouTube, TikTok and Toutiao feeds, cut down to one person.

1. Recall: queued requests, series in progress, interests and any candidates passed in
2. Score: affinity × freshness × length fit × series boost
3. Explore: Thompson sampling on each topic's Beta posterior, so untried topics still get turns
4. Re-rank: maximal marginal relevance, so one topic does not fill the whole day

It learns from: Stars per unit, notes such as "too long", and every `pick`.

## What does it check before delivering?

- The script holds no suspense, danger, loud event, deadline or question the listener must answer.
- It makes no claim to treat or cure anything, and the first session and the skill's own description say it is relaxation and not therapy or medical advice.
- If the person described serious sleep or mental-health trouble, the reply pointed them to a doctor or mental health professional, and to emergency help if they may be in danger, before any session was offered.
- Breathing guidance has no hold longer than four seconds and tells the listener to return to normal breathing if it feels uncomfortable.
- The finished audio is within 15 percent of the length in the brief (measure the file, or use `full_estimate_seconds` from `tts --sample` before recording), and it plays to the end.
- The setting and the opening line were not used in the last fourteen sessions.

## What stays in Calm?

The recorded library: sleep stories read by well-known narrators, music, soundscapes, and meditation courses led by teachers. The agent writes a new session for you each night; it adds no background music or sounds, copies nothing from Calm, and is no substitute for care from a doctor or therapist.

## What does the agent need?

Required: `write`. Better with: `tts`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold calm --out SKILLS_DIR
```

Full blueprint: [`catalog/calm.json`](../../skills/anyapp-to-personalagents/catalog/calm.json)

## Why is Calm in the list?

- **Use:** Calm's press page states over 180 million downloads, a cumulative count and not active users; the page is undated and was current as of 19 November 2026. Sacra, a third party, puts paying subscribers at more than 4 million, undated. No monthly active user figure was found. ([source 1](https://www.calm.com/blog/press) · [source 2](https://www.sacra.com/c/calm))
- **Official connector:** No official MCP server or agent connector found. Checked on 2026-12-15.

## Other apps with the same loop

[Bilibili](bilibili.md) · [Dedao](dedao.md) · [Fanqie Novel](fanqie.md) · [Moji Weather](moji-weather.md) · [Toutiao](toutiao.md) · [Xiachufang](xiachufang.md) · [Ximalaya](ximalaya.md) · [Google News](google-news.md) · [Nike Run Club](nike-run-club.md) · [NYT Games](nyt-games.md)
