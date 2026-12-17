<img src="../icons/google-photos.svg" alt="" width="56" height="56">

# Turn Google Photos into a component of your personal agent

**With the open-source [AnyApp to Personal Agents](../../README.md) skill, your agent does not operate Google Photos. It rebuilds what the app is for:** Takes a folder of trip photos and returns a chosen album: the best 30 with captions, a day-by-day page and a short recap video, with the originals left untouched.

[简体中文](google-photos.zh.md) · [All 30 workflows](../../README.md#30-apps-30-workflows) · [Web page](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/apps/google-photos.html) · Loop: `studio` · Blueprint: `catalog/google-photos.json`

![Workflow for Google Photos: Intake → Choose → Caption → Page → Video → Deliver](../flows/google-photos.svg)

## What job does it do for you?

Turn a camera roll nobody looks at into something worth showing people.

## What do you say, and what do you get?

- **You say:** These are 412 photos from Lisbon in October. Make an album for my parents and a one-minute video.
- **You get:** An album page with 30 photos over 6 days, each with a one-line caption, a 75-second recap.mp4, and a note that day 4 had only rain photos. All 412 originals are unchanged.

## What are the steps?

1. **Intake** (`files`) `app.py job new --input PHOTOS...` opens the job and records a checksum of every photo. `kit.py photos --images PHOTOS... --out photos.json` puts them in the order they were taken, groups them by day, and marks each photo that is far less sharp than the rest (`soft`) or looks nearly the same as an earlier one (`like`).
2. **Choose** (`vision`) Look at every photo, with the marks in `photos.json` as hints and never as the decision. Drop blurred shots, closed eyes and near-duplicates, then keep the best ones for each day up to the size in the profile, making sure the must-have people and moments are in.
   - Without `vision`: Pick by time alone: one photo from each burst and an even spread across each day. Show the list by file name and ask the person to swap in their favourites before going on.
   - **You confirm**: Keep these picks?
3. **Caption** Write one short caption per chosen photo: where, who, and the one detail worth remembering. Use only what the photo shows or the person told you.
4. **Page** Copy the chosen photos into the album folder and write `album.md` there: a `## ` heading for each day, then one line `![caption](photo.jpg)` per photo, in order. `kit.py page --in album.md --out album.html` builds the page, and its result must show an empty `missing_images`. Add `--embed-images` when the person wants one file to send.
   - **Goes back to Choose**: A wanted photo was dropped
5. **Video** (`ffmpeg`) `kit.py video --images CHOSEN... --out recap.mp4 --seconds 2.5` makes the recap from the chosen photos in order.
   - Without `ffmpeg`: Skip the video, say that ffmpeg is not installed on this machine, and deliver the page alone.
6. **Deliver** Say how many photos were chosen out of how many and which days are thin. `app.py job done JOB --output ...`, then `app.py log` and ask for a 1-5 rating.
   - **Asks you first, every time**: Share only when you say so

## What does it ask you, once?

- Where is the folder of photos, and where should the album go?
- Who is the album for: you, family, or the friends who came along?
- Which people or moments must be in it?
- Do you want the recap video, and how long?

## How does it learn what you like?

The person swaps photos in or out, rewrites a caption, or rates the album from 1 to 5.

It tunes: what counts as a keeper: people, scenery or food, how many photos an album holds, caption length and tone.

## Which algorithm runs the loop?

**Creative bandit**. The same method as the template and creative testing of CapCut and ad platforms, where each style choice is an arm, cut down to one person.

1. Arms: every value of every style dimension the blueprint tracks
2. Sample: Thompson sampling on stars for that value
3. Recommend: the best value per dimension, or the best of the presets passed in

It learns from: Stars on units logged with those tags, and every `pick`.

## What does it check before delivering?

- No original was changed or moved: `app.py job done` reports originals_intact true.
- Every caption names only people and places the person confirmed or the photo plainly shows.
- Every day of the trip that has photos has at least one in the album.
- The page opens offline and every image on it loads: `kit.py page` reported no `missing_images`.

## What stays in Google Photos?

Backup, search across your whole library, face grouping and shared albums. Google Photos keeps everything; the agent turns one folder into something finished.

## What does the agent need?

Required: `write`, `files`. Better with: `vision`, `ffmpeg`. When a preferred capability is missing, the step falls back as written above and the agent says so.

## How do I get it?

Install the skill ([instructions](../../README.md#install)), then say the sentence above to your agent. Or generate the standalone skill yourself:

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold google-photos --out SKILLS_DIR
```

Full blueprint: [`catalog/google-photos.json`](../../skills/anyapp-to-personalagents/catalog/google-photos.json)

## Why is Google Photos in the list?

- **Use:** More than 1.5 billion people use Google Photos each month, and it stores over 9 trillion photos and videos (Google, 28 May 2025; no newer official figure found). ([source](https://blog.google/products/photos/google-photos-10-years-tips-tricks/))
- **Official connector:** No official MCP server or agent connector found. Google's own MCP server list, updated 2026-12-11, has no Photos server. Checked on 2026-12-15.

## Other apps with the same loop

[CamScanner](camscanner.md) · [Jianying](jianying.md) · [Google Translate](google-translate.md) · [Grammarly](grammarly.md) · [LinkedIn](linkedin.md) · [YouTube](youtube.md)
