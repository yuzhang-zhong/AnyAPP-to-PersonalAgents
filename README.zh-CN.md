<div align="center">

# AnyApp to Personal Agents

**把任何 App 变成你的 personal agent 的一个组件。**<br>
说出一个 App，你的 agent 就为你做一个自己的版本：它去查资料、写稿、配音，记住你喜欢什么，按你定的时间送到。仓库里有 30 个中美常用 App 的完整例子，从喜马拉雅到多邻国。

[![Agent Skill](https://img.shields.io/badge/Agent_Skill-SKILL.md-1c1917?style=flat-square)](skills/anyapp-to-personalagents/SKILL.md)
[![Version 2.25.0](https://img.shields.io/badge/version-2.25.0-3451b2?style=flat-square)](CHANGELOG.zh-CN.md)
[![Tests](https://github.com/yuzhang-zhong/AnyAPP-to-PersonalAgents/actions/workflows/test.yml/badge.svg)](https://github.com/yuzhang-zhong/AnyAPP-to-PersonalAgents/actions/workflows/test.yml)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B,_no_dependencies-2f6f4f?style=flat-square)](#不用-agent-也能用)
[![MIT license](https://img.shields.io/badge/License-MIT-78716c?style=flat-square)](LICENSE)
[![Open Source in this Town](https://opensource-inthistown.com/badge/in-this-town.svg)](https://opensource-inthistown.com/#anyapp)

**[项目主页](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/zh/)** · [体验](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/zh/try.html) · [30 条工作流](#30-个-app30-条工作流) · [安装](#安装) · [更新记录](CHANGELOG.zh-CN.md)

[English](README.md) · **简体中文**

</div>

<p align="center"><img src="docs/overview.zh.svg" width="100%" alt="AnyApp to Personal Agents：说一个 App，得到行为蓝图和你自己的 Skill；需要你判断的地方由你确认，每次返工都变成经验。30 个 App 按信息流、教练、工作室、账本、向导五种循环分组。"></p>

**核心目标**：任何 personal agent 装上这一个 Skill，就能接过用户点名的 App，在同一次对话里把这个 App 能给你的东西，按你的情况重新做出来。它只用公开来源和你自己的文件，用不着你在 App 里的账号。

## 一个例子

> *「把喜马拉雅变成我自己的电台：每天早上 20 分钟，讲行为经济学和芯片是怎么造出来的。」*

Agent 找到喜马拉雅的蓝图，只问一次四个问题（讲哪些领域、什么时候听、一个人讲还是对谈、用什么语言），写出一个新 Skill `my-ximalaya`，然后当场做出第一集：规划系列、查一手资料、写成适合听的稿子、逐条核对出处、配音，交付音频和带来源的节目笔记。你打 1 到 5 分，明天那一集就按这个调整。喜马拉雅上的节目还留在喜马拉雅，你的 agent 写的是新的。

<a name="每个-app-变成的工作流长什么样"></a>

## 30 个 App，30 条工作流

<!-- flows:start -->
每张卡片是一个 App 变成的工作流。叠在同一列的步骤同时进行；圆环是你来确认的地方，空心虚点是有时才做的步骤，回转箭头是会重复的步骤，虚线是退回重做。点卡片看完整的图。

**信息流循环** · 按节奏为你做新内容 · 11 个

<p>
  <a href="docs/apps/bilibili.zh.md"><img src="docs/cards/bilibili.zh.svg" width="32%" alt="哔哩哔哩 的工作流：规划 → 查资料 → 写脚本 → 核对 → 出画面 → 配音 → 剪辑 → 交付"></a>
  <a href="docs/apps/dedao.zh.md"><img src="docs/cards/dedao.zh.svg" width="32%" alt="得到 的工作流：规划 → 查资料 → 写稿 → 核对 → 做卡片 → 配音 → 交付 → 下一步"></a>
  <a href="docs/apps/fanqie.zh.md"><img src="docs/cards/fanqie.zh.svg" width="32%" alt="番茄小说 的工作流：规划 → 写稿 → 核对 → 设定集 → 配音 → 交付"></a>
  <a href="docs/apps/moji-weather.zh.md"><img src="docs/cards/moji-weather.zh.svg" width="32%" alt="墨迹天气 的工作流：规划 → 看行程 → 看预报 → 给建议 → 写稿 → 核对 → 提前提醒 → 交付"></a>
  <a href="docs/apps/toutiao.zh.md"><img src="docs/cards/toutiao.zh.svg" width="32%" alt="今日头条 的工作流：规划 → 收集 → 看热榜 → 筛选 → 写稿 → 核对 → 交付"></a>
  <a href="docs/apps/xiachufang.zh.md"><img src="docs/cards/xiachufang.zh.svg" width="32%" alt="下厨房 的工作流：规划 → 查资料 → 写稿 → 核对 → 购物清单 → 渲染 → 交付"></a>
  <a href="docs/apps/ximalaya.zh.md"><img src="docs/cards/ximalaya.zh.svg" width="32%" alt="喜马拉雅 的工作流：规划 → 查资料 → 写稿 → 核对 → 做笔记 → 配音 → 交付"></a>
  <a href="docs/apps/calm.zh.md"><img src="docs/cards/calm.zh.svg" width="32%" alt="Calm 的工作流：听 → 求助指引 → 规划 → 写稿 → 核对 → 配音 → 交付"></a>
  <a href="docs/apps/google-news.zh.md"><img src="docs/cards/google-news.zh.svg" width="32%" alt="Google News 的工作流：规划 → 收集 → 比较 → 快讯 → 写稿 → 核对 → 交付"></a>
  <a href="docs/apps/nike-run-club.zh.md"><img src="docs/cards/nike-run-club.zh.svg" width="32%" alt="Nike Run Club 的工作流：规划 → 轻松跑 → 写指导 → 写脚本 → 配音 → 交付 → 适配"></a>
  <a href="docs/apps/nyt-games.zh.md"><img src="docs/cards/nyt-games.zh.svg" width="32%" alt="NYT Games 的工作流：规划 → 搭建 → 查证 → 解题 → 渲染 → 交付"></a>
</p>

**教练循环** · 记得你错在哪的练习 · 6 个

<p>
  <a href="docs/apps/baicizhan.zh.md"><img src="docs/cards/baicizhan.zh.svg" width="32%" alt="百词斩 的工作流：收材料 → 做卡片 → 配图 → 查证 → 练一轮 → 收尾"></a>
  <a href="docs/apps/jiakaobaodian.zh.md"><img src="docs/cards/jiakaobaodian.zh.svg" width="32%" alt="驾考宝典 的工作流：列大纲 → 收材料 → 规划 → 模拟考 → 归档 → 收尾"></a>
  <a href="docs/apps/zuoyebang.zh.md"><img src="docs/cards/zuoyebang.zh.svg" width="32%" alt="作业帮 的工作流：读原文 → 解题 → 给提示 → 讲解 → 归档 → 回顾"></a>
  <a href="docs/apps/duolingo.zh.md"><img src="docs/cards/duolingo.zh.svg" width="32%" alt="多邻国 的工作流：收材料 → 查证 → 规划 → 练一轮 → 朗读 → 收尾"></a>
  <a href="docs/apps/kindle.zh.md"><img src="docs/cards/kindle.zh.svg" width="32%" alt="Kindle 的工作流：收材料 → 做笔记 → 提炼 → 做卡片 → 规划 → 练一轮 → 收尾"></a>
  <a href="docs/apps/anki.zh.md"><img src="docs/cards/anki.zh.svg" width="32%" alt="Anki 的工作流：列提纲 → 做卡片 → 查证 → 练一轮 → 导出 → 收尾"></a>
</p>

**工作室循环** · 把你自己的文件做成成品 · 7 个

<p>
  <a href="docs/apps/camscanner.zh.md"><img src="docs/cards/camscanner.zh.svg" width="32%" alt="扫描全能王 的工作流：收材料 → 读原文 → 分类 → 归档 → 建索引 → 核对 → 交付"></a>
  <a href="docs/apps/jianying.zh.md"><img src="docs/cards/jianying.zh.svg" width="32%" alt="剪映 的工作流：收材料 → 记录 → 上字幕 → 做卡片 → 剪辑 → 汇总 → 交付"></a>
  <a href="docs/apps/google-photos.zh.md"><img src="docs/cards/google-photos.zh.svg" width="32%" alt="谷歌相册 的工作流：收材料 → 挑选 → 配字幕 → 出页面 → 出视频 → 交付"></a>
  <a href="docs/apps/google-translate.zh.md"><img src="docs/cards/google-translate.zh.svg" width="32%" alt="谷歌翻译 的工作流：收材料 → 术语表 → 翻译 → 查证 → 核对 → 交付"></a>
  <a href="docs/apps/grammarly.zh.md"><img src="docs/cards/grammarly.zh.svg" width="32%" alt="Grammarly 的工作流：收材料 → 修改 → 查证 → 核对 → 交付 → 学习"></a>
  <a href="docs/apps/linkedin.zh.md"><img src="docs/cards/linkedin.zh.svg" width="32%" alt="领英 的工作流：收材料 → 匹配 → 查公司 → 写稿 → 准备面试 → 核对 → 交付"></a>
  <a href="docs/apps/youtube.zh.md"><img src="docs/cards/youtube.zh.svg" width="32%" alt="YouTube 的工作流：取数据 → 收材料 → 画地图 → 剪辑 → 做笔记 → 出小测 → 交付"></a>
</p>

**账本循环** · 你的记录，按期回顾 · 3 个

<p>
  <a href="docs/apps/keep.zh.md"><img src="docs/cards/keep.zh.svg" width="32%" alt="Keep 的工作流：记录 → 回顾 → 写稿 → 写指导 → 渲染 → 交付"></a>
  <a href="docs/apps/goodreads.zh.md"><img src="docs/cards/goodreads.zh.svg" width="32%" alt="Goodreads 的工作流：记录 → 记一笔 → 回顾 → 写稿 → 下一步 → 交付"></a>
  <a href="docs/apps/rocket-money.zh.md"><img src="docs/cards/rocket-money.zh.svg" width="32%" alt="Rocket Money 的工作流：记录 → 找固定支出 → 回顾 → 写稿 → 退订指引 → 交付"></a>
</p>

**向导循环** · 替你查清楚、讲明白的决定 · 3 个

<p>
  <a href="docs/apps/xiaohongshu.zh.md"><img src="docs/cards/xiaohongshu.zh.svg" width="32%" alt="小红书 的工作流：问清楚 → 查资料 → 排序 → 写稿 → 核对 → 渲染 → 交付"></a>
  <a href="docs/apps/zhihu.zh.md"><img src="docs/cards/zhihu.zh.svg" width="32%" alt="知乎 的工作流：问清楚 → 查资料 → 最强反方 → 写稿 → 核对 → 交付"></a>
  <a href="docs/apps/netflix.zh.md"><img src="docs/cards/netflix.zh.svg" width="32%" alt="网飞 的工作流：今晚看啥 → 读历史 → 找候选 → 写稿 → 核对 → 交付 → 记看过"></a>
</p>
<!-- flows:end -->

每个 App 变成什么、配一句示例请求，见[目录表](skills/anyapp-to-personalagents/references/catalog.zh.md)。为什么选这 30 个、使用量数据和连接器核查，见 [docs/selection.zh-CN.md](docs/selection.zh-CN.md)。

例子：[个人播客（喜马拉雅）](docs/apps/ximalaya.zh.md)、[按旅行安排的外语课（多邻国）](docs/apps/duolingo.zh.md)、[Kindle 划线变复习卡](docs/apps/kindle.zh.md)、[训练日志和下周计划（Keep）](docs/apps/keep.zh.md)。

可供智能体读取：[llms.txt](docs/llms.txt) · [llms-full.txt](docs/llms-full.txt)。

**有意不收。**[`_excluded.json`](skills/anyapp-to-personalagents/catalog/_excluded.json) 列了 39 个不适用的 App，每个都写了原因和来源。`network-bound` 的价值在别人、实时库存或支付上（微信、淘宝、Uber）；`use-connector` 已经有官方 MCP 服务器或连接器（Notion、Gmail、Spotify、高德地图）。你说微信，Skill 会直接说明做不了，再给出真正能做的：替你起草一条消息，或者总结你导出的聊天记录。

<a name="怎么安装"></a>

## 安装

| 宿主 | 命令 |
|---|---|
| OpenClaw | 先 `git clone` 本仓库，再 `openclaw skills install ./AnyAPP-to-PersonalAgents/skills/anyapp-to-personalagents` |
| Hermes Agent | `hermes skills install yuzhang-zhong/AnyAPP-to-PersonalAgents/skills/anyapp-to-personalagents` |
| Claude Code | `claude plugin marketplace add yuzhang-zhong/AnyAPP-to-PersonalAgents`，再 `claude plugin install anyapp-to-personalagents@anyapp-to-personalagents` |
| Codex、Cursor、Gemini CLI | `gh skill install yuzhang-zhong/AnyAPP-to-PersonalAgents anyapp-to-personalagents --agent codex --scope user`（GitHub CLI 2.90 以上） |
| 其他宿主 | 把 `skills/anyapp-to-personalagents/` 复制进它的 skills 目录 |

然后对 agent 说：*「把喜马拉雅变成我自己的播客电台」*，或者 *"Turn Duolingo into a course for my Osaka trip"*。各宿主的说明见 [`references/hosts.md`](skills/anyapp-to-personalagents/references/hosts.md)。

## 它怎么工作

1. **适配判断**。只问一个问题：这个 App 没了，你会少什么？少的是内容、练习或一个决定，就是 `rebuild`（重建）；是对你自己文件或记录的处理，就是 `companion`（陪跑）；是别人、库存或支付，就是 `network-bound`，Skill 会说明做不了的原因。
2. **行为蓝图**。每个 App 一个 JSON 文件，回答七个问题：要做的事、一份产出是什么、素材来源、步骤、记忆、节奏、反馈。它还写明哪些东西留在 App 里。每个可选工具都有备用做法，比如没有语音引擎，就给你一个能读的页面。
3. **一张图，不是一张清单**。每条工作流有自己的形状：今日头条里，按你的话题收集和看热榜是同时做的；Calm 只有在某次内容碰到更沉重的话题时才多一步求助指引；Anki 会一轮一轮复习，直到到期的卡片做完。素材进入引擎，引擎写出任务单，各个步骤做出一份成品，你给出反馈，反馈决定下一份任务单。`anyapp.py graph ximalaya --format mermaid` 能把它画出来。
4. **App 自己的算法，缩小到一个人**。每种循环用的是大平台同类场景的引擎，每个 App 再按它自己的排序思路调参：今日头条的兴趣标签让新闻半天就算旧，B 站的合集加权让你接着看同一个系列，多邻国的半衰期回归决定单词多久再出现。

   | 循环 | 引擎 | 借鉴自 |
   |---|---|---|
   | 信息流 | 召回、排序、探索、重排（汤普森采样、新鲜度衰减、MMR） | YouTube、抖音、今日头条 |
   | 教练 | 每张卡的半衰期回归，每次打分都会训练它 | 多邻国、Anki |
   | 工作室 | 风格选择上的多臂老虎机，用你的星级训练 | 剪映模板、广告创意测试 |
   | 账本 | 按商户算稳健 z 分数，提醒价格变动和趋势 | 银行和记账 App |
   | 向导 | 带硬性限制的加权标准，权重从你的选择里学 | Airbnb、Booking 搜索 |

5. **你说了算**。每条工作流会在你的口味要紧的地方停下来问你，比如系列提纲、投哪些职位。同一个选择你接受过几次之后，它就不再问，而是告诉你它按什么选的；你一纠正，它马上重新开始问。发送、分享、退订这类事每次都问。后面的步骤把活退回前面时，比如核对发现某个说法没有出处，`app.py back` 会记下来；最近 30 次里同样的退回出现两次，就写进下一份任务单，让前面那一步一次做对。这些规则是用 [3 万轮模拟](docs/simulation.zh-CN.md) 调出来的。
6. **你自己的 Skill**。`anyapp.py scaffold` 写出一个独立的 Skill，带两个脚本。`app.py` 管记忆和引擎：你的偏好、系列提纲、间隔复习、周期回顾，以及 `rank`、`pick`、`engine`、`gate`、`back`、`graph`。`kit.py` 是工作台：语音、页面、卡片、视频、Anki 卡组、日历、播客订阅和 PDF，交付前还会做检查（事实对照来源、数字要对得上、你的文件按顺序处理）。

数据都在你电脑的 `~/.anyapp/<id>/` 里。`app.py export` 能看到全部，`app.py reset --yes` 全部删除。

| 做法 | 需要原 App 和你的账号吗？ | 适合什么 |
|---|---|---|
| 操控电脑或浏览器的 agent | 需要 | 只存在于 App 里的操作 |
| MCP 服务器或连接器 | 需要，而且得厂商提供 | Notion、Gmail、Spotify、高德地图 |
| **AnyApp to Personal Agents** | **不需要** | 价值在内容、练习、决定，或处理你自己文件的 App |

## 不用 agent 也能用

脚本是纯 Python 3.9+，没有依赖。

```bash
cd skills/anyapp-to-personalagents
python3 scripts/anyapp.py list                              # 30 个蓝图
python3 scripts/anyapp.py find "微信"                        # 不收，附原因
python3 scripts/anyapp.py check ximalaya --have web         # 这台机器上哪些步骤会降级
python3 scripts/anyapp.py graph ximalaya --format mermaid   # 把循环画成一张图
python3 scripts/anyapp.py scaffold ximalaya --out ~/skills --lang zh  # 写出独立 Skill
```

要加一个没收录的 App：先 `anyapp.py fit`，再 `anyapp.py new`，把蓝图填完，`validate` 通过后 `scaffold`。[`references/method.md`](skills/anyapp-to-personalagents/references/method.md) 讲了七个问题怎么回答，[`references/blueprint.md`](skills/anyapp-to-personalagents/references/blueprint.md) 说明每个字段。欢迎提交新蓝图的 PR。

## 常见问题

<details>
<summary><b>AnyApp to Personal Agents 是什么？</b></summary>

一个 MIT 许可的开源 Agent Skill，把一个 App 变成 personal agent 的一个组件。它带 30 个中美高使用量 App 的蓝图，以及一个为每个 App 写出独立 Skill 的生成器。
</details>

<details>
<summary><b>哪些 App 适合？</b></summary>

价值在「为你做出来的东西」或「用你自己的材料做事」的 App：要听要看的内容（喜马拉雅、今日头条、Calm）、记得你错在哪的练习（多邻国、Anki、驾考宝典）、替你查清楚的决定（知乎、小红书、Netflix）、处理你自己的文件（扫描全能王、剪映、谷歌相册）、按期回顾的记录（Keep、Rocket Money）。它们往往有种「本地感」，实际却要查资料、写作和好几个步骤。
</details>

<details>
<summary><b>喜马拉雅、多邻国、Kindle、Keep、B 站有 MCP 服务器吗？</b></summary>

2026 年 12 月 15 日核查时，目录里 30 个 App 都没有官方 MCP 服务器或 agent 连接器，这正是它们被收录的原因。已经有连接器的 App 列为 `use-connector`。
</details>

<details>
<summary><b>它会操控 App 或者复制 App 里的内容吗？</b></summary>

不会。你的 agent 用公开来源和你给的文件做新内容，付费和有版权的内容都留在 App 里。每个蓝图都有一行 `stays_in_app`，列出 App 自己做得更好的部分。这些 Skill 不会替你发布、发送、付款、预订或投递。
</details>

<details>
<summary><b>为什么不支持微信？</b></summary>

大家用微信，是因为认识的人都在上面，agent 做不出这个。电商、打车和支付不收也是这个原因。
</details>

<details>
<summary><b>支持哪些 personal agent？实测过吗？</b></summary>

任何能加载 Agent Skills 文件夹的 agent。已在 OpenClaw 2026.12.12 和 Hermes Agent 0.19.0 上装好并加载，目录结构符合 Claude Code 和 Codex 的规范。每次改动都在 Python 3.9 和 3.13 上跑 161 项测试；只拿到 Skill 文件夹的全新 agent 会话处理了十个请求，过程见[实测记录](docs/field-test.zh-CN.md)。
</details>

<details>
<summary><b>需要装什么？我的数据在哪？</b></summary>

生成的 Skill 需要 Python 3.9 或更高。跑不了 Python 的 agent 也能照着任何一份蓝图手动走完，状态记在一个 Markdown 文件里；[这个大阪日语课的例子](skills/anyapp-to-personalagents/references/example-duolingo-osaka.md)演示了整个过程（英文）。语音引擎、ffmpeg、Pillow 都是可选项，缺了就交付页面和文字，并说明改了什么。数据都在 `~/.anyapp/`。脚本不联网，唯一的例外是可选的 `edge-tts` 语音引擎会把稿子发给微软的语音服务；把 `ANYAPP_TTS_BACKENDS` 设成本地引擎或 `none` 就能避免。
</details>

## 仓库结构

```
skills/anyapp-to-personalagents/   Skill 本体：SKILL.md、catalog/（30 个蓝图）、references/、scripts/
tests/                             161 项测试，只用标准库
docs/                              项目主页、体验页、每个 App 的页面、工作流图和卡片、llms.txt、llms-full.txt
tools/build_site.py                从目录生成图和页面
tools/simulate.py                  让模拟的人跑 30 条工作流（docs/simulation.zh-CN.md）
```

## 引用和许可

用 [`CITATION.cff`](CITATION.cff) 引用，或：Zhong, Y. (2026). *AnyApp to Personal Agents* (version 2.25.0). https://github.com/yuzhang-zhong/AnyAPP-to-PersonalAgents

MIT 许可。App 名称和图标是各自所有者的商标，这里只用来说明每个蓝图重建的是哪件事。本项目与它们都没有关联。图标来自 [Simple Icons](https://simpleicons.org/)（CC0）、[Arcticons](https://github.com/Arcticons-Team/Arcticons)（CC BY-SA 4.0）和 [Tabler Icons](https://tabler.io/icons)（MIT）。
