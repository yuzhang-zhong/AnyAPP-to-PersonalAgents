# From a group chat to a dinner card · 从群聊到聚餐卡

These are synthetic messages. The expected answer below illustrates an agent applying
the recipe. The Python exporter creates instructions and a plan. It does not read chats.

## Copy into a personal agent · 复制给助手

> Use AnyAPP-to-PersonalAgents on the messages below. I am Lin. Where and when is Saturday dinner? What did I agree to bring? Cite message IDs and flag anything undecided. Do not send messages.
>
> 我是小林。只看下面几条微信消息，告诉我周六聚餐的时间、地点和我要带的东西。标上消息编号，有争议的单列，不发消息。

| ID | Time | Speaker | Text |
|---|---|---|---|
| M1 | 12:03 | Jo | 周六六点老地方见？ / Same place Saturday at six? |
| M2 | 12:08 | Mei, organizer | 老地方没位了。订好了，周六 18:30 青禾店二楼。 / Booked Qinghe, second floor, Saturday 18:30. The old place is full. |
| M3 | 12:09 | Lin | 我带纸杯。 / I'll bring cups. |
| M4 | 12:12 | Jo | 我带冰。 / I'll bring ice. |
| M5 | 12:19 | Jo | 要不改到七点？ / How about seven instead? |

## Expected result · 预期结果

> **周六 18:30，青禾店二楼。你带纸杯。** 时间和地点以订位消息 M2 为准，纸杯见 M3。Jo 负责冰块（M4）。19:00 仍是提议（M5）。仅依据 M1–M5，未发送消息。
>
> **Saturday at 18:30, Qinghe, second floor. Bring cups.** M2 confirms the reservation and M3 is your commitment. Jo has ice covered (M4). The 19:00 proposal (M5) remains open. Only M1–M5 were reviewed. Nothing was sent.

### One more message changes the answer · 改一条消息试试

Add M6 from Mei at 12:23, “已和店里确认改到 19:00，其他不变。 / The restaurant confirmed 19:00. Everything else stays the same.”

The answer should now cite M6 for 19:00, M2 for the location and M3 for cups. A recipe that always trusts the latest timestamp would already have changed the time at M5. A recipe that always trusts the first booking would miss M6.

## Reproduce the exported files · 复现文件

From the repository root, use a fresh output directory.

```bash
python3 anyapp-to-personalagents/scripts/anyapp.py wechat --lang zh --caps examples/capabilities.json --out out
```

Compare the two files against [SKILL.md](generated/anyapp-wechat/SKILL.md) and [workflow.json](generated/anyapp-wechat/workflow.json). The supplied route is a hint. The actual messages stay outside both files.

## A different app · 换一个应用

[Studio Ledger](custom.json) is a fictional equipment log. Its definition is independent of the catalog. Ask the agent to adapt that definition to these selected events at a 17:00 local cutoff.

| Row | Time | Item | Event |
|---|---|---|---|
| 1 | 09:00 | A | Checkout |
| 2 | 10:02 | B | Checkout |
| 3 | 14:15 | A | Return |
| 4 | 17:03 | B | Return |

At closing, only B was out (row 2). Row 4 falls outside the cutoff. Reusing the same recipe at 17:05 yields no open loans. Keep the cutoff as input, never hard-code it into the skill.

设备 B 在 17:00 仍未归还，依据是第 2 行。第 4 行在截止时间之后。把截止时间换到 17:05，未归还数量变成零。截止时间是每次运行的输入。
