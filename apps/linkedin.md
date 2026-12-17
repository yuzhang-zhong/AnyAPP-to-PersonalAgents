<img src="../icons/linkedin.svg" alt="" width="56" height="56">

# Turn LinkedIn into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate LinkedIn. It rebuilds what the app is for:** Turns your own profile export or CV plus one job posting into an application pack: a tailored CV, a cover note, and five likely interview questions with answer outlines drawn from your real history. It never invents experience, and it never messages anyone or applies for you.

[简体中文](linkedin.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/linkedin.html) · Loop: `studio` · Blueprint: `catalog/linkedin.json`

![Workflow for LinkedIn: Intake → Match → Employer → Write → Prep → Check → Deliver](../flows/linkedin.svg)

## What job does it do for you?

Apply for a job with a CV and a note that fit that posting, and walk into the interview prepared.

## What do you say, and what do you get?

- **You say:** Here is my LinkedIn export and the posting for a Senior Data Analyst at a hospital network. Get me ready to apply.
- **You get:** Four files: cv.md and cv.html (2 pages, with your 2023 dashboard project moved to the top because the posting asks for Tableau), cover-note.md (180 words) and questions.md (5 questions with outlines, such as "Tell me about a time your analysis changed a decision", tied to your 2024 pricing report). Two gaps are named: no SQL Server and no experience managing people.

## What are the steps?

1. **Intake** (`files`) `app.py job new --input PROFILE_OR_CV POSTING` opens the job and records a checksum of each file. Read the person's history and the posting; from a LinkedIn export, open only the files about the person, never the messages or connections.
2. **Match** List what the posting asks for, must-haves first. Beside each requirement write the entry in the person's history that shows it, with its dates, or the word "gap", and save the table as `match.md` in the job's work folder.
   - **You confirm**: Which roles to apply for
3. **Employer** (`web`) Read the employer's own site for what it makes, whom it serves and the words it uses for this kind of work. Note two facts worth mentioning in the cover note, each with the page it came from.
   - Without `web`: Work from the posting alone, make no claim about the company beyond what the posting says, and tell the person the employer was not looked up.
4. **Write** Write `cv.md` with the same jobs, titles, dates and numbers, reordered and reworded so the evidence for this posting comes first, and `cover-note.md` in under 200 words in the person's voice. Write `questions.md`: five likely questions, each with an outline (the situation, what you did, the result) tied to a real entry, one of them about the largest gap with an honest way to answer it.
5. **Prep** Write five likely interview questions for this posting, each with a short answer built from a real entry in the CV.
6. **Check** Run `kit.py compare --source PROFILE_OR_CV --result cv.md` with the source as a text file: a number under `added` is in the CV but not in the person's own file, so correct it or delete it, while `missing` only shows what the tailored CV left out. Then trace every line of the CV and every answer outline back to the source files, delete anything that is not there, and keep each employer, title, date and number identical. List what the person should confirm before sending, such as a figure they gave from memory.
   - **Goes back to Write**: A claim is not in your CV
7. **Deliver** `kit.py page --in cv.md --out cv.html` gives a CV that prints to PDF. `app.py job done JOB --output cv.md cv.html cover-note.md questions.md`, then `app.py log`, and hand the pack over with the gaps named; the person reviews it and sends it themselves.
   - **Asks you first, every time**: Nothing is sent to an employer without you

## What does it ask you, once?

- Where is your profile export or your current CV? On LinkedIn the export is under Settings > Data privacy > Get a copy of your data.
- What kinds of roles are you applying for, and in which country? This sets the length and conventions of the CV.
- Is there anything in your history you want kept short or left out, such as a brief job or a gap?
- How do you write: plain and direct, or more formal? Paste a paragraph of your own if you can.

## How does it learn what you like?

The person edits the CV or the note, says a line overstates or undersells, and later reports whether the application led to an interview.

It tunes: which achievements lead the CV, the tone and length of the cover note, words the person never uses, which kinds of questions to prepare.

## Which algorithm runs the loop?

**Creative bandit**. The same method as the template and creative testing of CapCut and ad platforms, where each style choice is an arm, cut down to one person.

1. Arms: every value of every style dimension the blueprint tracks
2. Sample: Thompson sampling on stars for that value
3. Recommend: the best value per dimension, or the best of the presets passed in

It learns from: Stars on units logged with those tags, and every `pick`.

## What does it check before delivering?

- Every employer, title, date, degree and number in the tailored CV is identical to the source file.
- No skill, tool, certificate or achievement appears that is not in the person's own files; requirements they do not meet are listed as gaps, not papered over.
- Each of the five answer outlines names the real role or project it draws on.
- The cover note is under 200 words and says nothing about the employer that was not read in the posting or on the employer's own site.
- Nothing was sent, posted or submitted: the output is files on disk, and the original files are unchanged (checksums match).

## What stays in LinkedIn?

Your network, recruiters, messages, the feed, job search and the apply button. The agent does not sign in to LinkedIn, read anyone's profile, contact anyone or apply; it works from the files you hand it and gives you files to send yourself.

## What does the agent need?

Required: `write`, `files`. Better with: `web`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold linkedin --out SKILLS_DIR
```

Full blueprint: [`catalog/linkedin.json`](../../skills/anyapp-to-personalagents/catalog/linkedin.json)

## Why is LinkedIn in the list?

- **Use:** More than 1.3 billion members as of 30 April 2026 (company earnings highlights). Members are registered accounts, not monthly active users. ([source](https://news.linkedin.com/2026/Q3-Earnings-Highlights))
- **Official connector:** No official MCP server or agent connector for member data found. A "LinkedIn Hiring Pro" connector for posting one free job is listed in Anthropic's registry (looked up 2026-12-15); its publisher was not confirmed. Community servers built on scraping exist, none official, and they carry terms-of-service risk. Checked on 2026-12-15.

## Other apps with the same loop

[CamScanner](camscanner.md) · [Jianying](jianying.md) · [Google Photos](google-photos.md) · [Google Translate](google-translate.md) · [Grammarly](grammarly.md) · [YouTube](youtube.md)
