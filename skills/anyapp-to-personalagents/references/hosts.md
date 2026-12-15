# Installing on each host

Two things get installed: this skill, and each app skill it generates. Both are plain
Agent Skills folders with a `SKILL.md` at the root, so every host below can load them.

- Repository: `yuzhang-zhong/anyapp-to-personalagents`
- Skill folder in the repository: `skills/anyapp-to-personalagents`

Commands on this page come from each host's own documentation. The local installs marked
"tested" were run with this version (2.20) on OpenClaw 2026.12.12 and Hermes Agent 0.19.0 on
2026-12-15: OpenClaw lists the skill and a generated Chinese Zhihu skill as
ready and visible to the model, and Hermes lists both as enabled. Versions 2.1 to 2.19
were loaded the same way. No full agent turn was run on those two hosts.
Separately, fresh agent sessions ran eight requests end to end with version 2.0 and two more
with 2.1; 2.1 and 2.2 fix what they found, and 2.3 to 2.19 fix what walk-throughs by hand of the
guide, Jianying, Ximalaya, writing, photo, scan,
video, recipe, money, training, flashcard, travel, weather, news and question blueprints found, and the wording of the Chinese text. OpenClaw 2026.12.12 needs Node 24.16 or newer.

## This skill

### OpenClaw

`openclaw skills install git:owner/repo` expects `SKILL.md` at the repository root. This
skill sits in a subfolder, so clone first and install from the local path (tested):

```bash
git clone https://github.com/yuzhang-zhong/anyapp-to-personalagents
openclaw skills install ./anyapp-to-personalagents/skills/anyapp-to-personalagents
openclaw skills info anyapp-to-personalagents
```

The skill lands in the workspace skills folder, `~/.openclaw/workspace/skills` by default.
Copying the folder there by hand gives the same result (tested). Add `--global` to install
into the shared folder `~/.openclaw/skills` instead. `openclaw skills check` lists which
skills are ready.

### Hermes Agent

```bash
hermes skills install yuzhang-zhong/anyapp-to-personalagents/skills/anyapp-to-personalagents
hermes skills list
```

The argument is `owner/repo/path-to-skill-folder`. Installs from GitHub are security-scanned,
and requests without a GitHub login are limited to 60 an hour. A plain copy also works
(tested): `cp -r skills/anyapp-to-personalagents ~/.hermes/skills/`, after which the skill is
listed as `local`. Hermes has no lint or validate command for skills.

### Claude Code

As a plugin, using the marketplace file in this repository:

```bash
claude plugin marketplace add yuzhang-zhong/anyapp-to-personalagents
claude plugin install anyapp-to-personalagents@anyapp-to-personalagents
```

Or as a personal skill: copy the skill folder to `~/.claude/skills/anyapp-to-personalagents/`.
For one project only, use `.claude/skills/` inside that project.

### Codex

Codex scans `.agents/skills` from the current folder up to the repository root, and
`$HOME/.agents/skills`. Copy the skill folder into one of them, or ask Codex to install it
with `$skill-installer`.

### gh skill install

GitHub CLI 2.90 or later:

```bash
gh skill install yuzhang-zhong/anyapp-to-personalagents anyapp-to-personalagents --agent claude-code --scope user
```

`--agent` also accepts `codex`, `openclaw`, `cursor` and `gemini-cli`, among others. The manual
page lists no `hermes` value, so use the Hermes command above. `--scope` is `project` or `user`.
The command finds skills under `skills/*/SKILL.md`, which is the layout of this repository.

## A generated app skill

`anyapp.py scaffold ID --out DIR` writes `DIR/my-<id>/` with `SKILL.md`, `blueprint.json`,
`scripts/app.py` and `scripts/kit.py`. Point `--out` at the folder the host already scans,
and the new skill is installed with no further step, for example
`python3 scripts/anyapp.py scaffold ximalaya --out ~/.hermes/skills`:

| Host | `--out` value | Notes |
|---|---|---|
| OpenClaw | `~/.openclaw/workspace/skills` | the workspace skills folder; it wins over a shared copy of the same name |
| Hermes Agent | `~/.hermes/skills` | shows up as `local` in `hermes skills list` |
| Claude Code | `~/.claude/skills` | personal skills; `.claude/skills` for one project |
| Codex | `.agents/skills` | inside the project; `~/.agents/skills` for every project |

OpenClaw also reads `<workspace>/.agents/skills`. Newer Hermes builds read `.agents/skills` in a
git repository too, but only after `hermes skills trust` is run there, and the 0.19.0 release
on PyPI does not. Use `~/.hermes/skills` for Hermes to be safe.

`--name` changes the skill name and `--force` replaces an existing folder.

## Limits the generated skill already meets

- OpenClaw's bundled validator: name of lowercase letters, digits and hyphens, at most 64
  characters; description at most 1024 characters with no `<` or `>`; no unknown top-level
  frontmatter keys.
- Hermes: name at most 64 characters, description at most 1024. Only the first 4000 characters
  of `SKILL.md` are read for the skill listing.
- Claude Code: the description is cut at 1536 characters in the skill listing.

The generated `SKILL.md` has only `name` and `description` in its frontmatter, with a
description of at most 1000 characters, so it passes on all of them.

## Scheduling

Blueprints with `rhythm.trigger: schedule` want to run on a rhythm, for example every morning.

- If the host has its own scheduler, use it. Have it start the agent with the skill at the
  time in the blueprint, and tell the person how to stop it.
- If the host has no scheduler, run on demand. `python3 scripts/app.py today` says whether a
  unit is due (`nothing_due`, `briefs_needed`) and lists the commands to run next.

Either way the agent calls `app.py today` first, so a run that starts late or twice does the
right amount of work. State lives in `~/.anyapp/<id>/`, outside every host's skills folder, so
moving a skill between hosts keeps its history.
