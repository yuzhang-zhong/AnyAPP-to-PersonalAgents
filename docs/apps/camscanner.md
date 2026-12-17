<img src="../icons/camscanner.svg" alt="" width="56" height="56">

# Turn CamScanner into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate CamScanner. It rebuilds what the app is for:** Takes a folder of scans and photos of paper and returns named, dated, searchable documents plus one table of what each contains: who sent it, the amount, the date that matters.

[简体中文](camscanner.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/camscanner.html) · Loop: `studio` · Blueprint: `catalog/camscanner.json`

![Workflow for CamScanner: Intake → Read → Sort → File → Index → Check → Deliver](../flows/camscanner.svg)

## What job does it do for you?

Get paper into the phone as clean, findable documents.

## What do you say, and what do you get?

- **You say:** Here are 43 scans from this year's paperwork. File them and tell me what I still owe.
- **You get:** 43 files renamed like "2026-03-14 State Grid electricity bill.pdf" in folders by year and category, an index.csv, and a page listing 3 bills still due with their dates.

## What are the steps?

1. **Intake** (`files`) `app.py job new --input FILES...` opens the job and records a checksum of every file. Never edit or delete the originals.
2. **Read** (`vision`) Read each page: look at the image yourself, or run OCR. Record the document type, sender, date, amounts and any reference number, with the page each came from.
   - Without `vision`: Use local OCR (`tesseract`) if `kit.py caps` shows it. If there is neither, sort by file name and date only, and list the files that still need a human look.
   - **Repeats, up to 2 rounds**: until Every page has a type and a date
3. **Sort** Group the documents by year and type and propose a name for each, `YYYY-MM-DD sender type`. This is the folder plan.
4. **File** Copy each document to the output folder under the agreed name, grouped by year and category. A document photographed as several pages becomes one PDF: `kit.py pdf --images PAGE1 PAGE2 ... --out NAME.pdf`, pages in reading order.
   - **Asks you first, every time**: Approve the folder plan before anything is renamed or moved
5. **Index** Write `index.csv` with one row per document: new name, type, sender, date, amount, reference, original file. Add a page with `kit.py page` that lists what needs action and by when.
6. **Check** `app.py job done JOB --output ... --index index.csv` checks that every input appears exactly once in the index's original-file column and that no new name repeats; fix what it lists and run it again. Re-read three documents at random and compare each field with the page.
   - **Goes back to Read**: A total does not add up
   - **Goes back to Sort**: A document is in the wrong folder
7. **Deliver** Report how many were filed, which could not be read and what needs action soonest. Then `app.py log`.

## What does it ask you, once?

- Where are the scans, and where should the filed copies go?
- How do you want files named? Default: date, sender, what it is.
- Which facts do you look up most: amounts, due dates, policy numbers, names?

## How does it learn what you like?

The person renames or moves a file, or says a field is wrong.

It tunes: the naming rule, the category list, which fields the index carries.

## Which algorithm runs the loop?

**Creative bandit**. The same method as the template and creative testing of CapCut and ad platforms, where each style choice is an arm, cut down to one person.

1. Arms: every value of every style dimension the blueprint tracks
2. Sample: Thompson sampling on stars for that value
3. Recommend: the best value per dimension, or the best of the presets passed in

It learns from: Stars on units logged with those tags, and every `pick`.

## What does it check before delivering?

- Input count equals index rows, and no original was changed (checksums match).
- Every amount and date in the index was read from the page, never guessed; unreadable fields are left blank and flagged.
- No two documents share a name.

## What stays in CamScanner?

Taking the picture, edge detection and flattening the page. Scan with the app; hand the pile to the agent.

## What does the agent need?

Required: `write`, `files`. Better with: `vision`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold camscanner --out SKILLS_DIR
```

Full blueprint: [`catalog/camscanner.json`](../../skills/anyapp-to-personalagents/catalog/camscanner.json)

## Why is CamScanner in the list?

- **Use:** Its parent INTSIG reports 199 million monthly active users across its main consumer products in the first half of 2026; CamScanner alone is not broken out. ([source](https://m.tech.china.com/articles/20260821/202608211946407.html))
- **Official connector:** None for the app. The parent's TextIn OCR service has an MCP server, which is a developer tool, not the app. Checked on 2026-12-15.

## Other apps with the same loop

[Jianying](jianying.md) · [Google Photos](google-photos.md) · [Google Translate](google-translate.md) · [Grammarly](grammarly.md) · [LinkedIn](linkedin.md) · [YouTube](youtube.md)
