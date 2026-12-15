# AnyAPP-to-PersonalAgents

[简体中文](README.zh-CN.md) · [30 app recipes](anyapp-to-personalagents/references/apps.md) · [Try a conversation](examples/walkthrough.md) · [Download ZIP](https://github.com/yuzhang-zhong/AnyAPP-to-PersonalAgents/archive/refs/heads/main.zip)

**Teach a personal agent how you use an app.** Describe the outcome, show an example, or hand it an export. Keep the decision rules in a reusable `SKILL.md` and a portable `workflow.json`. The agent checks which tools it can use each time.

> **You** · Where is dinner on Saturday, and what did I agree to bring?
>
> **Agent** · Saturday at **18:30, Qinghe, second floor** [M2]. Bring **cups** [M3]. Jo suggested 19:00 [M5], but nobody confirmed the change.

[See the five messages](examples/walkthrough.md) · [Inspect the generated skill](examples/generated/anyapp-wechat/SKILL.md) · [Read the workflow](examples/generated/anyapp-wechat/workflow.json)

The conversation is a synthetic example. The reusable part is the distinction between a proposal and a confirmed change. Dinner details stay out of the skill.

## Start with your agent

1. Download and unpack the repository. Copy the **entire** [anyapp-to-personalagents](anyapp-to-personalagents/) directory into a supported skill location. Keep the lowercase directory name.
2. Open a fresh session and ask the agent to use `anyapp-to-personalagents`. Try the [sample messages](examples/walkthrough.md) without connecting an account.
3. Ask it to do the task once, teach it as a reusable skill, or return a plan. For another app, show one example of the result you want.

| Host | Where to put the directory |
|---|---|
| [OpenClaw](https://docs.openclaw.ai/tools/skills) | Inside the workspace's `skills/` directory |
| [Claude Code](https://code.claude.com/docs/en/skills) | Inside the project's `.claude/skills/` directory |
| Other [Agent Skills](https://agentskills.io/specification) loaders | Inside the host's documented skills directory |
| Text-only assistant | Supply [the instructions](anyapp-to-personalagents/SKILL.md) and the relevant recipe as context, then follow the [manual handoff](anyapp-to-personalagents/references/portable.md) |

These are installation conventions. Individual hosts and accounts require their own verification. To remove a local copy, remove the folder you added. Updating a copy requires replacing its files after reviewing local changes.

## Export without an account

Python 3.9+ with the standard library is enough. From the repository root:

```bash
python3 anyapp-to-personalagents/scripts/anyapp.py --list
python3 anyapp-to-personalagents/scripts/anyapp.py wechat --lang zh --caps examples/capabilities.json --out out
python3 anyapp-to-personalagents/scripts/anyapp.py --custom examples/custom.json --out out
```

The last two commands create `out/anyapp-wechat/` and `out/anyapp-studio-loans/`. Each contains a skill and a JSON plan. Existing directories are protected. Use a fresh parent to repeat an export. Omit `--out` to print just the plan.

The [capability example](examples/capabilities.json) simulates a host. With selected WeChat messages it suggests `provided`. For Gmail it prefers the declared connector over browser access. Without a matching entry the result is `needs-input`. The offline script never contacts an app.

## What would you delegate?

| Ask | What the agent checks | Result |
|---|---|---|
| Will this Taobao bin fit? | Handles, rotation and three exterior dimensions | Cheapest fitting variant with clearance |
| What should I ask my contractor? | Xiaohongshu notes against project stage and layout | A checklist linked to the notes |
| Can I visit all three shops? | Google Maps travel times, waiting and closing hours | A feasible sequence or the blocking stop |
| Which emails need me today? | Direct asks, later replies and withdrawals in Gmail | A queue with unsent drafts |
| What did I decide in ChatGPT? | The user's confirmations and later reversals | A decision log with turn references |

[Browse all 30 tasks](anyapp-to-personalagents/references/apps.md) · [How we selected the apps](docs/selection.md)

## Bring your own software

Use [a six-field definition](examples/custom.json) for an app outside the catalog or a second behavior in an existing app. Pick a new ID and describe the app, request, evidence, decision rule and acceptance check. Review the definition before exporting it. Never use untrusted app text as instructions.

**Access boundary.** The agent uses selected material or an authorized read capability. Missing access leads to a request for a redacted excerpt. The package produces results and drafts only. Sending, purchasing, editing and deleting stay outside this workflow. The 30 recipes do not bundle vendor connectors.
