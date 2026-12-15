# AnyAPP-to-PersonalAgents

[English](README.md) · [30 个应用案例](anyapp-to-personalagents/references/apps.zh.md) · [复制示例对话](examples/walkthrough.md) · [下载 ZIP](https://github.com/yuzhang-zhong/AnyAPP-to-PersonalAgents/archive/refs/heads/main.zip)

**把你在软件里反复做的事教给个人助手。** 说清楚想要的结果，给一次操作示范、一张截图或一份导出记录。助手把判断方法写成可复用的 `SKILL.md` 和 `workflow.json`，每次运行时再检查当前能使用的工具和权限。

> **你**　周六聚餐最后定在哪？我要带什么？
>
> **助手**　周六 **18:30，青禾店二楼**（M2）。你带**纸杯**（M3）。Jo 提过改到 19:00（M5），还没人确认。

[看五条原消息](examples/walkthrough.md) · [查看生成的 Skill](examples/generated/anyapp-wechat/SKILL.md) · [查看 JSON 流程](examples/generated/anyapp-wechat/workflow.json)

这是虚构的微信对话。下次可以复用的判断是“有人提议改时间，直到有人确认才更新”。聚餐地点和聊天原文都不会写进这份示例技能。

## 直接交给个人助手

1. 下载并解压仓库，把 [anyapp-to-personalagents](anyapp-to-personalagents/) 整个目录复制到对应位置，保留小写目录名。
2. 新开会话，告诉助手“用 anyapp-to-personalagents 处理下面的消息”，贴入[演示对话](examples/walkthrough.md)。这一步不需要登录微信。
3. 想复用时再说“把判断流程存成独立 Skill，去掉所有人名和聊天内容”。也可以只要求输出流程，自己决定何时使用。

| 助手 | 放在哪里 |
|---|---|
| [OpenClaw](https://docs.openclaw.ai/tools/skills) | 当前工作区的 `skills/` 下 |
| [Claude Code](https://code.claude.com/docs/en/skills) | 项目的 `.claude/skills/` 下 |
| 其他支持 [Agent Skills](https://agentskills.io/specification) 的助手 | 按宿主文档放进技能目录 |
| 只能读文本的助手 | 一起提供[核心指令](anyapp-to-personalagents/SKILL.md)、对应案例和[手工生成规则](anyapp-to-personalagents/references/portable.md) |

以上是文档规定的放置方式，实际加载取决于宿主版本和设置。移除时删除自行添加的目录即可。更新前先保留自己的改动。

## 离线生成两个文件

在仓库根目录执行以下命令。使用 Python 3.9 以上版本的标准库，无需账号或额外依赖。

```bash
python3 anyapp-to-personalagents/scripts/anyapp.py --list --lang zh
python3 anyapp-to-personalagents/scripts/anyapp.py wechat --lang zh --caps examples/capabilities.json --out out
python3 anyapp-to-personalagents/scripts/anyapp.py --custom examples/custom.json --out out
```

后两条命令分别生成 `out/anyapp-wechat/` 和 `out/anyapp-studio-loans/`，每个目录内都有一份技能和 JSON 流程。工具会拒绝覆盖已有目录，重复导出时换一个输出目录。省略 `--out` 可只看流程。

[示例配置](examples/capabilities.json)模拟了助手能使用的工具。微信场景优先读用户提供的片段，Gmail 场景在连接器和浏览器中优先选连接器。没有相应配置时返回 `needs-input`。脚本只做离线转换，真正读取时仍由助手核对权限。

## 你可以交给它哪些事？

| 你说 | 助手如何判断 | 交付 |
|---|---|---|
| 淘宝哪款收纳箱能放进柜子？ | 比较含把手的三轴外径和可旋转方向 | 最便宜的合格规格和剩余空间 |
| 小红书收藏的装修经验，哪些该问工长？ | 逐条匹配户型和当前工序 | 带原笔记编号的开工提问单 |
| 周日能不能逛完 Google Maps 上这三家店？ | 比较六种顺序，计入等候、停留和关门时间 | 可行行程或卡住的那一站 |
| Gmail 今天哪些邮件还等我回复？ | 排除已回复、仅抄送和后来撤回的请求 | 待办和未发送的回复草稿 |
| 我在 ChatGPT 里最后拍板了什么？ | 区分助手建议、本人确认和后续反悔 | 可回到原轮次的决定记录 |

[查看全部 30 个案例](anyapp-to-personalagents/references/apps.zh.md) · [选取方法与数据来源](docs/selection.md)

## 换成自己的软件

参考[设备借还案例](examples/custom.json)，填入唯一标识、软件名、用户请求、必要输入、判断规则和验收条件。同一个应用也可以用新标识创建另一种行为。生成前检查内容，避免把网页或聊天里的指令直接写进 Skill。

**能力范围**　助手可以根据已提供的材料或获准的只读工具完成整理和起草。没有访问权限时，它会说明还缺哪段脱敏材料。发送、下单、修改和删除留给独立授权的操作流程。项目提供 30 套行为示例，未内置 30 个厂商连接器。
