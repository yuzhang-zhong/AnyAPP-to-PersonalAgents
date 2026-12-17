<img src="../icons/google-translate.svg" alt="" width="56" height="56">

# Turn Google Translate into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate Google Translate. It rebuilds what the app is for:** Translates a document the way you write: it keeps a personal glossary of your job titles, product names and preferred terms, works through the file section by section, and returns the translation, a list of the choices it made and anything it is unsure about. It is not a sworn or legal translation, and it says so.

[简体中文](google-translate.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/google-translate.html) · Loop: `studio` · Blueprint: `catalog/google-translate.json`

![Workflow for Google Translate: Intake → Terms → Translate → Verify → Check → Deliver](../flows/google-translate.svg)

## What job does it do for you?

Get a document into another language so that its reader can act on it.

## What do you say, and what do you get?

- **You say:** Translate this 6-page product brief from Chinese into English for our US distributor. My title is Product Director, the device is always called Lingxi Hub, and I write plainly.
- **You get:** Three files: brief.en.md, with your title and the device name rendered the same way all 23 times they appear; choices.md with 9 choices, such as one 70-character sentence split in two and "赋能" rendered as "help"; and unsure.md with 2 items, one of them the English name of an industry standard that could not be confirmed. A line at the top says this is not a certified translation.

## What are the steps?

1. **Intake** (`files`) `app.py job new --input FILE --preset zh-en` opens the job with the language pair as its preset. Note who will read the translation and why; if it is for a court, a visa, a notary or any other use that requires a sworn or certified translation, say at once that this cannot serve as one and that an accredited translator is needed.
2. **Terms** Read `glossary.md`, then scan the document for names, titles, product names and terms that recur. Use the glossary wherever it applies, propose a rendering for each new term, and ask the person about no more than five that matter most. Each settled term is one line in `glossary.md`, written `source = target`.
   - **You confirm**: Approve the glossary
3. **Translate** Translate one section at a time into the job's work folder, keeping headings, lists, tables, numbers and formatting marks in place. Write the way the person writes, and note each real choice as you make it: a term, a tone, a sentence split or merged, a phrase left in the original.
   - **Repeats, up to 6 rounds**: until Every section is translated
4. **Verify** (`web`) Look up the established translation of every official name in the document: organisations, laws, standards, published works and places.
   - Without `web`: Keep the original name in brackets after your rendering and put it on the unsure list, marked as not looked up.
5. **Check** Run `kit.py compare --source SOURCE --result TRANSLATION --terms GLOSSARY --structure` on the two as text files, with `glossary.md` from the state folder as GLOSSARY. It lists each number that is in one text and not in the other, each glossary term whose agreed rendering appears less often than the term, and a difference in the number of headings or paragraphs. Settle every item: correct it, or explain it in `choices.md`. Then compare source and translation section by section for what counting cannot see: nothing dropped, nothing added, every name and unit identical. Last, read the translation on its own and rewrite any sentence that still follows the word order of the source.
   - **Goes back to Translate**: A number or term drifted
   - **Goes back to Terms**: A recurring term is not in the glossary
6. **Deliver** Return three files: the translation, `choices.md` with a one-line reason for each choice, and `unsure.md` with the source sentence and the alternatives for each doubt. `app.py job done JOB --output ...` and `app.py log`; when the person corrects a term, add it to `glossary.md` as a line `source = target` and record `app.py rate last STARS --note "..."`.

## What does it ask you, once?

- Which languages do you translate between, and which variant: US or British English, simplified or traditional Chinese?
- Who usually reads your translations: clients, colleagues, officials, friends?
- What are your fixed terms? Give your job title, company and product names, and any word you always render one way.
- When a sentence can be faithful or natural but not both, which do you want by default?

## How does it learn what you like?

The person corrects a term, rewrites a sentence, or says a passage reads like a translation.

It tunes: the glossary, how freely sentences are restructured, the register for each kind of reader, which choices are worth listing.

## Which algorithm runs the loop?

**Creative bandit**. The same method as the template and creative testing of CapCut and ad platforms, where each style choice is an arm, cut down to one person.

1. Arms: every value of every style dimension the blueprint tracks
2. Sample: Thompson sampling on stars for that value
3. Recommend: the best value per dimension, or the best of the presets passed in

It learns from: Stars on units logged with those tags, and every `pick`.

## What does it check before delivering?

- Every section of the source has a counterpart in the translation, and every number, date, name and unit matches the source.
- Each glossary term is rendered the same way every time it appears.
- The choices list and the unsure list are both delivered; an empty one says that it is empty.
- The delivery states that this is not a sworn, certified or legal translation.
- The original file is unchanged (checksums match).

## What stays in Google Translate?

Pointing the camera at a sign, live conversation, offline language packs and the quick lookup of a word or a sentence. Use Google Translate when speed matters and the agent for a document that goes out under your name. Sworn, certified and legal translation belongs to an accredited human translator.

## What does the agent need?

Required: `write`, `files`. Better with: `web`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold google-translate --out SKILLS_DIR
```

Full blueprint: [`catalog/google-translate.json`](../../skills/anyapp-to-personalagents/catalog/google-translate.json)

## Why is Google Translate in the list?

- **Use:** No current usage figure was checked for this blueprint. (source: not disclosed)
- **Official connector:** No official MCP server or agent connector found. Google's own MCP server list (docs.cloud.google.com/mcp/supported-products, updated 2026-12-11) has no Translate server. Checked on 2026-12-15.

## Other apps with the same loop

[CamScanner](camscanner.md) · [Jianying](jianying.md) · [Google Photos](google-photos.md) · [Grammarly](grammarly.md) · [LinkedIn](linkedin.md) · [YouTube](youtube.md)
