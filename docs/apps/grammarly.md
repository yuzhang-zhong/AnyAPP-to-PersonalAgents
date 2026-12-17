<img src="../icons/grammarly.svg" alt="" width="56" height="56">

# Turn Grammarly into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate Grammarly. It rebuilds what the app is for:** Edits a draft in your own voice: returns a clean version and a short list of changes with reasons, and keeps a style sheet of the words you use and avoid that grows with every edit you accept or reject.

[简体中文](grammarly.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/grammarly.html) · Loop: `studio` · Blueprint: `catalog/grammarly.json`

![Workflow for Grammarly: Intake → Edit → Verify → Check → Deliver → Learn](../flows/grammarly.svg)

## What job does it do for you?

Send writing that is correct and clear without it sounding like someone else wrote it.

## What do you say, and what do you get?

- **You say:** Be my Grammarly for this update to the board. Tighten it, keep it sounding like me, and don't touch the numbers.
- **You get:** The update cut from 540 to 390 words, six changes each with a one-line reason, and one flag: "Q3" in paragraph 2 but "third quarter of 2025" in paragraph 4, left for you to settle.

## What are the steps?

1. **Intake** (`files`) Save the draft as a file and open a job with `app.py job new --input draft.md`. Note who it is for and what it must achieve.
2. **Edit** Read `style.md` in the state folder, then edit at the agreed weight: fix errors, cut filler, untangle long sentences, and keep the person's own words wherever they work.
   - **You confirm**: Accept or reject each change
3. **Verify** (`web`) For any usage, spelling or fact you are unsure of, look it up before changing it.
   - Without `web`: Leave the doubtful passage as written and list it under "not checked" so the person can decide.
4. **Check** Run `kit.py compare --source draft.md --result edited.md --no-longer`, and add `--avoid` with `avoid.txt` from the state folder once that file exists (leave `--no-longer` out when the person asked for more). A number it lists as missing or added, or a word to avoid that it finds, is put right or becomes a flag. Then compare the edit with the original sentence by sentence: where an edit would change the meaning, a name or a commitment, restore the original and flag it instead.
   - **Goes back to Edit**: The meaning changed
5. **Deliver** Return the clean version first, then up to eight changes with a one-line reason each, then the flags. `app.py job done JOB --output edited.md` and `app.py log`.
6. **Learn** When the person accepts or rejects a change, add one line to `style.md`: a word they keep, a word they never use, or a habit to respect. A word they never use also goes on a line of its own in `avoid.txt` beside it, which `kit.py compare --avoid` reads. `app.py rate last STARS --note` records how the edit landed.

## What does it ask you, once?

- Paste two or three things you wrote and were happy with, so the editor can hear your voice.
- Which words or habits do you never want in your writing?
- How heavy should edits be: fix errors only, tighten, or rewrite freely?
- Which language and variety do you write in, and for whom most often?

## How does it learn what you like?

Which changes the person accepts, which they reject, and a 1-5 rating of the edit.

It tunes: the style sheet: words to use and words to avoid, how heavy the edits are, how formal each kind of writing is, which changes are explained.

## Which algorithm runs the loop?

**Creative bandit**. The same method as the template and creative testing of CapCut and ad platforms, where each style choice is an arm, cut down to one person.

1. Arms: every value of every style dimension the blueprint tracks
2. Sample: Thompson sampling on stars for that value
3. Recommend: the best value per dimension, or the best of the presets passed in

It learns from: Stars on units logged with those tags, and every `pick`.

## What does it check before delivering?

- No fact, number, name, date or commitment differs from the original unless it is listed as a flag.
- No word from the avoid list appears in the edited version.
- Every change in the list has a reason, and the list has at most eight items.
- The edited version is no longer than the original unless the person asked for more.

## What stays in Grammarly?

Checking as you type inside every app and browser field. The agent edits a draft you hand it; it does not sit in your keyboard.

## What does the agent need?

Required: `write`, `files`. Better with: `web`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold grammarly --out SKILLS_DIR
```

Full blueprint: [`catalog/grammarly.json`](../../skills/anyapp-to-personalagents/catalog/grammarly.json)

## Why is Grammarly in the list?

- **Use:** More than 40 million daily users and 50,000 organizations (company press release, 29 October 2025, when the company took the name Superhuman). ([source](https://www.businesswire.com/news/home/20251029236844/en))
- **Official connector:** No official MCP server or agent connector found for the Grammarly writing assistant. Its sibling products Superhuman Mail and Superhuman Docs do have connectors. Checked on 2026-12-15.

## Other apps with the same loop

[CamScanner](camscanner.md) · [Jianying](jianying.md) · [Google Photos](google-photos.md) · [Google Translate](google-translate.md) · [LinkedIn](linkedin.md) · [YouTube](youtube.md)
