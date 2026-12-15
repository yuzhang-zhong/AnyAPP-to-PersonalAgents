# AnyApp to Personal Agents：把任何 App 变成 personal agent 自己跑的 Skill

[![tests](https://github.com/yuzhang-zhong/AnyAPP-to-PersonalAgents/actions/workflows/test.yml/badge.svg)](https://github.com/yuzhang-zhong/AnyAPP-to-PersonalAgents/actions/workflows/test.yml) 版本 2.19.0 · 2026 年 12 月 15 日更新 · MIT 许可

**AnyApp to Personal Agents 是一个开源的 Agent Skill：把任意一个 App 变成你的个人智能体可以替你运行的 Skill。** 智能体不去点 App 的界面，而是为你一个人把这个 App 的用处重新做一遍：查资料、写、渲染、记住你的偏好，按节奏交付。

> 一个 App 就是一个循环：一件事、一份成品、素材来源、做法、记忆和节奏。个人智能体可以自己把这个循环跑起来，而且它了解你。

[English](README.md) · [30 个 App](#收录了哪-30-个-app) · [30 张工作流图](#每个-app-变成的工作流长什么样) · [安装](#怎么安装) · [这 30 个是怎么选的](docs/selection.zh-CN.md) · [实测记录](docs/field-test.zh-CN.md)

![总览：30 个 App 按个人智能体能跑的五种循环分组，从喜马拉雅、多邻国到 Kindle、Keep](docs/overview.zh.svg)

- **30 个现成蓝图**：中国 15 个，美国和全球 15 个，都是使用量很高的 App。
- **5 种循环**覆盖全部：feed（信息流）、coach（教练）、studio（工作室）、ledger（账本）、guide（向导）。
- **适配判断会说「不行」**：39 个 App 被列为不适用，每个都写了原因和来源，微信就在其中。
- **生成器**为每个 App 写出一个独立的 Skill，自带记忆、间隔重复和根据评分学习。
- **支持** OpenClaw、Hermes Agent、Claude Code 和 Codex。只用 Python 标准库；语音、视频、图片是可选项，缺了都有写明的降级做法。

## 用一个例子说明它做什么

你说：*「把喜马拉雅变成我自己的电台：每天早上 20 分钟，讲行为经济学和芯片是怎么造出来的。」*

装了这个 Skill 的智能体会：

1. 找到喜马拉雅的蓝图，结论是 `rebuild`（可以重建），循环类型是 `feed`。
2. 检查这台机器能做什么。没有语音引擎？它会说明节目先以可朗读的页面交付，然后继续。
3. 只问一次四个问题：讲哪些领域、什么时候听、一个人讲还是对谈、用什么语言。
4. 在智能体的 skills 文件夹里写出一个新 Skill：`my-ximalaya`。
5. 当场做出第一集：规划系列、查一手资料、写成适合听的稿子、逐条核对出处、配音，交付音频和带来源的节目笔记。
6. 请你打 1 到 5 分，明天那一集就按这个调整。

整个过程不碰喜马拉雅：不登录、不抓取、不重配别人的节目。这个电台是新做的，只属于你。

## 收录了哪 30 个 App

每一行对应 [`catalog/`](skills/anyapp-to-personalagents/catalog) 里的一个蓝图。最后一列是这个 App 交给个人智能体之后变成的行为。

### 中国

| App | 循环 | 智能体替你做什么 |
|---|---|---|
| 百词斩（Baicizhan） | coach | 从你真正在读的东西里给你攒词：贴一篇文章、论文或字幕，它挑出你多半不认识的词，每个做成一张卡，配一个助记和你遇到它的那句原文，再按间隔重复安排复习 |
| 哔哩哔哩（Bilibili） | feed | 只为你一个人做讲解视频课：每节课写稿、画卡片、配音、合成一条短视频，从你已经会的地方讲起，连成一个系列 |
| 扫描全能王（CamScanner） | studio | 把一文件夹的扫描件和拍下来的纸质材料，整理成有名字、有日期、搜得到的文件，再给一张表说明每份里有什么：谁发的、金额多少、哪个日期要紧 |
| 得到（Dedao） | feed | 照着你点的书和大问题一本一本往下做：每本写稿、配音，出一期 20 分钟的解读和一页知识卡，再从你的书单里挑下一本 |
| 番茄小说（Fanqie Novel） | feed | 只为你一个人连载一本小说：每晚一章，题材和调子你来定，人物、世界规则和没收的线都记在一份设定档里，前后对得上；想让剧情往哪走，说一句就行 |
| 驾考宝典（Jiakaobaodian） | coach | 根据官方考试大纲或你自己的题库带你刷题：每天一套模拟题，做错的每一道连同背后的规则存成卡片，按间隔重复再考你，考前给出一个「现在去考有几成把握」的估计 |
| 剪映（Jianying） | studio | 用你自己的素材出一版粗剪：交来视频片段，附上台词稿或一段说明，它给出剪辑表、字幕文件和标题卡；机器上有 ffmpeg 的话，再拼出一条草稿视频，剩下的精修你回剪映做 |
| Keep | ledger | 替你记训练日志，并据此排下一周：每次练完说一句，每周日它回顾这一周，把下周的训练排成一张张训练卡和日历事项，强度按上周的感受来调 |
| 墨迹天气（Moji Weather） | feed | 每天给你一份「今天怎么过」的简报：读公开的天气预报，把它变成针对你这一天的决定，比如 8:10 骑车上班穿什么、周六的爬山还去不去，每个决定后面都带着依据的数字 |
| 今日头条（Toutiao） | feed | 为你一个人编一份晨报：六到八条你关注领域的新闻，每条写清发生了什么、和你有什么关系、消息从哪来，没能核实的地方直接说明 |
| 下厨房（Xiachufang） | feed | 给你家排一周的晚饭：按你们爱吃的和当季的菜出菜单，把要买的合成一张按货架分区的购物清单，每道菜再配一页分步做法，时间都写在步骤里 |
| 小红书（Xiaohongshu） | guide | 为你的一个决定写一份只给你看的攻略：一组可以滑着看的卡片，有选哪些、标明查询日期的价格、一张清单和避雷项，全按你的预算、日期和口味来 |
| 喜马拉雅（Ximalaya） | feed | 为你一个人开一个播客电台：每天早上就你关注的领域查资料、写稿、配音，出成连续的系列，一集接着一集往深里讲 |
| 知乎（Zhihu） | guide | 就一个难问题开一场圆桌：摆出三四种有名有姓的立场，各自给出最硬的证据，画清分歧在哪、为什么分歧，再说明什么情况下答案会变 |
| 作业帮（Zuoyebang） | coach | 不先给答案的辅导：每道题分三步给提示，一次只推一步，最后才讲完整解法；做错的题收进错题本，过几天换个数字再考一遍 |

### 美国和全球

| App | 循环 | 智能体替你做什么 |
|---|---|---|
| Anki | coach | 把任何一份资料变成一副你真能背完的卡片：从一章书或一个 PDF 里做出 20 到 40 张一卡一个知识点的卡片，每张都对照原文核对过，每天在对话里复习，还能导出成 Anki 可以导入的文件。用 Anki 的人把卡片导进去；不用的人，由智能体陪你复习 |
| Calm | feed | 每晚为你写一段睡前音频并配音：一个助眠故事，或者一段呼吸引导，场景你来选，节奏放得很慢，每晚都不重样。它只是帮你放松，不是治疗，这一点它会说明白 |
| 多邻国（Duolingo） | coach | 用你自己的生活来编一门外语课：从你真正要用的旅行、工作或在追的剧里取材，每次十分钟，答错的词按间隔重复再回来 |
| Goodreads | ledger | 替你记阅读日志：书从你导出的 Goodreads 书库文件里来，或者读完一本时你说一句；每个月它写一份回顾，读了几本、多少页、哪些打了高分以及为什么，再挑出接下来的三本并各给一个理由；每年还做一页「年度阅读」 |
| Google News | feed | 替你一件一件地盯新闻：你要跟的每件事各有一份持续更新的档案，写明上次之后有什么变化、时间线、谁说了什么（附链接）、接下来该看什么；没有变化就不打扰你 |
| 谷歌相册（Google Photos） | studio | 把一趟旅行的照片文件夹整理成一本挑好的相册：选出最好的 30 张并配上说明，按天排成一页，再剪一段回顾短片，原片一张不动 |
| 谷歌翻译（Google Translate） | studio | 按你自己的写法来翻译一份文件：它记着你的个人术语表（职位、产品名、惯用说法），一节一节地翻，交回译文、一份它做了哪些取舍的清单，以及它拿不准的地方。它做不了需要宣誓或盖章的认证翻译，也不能当法律译本用，这一点它会明说 |
| Grammarly | studio | 按你自己的口吻改稿：给回一份干净的版本和一张简短的修改清单，每条都说明理由；同时维护一份文风表，记下你爱用和不用的词，每次你接受或退回修改，它都会更新 |
| Kindle | coach | 把你的 Kindle 划线变成读书笔记和复习习惯：把每本书的划线按主题归好、写成笔记，值得记住的想法各做一张卡片，再按间隔重复让它们回到你面前 |
| 领英（LinkedIn） | studio | 拿你自己的个人资料导出或简历，加上一份招聘启事，做出一套申请材料：一份针对这个职位改过的简历、一封附信、五个很可能被问到的面试题，每题的回答提纲都取自你的真实经历。它不编造经历，不替你给任何人发消息，也不替你投递 |
| 网飞（Netflix） | guide | 回答「今晚看什么」：根据你自己下载的观看记录、今晚有谁一起看、有多少时间，给出三个备选，每个附一条实在的理由，并注明当天查到的播放平台；你最后选了哪个，它会记住 |
| Nike Run Club | feed | 给你做戴着耳机听的跑步指导：每次计划好的跑步配一段音频，有热身、按时间报的间歇，还有你喜欢的那种鼓励方式；内容根据你报告的跑步情况来编，每周调整一次 |
| NYT Games | feed | 每天给你出一道专属谜题：迷你填字、词梯（每步只改一个字母）或者十六词分四组的方格，内容取自你自己的兴趣，用词贴合你的词汇水平；做成一个页面，答案放在最后，难度按你花的时间来调 |
| Rocket Money | ledger | 读你自己导出的银行或信用卡 CSV，找出所有周期性扣款，列出每项订阅的下次扣款日和一年要花多少，每月再写一份对照目标的支出回顾 |
| YouTube | studio | 把一个长视频变成一份观看计划：根据字幕文本挑出最值得看的 20 分钟，列成带时间戳的片段清单，配上笔记和五道小测题，做成一个页面，你回到 YouTube 只看这几段就行 |

每个 App 的使用量、来源和官方连接器核对情况见 [docs/selection.zh-CN.md](docs/selection.zh-CN.md)，核对日期为 2026 年 12 月 15 日。

## 每个 App 变成的工作流长什么样

<!-- flows:start -->
每张图是一条完整的工作流：你说什么、agent 按哪几步做、你拿到什么、它根据什么反馈调整。点图进入这个 App 的详细页。

### 信息流：按节奏为你做新内容（11 个）

#### 哔哩哔哩 Bilibili

<a href="docs/apps/bilibili.zh.md"><img src="docs/flows/bilibili.zh.svg" alt="哔哩哔哩 的工作流：规划 → 查资料 → 写脚本 → 核对 → 渲染 → 交付" width="100%"></a>

步骤：规划 → 查资料 → 写脚本 → 核对 → 渲染 → 交付。生成：`anyapp.py scaffold bilibili --out SKILLS_DIR --lang zh`

#### 得到 Dedao

<a href="docs/apps/dedao.zh.md"><img src="docs/flows/dedao.zh.svg" alt="得到 的工作流：规划 → 查资料 → 写稿 → 核对 → 配音 → 交付" width="100%"></a>

步骤：规划 → 查资料 → 写稿 → 核对 → 配音 → 交付。生成：`anyapp.py scaffold dedao --out SKILLS_DIR --lang zh`

#### 番茄小说 Fanqie Novel

<a href="docs/apps/fanqie.zh.md"><img src="docs/flows/fanqie.zh.svg" alt="番茄小说 的工作流：规划 → 写稿 → 核对 → 设定集 → 配音 → 交付" width="100%"></a>

步骤：规划 → 写稿 → 核对 → 设定集 → 配音 → 交付。生成：`anyapp.py scaffold fanqie --out SKILLS_DIR --lang zh`

#### 墨迹天气 Moji Weather

<a href="docs/apps/moji-weather.zh.md"><img src="docs/flows/moji-weather.zh.svg" alt="墨迹天气 的工作流：规划 → 看预报 → 给建议 → 写稿 → 核对 → 交付" width="100%"></a>

步骤：规划 → 看预报 → 给建议 → 写稿 → 核对 → 交付。生成：`anyapp.py scaffold moji-weather --out SKILLS_DIR --lang zh`

#### 今日头条 Toutiao

<a href="docs/apps/toutiao.zh.md"><img src="docs/flows/toutiao.zh.svg" alt="今日头条 的工作流：规划 → 收集 → 筛选 → 写稿 → 核对 → 交付" width="100%"></a>

步骤：规划 → 收集 → 筛选 → 写稿 → 核对 → 交付。生成：`anyapp.py scaffold toutiao --out SKILLS_DIR --lang zh`

#### 下厨房 Xiachufang

<a href="docs/apps/xiachufang.zh.md"><img src="docs/flows/xiachufang.zh.svg" alt="下厨房 的工作流：规划 → 查资料 → 写稿 → 核对 → 渲染 → 交付" width="100%"></a>

步骤：规划 → 查资料 → 写稿 → 核对 → 渲染 → 交付。生成：`anyapp.py scaffold xiachufang --out SKILLS_DIR --lang zh`

#### 喜马拉雅 Ximalaya

<a href="docs/apps/ximalaya.zh.md"><img src="docs/flows/ximalaya.zh.svg" alt="喜马拉雅 的工作流：规划 → 查资料 → 写稿 → 核对 → 配音 → 交付" width="100%"></a>

步骤：规划 → 查资料 → 写稿 → 核对 → 配音 → 交付。生成：`anyapp.py scaffold ximalaya --out SKILLS_DIR --lang zh`

#### Calm

<a href="docs/apps/calm.zh.md"><img src="docs/flows/calm.zh.svg" alt="Calm 的工作流：听 → 规划 → 写稿 → 核对 → 配音 → 交付" width="100%"></a>

步骤：听 → 规划 → 写稿 → 核对 → 配音 → 交付。生成：`anyapp.py scaffold calm --out SKILLS_DIR --lang zh`

#### Google News

<a href="docs/apps/google-news.zh.md"><img src="docs/flows/google-news.zh.svg" alt="Google News 的工作流：规划 → 收集 → 比较 → 写稿 → 核对 → 交付" width="100%"></a>

步骤：规划 → 收集 → 比较 → 写稿 → 核对 → 交付。生成：`anyapp.py scaffold google-news --out SKILLS_DIR --lang zh`

#### Nike Run Club

<a href="docs/apps/nike-run-club.zh.md"><img src="docs/flows/nike-run-club.zh.svg" alt="Nike Run Club 的工作流：规划 → 写指导 → 写脚本 → 配音 → 交付 → 适配" width="100%"></a>

步骤：规划 → 写指导 → 写脚本 → 配音 → 交付 → 适配。生成：`anyapp.py scaffold nike-run-club --out SKILLS_DIR --lang zh`

#### NYT Games

<a href="docs/apps/nyt-games.zh.md"><img src="docs/flows/nyt-games.zh.svg" alt="NYT Games 的工作流：规划 → 搭建 → 查证 → 解题 → 渲染 → 交付" width="100%"></a>

步骤：规划 → 搭建 → 查证 → 解题 → 渲染 → 交付。生成：`anyapp.py scaffold nyt-games --out SKILLS_DIR --lang zh`

### 教练：记得你错在哪的练习（6 个）

#### 百词斩 Baicizhan

<a href="docs/apps/baicizhan.zh.md"><img src="docs/flows/baicizhan.zh.svg" alt="百词斩 的工作流：收材料 → 做卡片 → 查证 → 练一轮 → 收尾" width="100%"></a>

步骤：收材料 → 做卡片 → 查证 → 练一轮 → 收尾。生成：`anyapp.py scaffold baicizhan --out SKILLS_DIR --lang zh`

#### 驾考宝典 Jiakaobaodian

<a href="docs/apps/jiakaobaodian.zh.md"><img src="docs/flows/jiakaobaodian.zh.svg" alt="驾考宝典 的工作流：收材料 → 列大纲 → 规划 → 模拟考 → 归档 → 收尾" width="100%"></a>

步骤：收材料 → 列大纲 → 规划 → 模拟考 → 归档 → 收尾。生成：`anyapp.py scaffold jiakaobaodian --out SKILLS_DIR --lang zh`

#### 作业帮 Zuoyebang

<a href="docs/apps/zuoyebang.zh.md"><img src="docs/flows/zuoyebang.zh.svg" alt="作业帮 的工作流：读原文 → 解题 → 给提示 → 讲解 → 归档 → 回顾" width="100%"></a>

步骤：读原文 → 解题 → 给提示 → 讲解 → 归档 → 回顾。生成：`anyapp.py scaffold zuoyebang --out SKILLS_DIR --lang zh`

#### 多邻国 Duolingo

<a href="docs/apps/duolingo.zh.md"><img src="docs/flows/duolingo.zh.svg" alt="多邻国 的工作流：收材料 → 查证 → 规划 → 练一轮 → 朗读 → 收尾" width="100%"></a>

步骤：收材料 → 查证 → 规划 → 练一轮 → 朗读 → 收尾。生成：`anyapp.py scaffold duolingo --out SKILLS_DIR --lang zh`

#### Kindle

<a href="docs/apps/kindle.zh.md"><img src="docs/flows/kindle.zh.svg" alt="Kindle 的工作流：收材料 → 做笔记 → 做卡片 → 规划 → 练一轮 → 收尾" width="100%"></a>

步骤：收材料 → 做笔记 → 做卡片 → 规划 → 练一轮 → 收尾。生成：`anyapp.py scaffold kindle --out SKILLS_DIR --lang zh`

#### Anki

<a href="docs/apps/anki.zh.md"><img src="docs/flows/anki.zh.svg" alt="Anki 的工作流：列提纲 → 做卡片 → 查证 → 练一轮 → 导出 → 收尾" width="100%"></a>

步骤：列提纲 → 做卡片 → 查证 → 练一轮 → 导出 → 收尾。生成：`anyapp.py scaffold anki --out SKILLS_DIR --lang zh`

### 工作室：把你自己的文件做成成品（7 个）

#### 扫描全能王 CamScanner

<a href="docs/apps/camscanner.zh.md"><img src="docs/flows/camscanner.zh.svg" alt="扫描全能王 的工作流：收材料 → 读原文 → 归档 → 建索引 → 核对 → 交付" width="100%"></a>

步骤：收材料 → 读原文 → 归档 → 建索引 → 核对 → 交付。生成：`anyapp.py scaffold camscanner --out SKILLS_DIR --lang zh`

#### 剪映 Jianying

<a href="docs/apps/jianying.zh.md"><img src="docs/flows/jianying.zh.svg" alt="剪映 的工作流：收材料 → 记录 → 做卡片 → 剪辑 → 汇总 → 交付" width="100%"></a>

步骤：收材料 → 记录 → 做卡片 → 剪辑 → 汇总 → 交付。生成：`anyapp.py scaffold jianying --out SKILLS_DIR --lang zh`

#### 谷歌相册 Google Photos

<a href="docs/apps/google-photos.zh.md"><img src="docs/flows/google-photos.zh.svg" alt="谷歌相册 的工作流：收材料 → 挑选 → 配字幕 → 出页面 → 出视频 → 交付" width="100%"></a>

步骤：收材料 → 挑选 → 配字幕 → 出页面 → 出视频 → 交付。生成：`anyapp.py scaffold google-photos --out SKILLS_DIR --lang zh`

#### 谷歌翻译 Google Translate

<a href="docs/apps/google-translate.zh.md"><img src="docs/flows/google-translate.zh.svg" alt="谷歌翻译 的工作流：收材料 → 术语表 → 翻译 → 查证 → 核对 → 交付" width="100%"></a>

步骤：收材料 → 术语表 → 翻译 → 查证 → 核对 → 交付。生成：`anyapp.py scaffold google-translate --out SKILLS_DIR --lang zh`

#### Grammarly

<a href="docs/apps/grammarly.zh.md"><img src="docs/flows/grammarly.zh.svg" alt="Grammarly 的工作流：收材料 → 修改 → 查证 → 核对 → 交付 → 学习" width="100%"></a>

步骤：收材料 → 修改 → 查证 → 核对 → 交付 → 学习。生成：`anyapp.py scaffold grammarly --out SKILLS_DIR --lang zh`

#### 领英 LinkedIn

<a href="docs/apps/linkedin.zh.md"><img src="docs/flows/linkedin.zh.svg" alt="领英 的工作流：收材料 → 匹配 → 查公司 → 写稿 → 核对 → 交付" width="100%"></a>

步骤：收材料 → 匹配 → 查公司 → 写稿 → 核对 → 交付。生成：`anyapp.py scaffold linkedin --out SKILLS_DIR --lang zh`

#### YouTube

<a href="docs/apps/youtube.zh.md"><img src="docs/flows/youtube.zh.svg" alt="YouTube 的工作流：取数据 → 收材料 → 画地图 → 剪辑 → 做笔记 → 交付" width="100%"></a>

步骤：取数据 → 收材料 → 画地图 → 剪辑 → 做笔记 → 交付。生成：`anyapp.py scaffold youtube --out SKILLS_DIR --lang zh`

### 账本：你的记录，按期回顾（3 个）

#### Keep

<a href="docs/apps/keep.zh.md"><img src="docs/flows/keep.zh.svg" alt="Keep 的工作流：记录 → 回顾 → 写稿 → 写指导 → 渲染 → 交付" width="100%"></a>

步骤：记录 → 回顾 → 写稿 → 写指导 → 渲染 → 交付。生成：`anyapp.py scaffold keep --out SKILLS_DIR --lang zh`

#### Goodreads

<a href="docs/apps/goodreads.zh.md"><img src="docs/flows/goodreads.zh.svg" alt="Goodreads 的工作流：记录 → 记一笔 → 回顾 → 写稿 → 下一步 → 交付" width="100%"></a>

步骤：记录 → 记一笔 → 回顾 → 写稿 → 下一步 → 交付。生成：`anyapp.py scaffold goodreads --out SKILLS_DIR --lang zh`

#### Rocket Money

<a href="docs/apps/rocket-money.zh.md"><img src="docs/flows/rocket-money.zh.svg" alt="Rocket Money 的工作流：记录 → 找固定支出 → 回顾 → 写稿 → 退订指引 → 交付" width="100%"></a>

步骤：记录 → 找固定支出 → 回顾 → 写稿 → 退订指引 → 交付。生成：`anyapp.py scaffold rocket-money --out SKILLS_DIR --lang zh`

### 向导：替你查清楚、讲明白的决定（3 个）

#### 小红书 Xiaohongshu

<a href="docs/apps/xiaohongshu.zh.md"><img src="docs/flows/xiaohongshu.zh.svg" alt="小红书 的工作流：问清楚 → 查资料 → 写稿 → 核对 → 渲染 → 交付" width="100%"></a>

步骤：问清楚 → 查资料 → 写稿 → 核对 → 渲染 → 交付。生成：`anyapp.py scaffold xiaohongshu --out SKILLS_DIR --lang zh`

#### 知乎 Zhihu

<a href="docs/apps/zhihu.zh.md"><img src="docs/flows/zhihu.zh.svg" alt="知乎 的工作流：问清楚 → 查资料 → 写稿 → 核对 → 交付" width="100%"></a>

步骤：问清楚 → 查资料 → 写稿 → 核对 → 交付。生成：`anyapp.py scaffold zhihu --out SKILLS_DIR --lang zh`

#### 网飞 Netflix

<a href="docs/apps/netflix.zh.md"><img src="docs/flows/netflix.zh.svg" alt="网飞 的工作流：读历史 → 今晚看啥 → 找候选 → 写稿 → 核对 → 交付" width="100%"></a>

步骤：读历史 → 今晚看啥 → 找候选 → 写稿 → 核对 → 交付。生成：`anyapp.py scaffold netflix --out SKILLS_DIR --lang zh`
<!-- flows:end -->

## 哪些 App 不能变成 Skill

两种情况不收：它的价值智能体重建不了，或者官方已经给智能体开了口子。

| 结论 | 含义 | 例子 |
|---|---|---|
| `network-bound` | 价值在于其他人、实时库存或支付 | 微信、WhatsApp、抖音和 TikTok 的信息流、美团、淘宝、Uber、滴滴 |
| `use-connector` | 已有官方 MCP 或连接器，直接用它 | 高德地图、百度地图、WPS、飞书、钉钉、Spotify、Strava、Notion、Gmail、Canva |

完整的 39 个都在 [`catalog/_excluded.json`](skills/anyapp-to-personalagents/catalog/_excluded.json) 里，每个写明原因、来源，以及智能体还能做什么。你说要微信，它会直说关系网没法重建，然后给出实在的选项：替你起草一条消息由你自己发，或者总结你提供的聊天记录导出。

## 它是怎么工作的

```mermaid
flowchart LR
    A["你说一个 App"] --> B{"适配判断：<br/>它没了你会少什么？"}
    B -- "内容、练习、<br/>一个决定" --> C["rebuild 重建"]
    B -- "加工你的文件<br/>或记录" --> D["companion 搭档"]
    B -- "人、库存、支付" --> X["network-bound：<br/>直说不行，给出能做的"]
    B -- "已有官方连接器" --> Y["use-connector"]
    C --> E["蓝图<br/>（30 个现成的，或自己写）"]
    D --> E
    E --> F["生成你自己的 Skill：<br/>SKILL.md + 记忆 + 渲染工具"]
    F --> G["当场交付第一份"]
    G --> H["你的评分"]
    H -- "调整主题、长短、深浅" --> G
```

**第一步：适配判断。** 只问一个问题：这个 App 没了，你会少了什么？

| 你会少了 | 结论 | 循环 |
|---|---|---|
| 可以读、看、听的内容 | rebuild | feed |
| 练习和复习 | rebuild | coach |
| 一个问题的答案、一个决定 | rebuild | guide |
| 对你自己文件做的加工 | companion | studio |
| 对你自己记录的梳理 | companion | ledger |
| 其他人、实时库存、支付 | network-bound | 无 |

**第二步：蓝图。** 每个 App 一个 JSON 文件，回答七个问题：用它做什么、一份成品是什么、素材从哪来、分几步做、要记住什么、什么节奏、怎么学你的口味。还要写明哪些留在原 App 里、交付前必须满足什么。每个可选工具都有写好的降级做法，所以没有语音引擎时交付的是可朗读页面，而不是报错。

**第三步：生成。** `anyapp.py scaffold` 写出一个独立的 Skill：一份 `SKILL.md`、蓝图，和两个脚本。

- `app.py` 是记忆：保存你的设置，用 Thompson 采样按评分挑主题，记住每个系列的提纲，让每一集知道前面讲过什么，按 1、2、4、7、15、30 天的莱特纳间隔安排复习，给账本类算出每期回顾，给工作室类的每一单记录校验值。
- `kit.py` 是工坊：用机器上已有的引擎配音，生成单文件网页、卡片图、用 ffmpeg 合成幻灯片视频和按剪辑表拼粗剪、Anki 卡组、日历文件和播客订阅源；还能把改稿或译文和原文对一遍数字、长度和约定的术语，把照片按拍摄时间排好并标出偏糊和几乎一样的，把扫描的多页合成一个 PDF，还能把视频观看计划里的时间跟字幕对一遍，把一周的菜谱用料合成一张购物清单。

所有状态都在你自己机器的 `~/.anyapp/<id>/` 里。`app.py export` 可以全部导出查看，`app.py reset --yes` 可以全部删除。

## 它和操控电脑的智能体、MCP 连接器、自动化有什么不同

| 做法 | 做的是什么 | 需要这个 App 和你的账号吗 | 适合什么 |
|---|---|---|---|
| 操控电脑或浏览器的智能体 | 以你的身份去点 App 的界面 | 需要 | 只存在于 App 里面的事 |
| MCP 或官方连接器 | 调用 App 的官方接口 | 需要，而且厂商得先提供 | 已经有连接器的 App：Notion、Gmail、Spotify、高德 |
| RPA、快捷指令、宏 | 重放固定的步骤 | 需要 | 永远不变的点击 |
| **AnyApp to Personal Agents** | 重建这个 App 的循环：自己做内容、自己记、自己按节奏跑 | **不需要** | 价值在内容、练习、决定，或加工你自己文件的 App |

这四种是互补的。这个 Skill 管的是另外三种够不着或不该碰的 App：厂商没有连接器、条款不允许自动化，或者内容与其去取、不如为你一个人重新做。

## 这些词是什么意思

- **个人智能体（personal agent）**：长期为一个人工作的 AI 智能体，有记忆、能用工具。OpenClaw、Hermes Agent、Claude Code、Codex 都是它的宿主。
- **Agent Skill**：一个带 `SKILL.md` 和脚本的文件夹，教会智能体做一件事。请求对得上时宿主会加载它。
- **循环（loop）**：一个 App 一遍遍为你做的那件事。这个项目归成五种：feed、coach、studio、ledger、guide。
- **蓝图（blueprint）**：描述一个 App 的循环的 JSON 文件：做什么、一份成品、素材、步骤、记忆、节奏和反馈。
- **适配判断（fit gate）**：判断一个 App 能重建（`rebuild`、`companion`）还是不能（`network-bound`、`use-connector`）。
- **一份成品（unit）**：循环每次交付的一个东西：一集节目、一次练习、一份归好档的文件、一份周回顾、一份攻略。

## 怎么安装

**OpenClaw**

```bash
git clone https://github.com/yuzhang-zhong/AnyAPP-to-PersonalAgents
openclaw skills install ./AnyAPP-to-PersonalAgents/skills/anyapp-to-personalagents
```

**Hermes Agent**

```bash
hermes skills install yuzhang-zhong/AnyAPP-to-PersonalAgents/skills/anyapp-to-personalagents
```

**Claude Code**

```bash
claude plugin marketplace add yuzhang-zhong/AnyAPP-to-PersonalAgents
claude plugin install anyapp-to-personalagents@anyapp-to-personalagents
```

**Codex、Cursor、Gemini CLI 等**（需要 GitHub CLI 2.90 以上）：

```bash
gh skill install yuzhang-zhong/AnyAPP-to-PersonalAgents anyapp-to-personalagents --agent codex --scope user
```

也可以直接把 `skills/anyapp-to-personalagents/` 复制到智能体的 skills 文件夹。各宿主的细节见 [`references/hosts.md`](skills/anyapp-to-personalagents/references/hosts.md)。

装好后对智能体说：*「把喜马拉雅变成我自己的播客电台」*，或者 *「给我做一个为大阪旅行准备的多邻国」*。

## 不用智能体也能用吗

可以。脚本是纯 Python 3.9+，没有依赖。

```bash
cd skills/anyapp-to-personalagents
python3 scripts/anyapp.py list --lang zh              # 30 个蓝图
python3 scripts/anyapp.py find "微信"                  # 不适用，并说明原因
python3 scripts/anyapp.py show keep --lang zh         # 读一个蓝图
python3 scripts/anyapp.py check ximalaya --have web   # 这台机器上哪些步骤会降级
python3 scripts/anyapp.py scaffold ximalaya --out ~/skills --lang zh   # 写出独立 Skill
```

## 目录里没有的 App 怎么加

```bash
python3 scripts/anyapp.py fit --value practice --connector no
python3 scripts/anyapp.py new my-app --name "My App" --loop coach --lang zh --out my-app.json
# 把所有 TODO 填好（validate 会列出还没填的字段），然后：
python3 scripts/anyapp.py validate my-app.json
python3 scripts/anyapp.py scaffold my-app.json --out ~/skills
```

[`references/method.md`](skills/anyapp-to-personalagents/references/method.md) 用实例讲了那七个问题，[`references/blueprint.md`](skills/anyapp-to-personalagents/references/blueprint.md) 说明了每个字段。欢迎提交新蓝图的 PR，需要 `python3 -m unittest discover -s tests` 全部通过。

## 常见问题

**AnyApp to Personal Agents 是什么？**
一个 MIT 许可的开源 Agent Skill，把一个 App 变成个人智能体自己跑的 Skill。它带 30 个中美高使用量 App 的蓝图，还有一个为每个 App 写出独立 Skill 的生成器。

**喜马拉雅、多邻国、Kindle、Keep、哔哩哔哩有 MCP 吗？**
2026 年 12 月 15 日核对时，目录里的 30 个 App 都没有找到官方 MCP 或智能体连接器，这正是收录它们的原因。核对过程和来源在 [docs/selection.zh-CN.md](docs/selection.zh-CN.md)。已经有连接器的 App 列为 `use-connector`。

**实测过吗？**
测过，三种方式。136 项自动测试在 Python 3.9 和 3.13 上通过；主 Skill 和生成出来的 Skill 能在 OpenClaw 2026.12.12 和 Hermes Agent 0.19.0 上加载（2.19 版重新验证过）；2026 年 12 月 15 日，三个全新的智能体会话只拿到 Skill 文件夹和一句用户请求，处理了 8 个请求：5 个交付了第一份成品，其中 3 个带真实配音，另外 3 个被正确地拒绝或指向连接器。这些会话报告了 8 个问题，2.1 版已全部修好。之后第四个全新会话拿 2.1 版又跑了两个请求（一段睡前冥想、一个目录里没有的应用），它查出的问题在 2.2 版里修好了。2.3 版又修了三个问题，是把三个问答类 Skill（知乎、小红书、Netflix）手动走一遍时发现的；2.4 版给剪映 Skill 加了一个工具，检查剪辑表并拼出粗剪，不用再让智能体自己写 ffmpeg 命令；2.5 版让播客或课程系列有一份存下来的提纲，每一集都知道自己是第几集、前面讲过什么；2.6 版加了 `kit.py compare`，列出改稿或译文和原文之间对不上的数字和约定术语，Grammarly、Google 翻译和 LinkedIn 三个 Skill 用它来核对；2.7 版让 Google 相册的相册页真正放得进照片（2.6 版的页面一张都显示不了），并让扫描全能王能把多页合成一个 PDF；2.8 版把 YouTube 观看计划的片段和时间戳跟字幕对一遍，把扫描全能王的索引跟放进去的文件对一遍；2.9 版让深浅按主题分开记：说物理那一集「太难」，历史那几集不会跟着变浅；2.10 版让下厨房的购物清单直接从菜谱生成，同一样食材的用量加在一起，并在每道菜里搜一遍用户的过敏原；2.11 版让 Rocket Money 一条命令导入整份银行或信用卡账单，已经记过的行自动跳过，跳过的和读不出来的行都列出来；2.12 版拿 Keep 和 Nike Run Club 的训练计划和上一周比：总分钟数最多多 10%，上周太累或有缺练就不加量；2.13 版让 Anki 和 Kindle 导入卡片时列出重复的卡、缺一面的行和背面太长的卡；2.14 版让 Rocket Money 直接从账本里找出订阅：同一商家的固定扣款，附上下次扣款日、一年花费、涨价和已经停扣的；2.15 版让小红书攻略的费用卡从价格表自动合计，并对照预算；2.16 版把墨迹天气记下的预报变成当天的决定，超过十二小时的预报不用，官方预警放在最前面；2.17 版把 14 个蓝图中文里指用户的「他」改成「用户」，`validate` 也会拦下这种写法；2.18 版在今日头条的早报发出前检查来源、报道时间、重复和单一来源；2.19 版检查知乎圆桌回答里每种立场有没有主张者、打开过的来源，每处分歧有没有标明类型。出了哪些问题、每个是怎么修的，都写在 [docs/field-test.zh-CN.md](docs/field-test.zh-CN.md)。

**这是一个操控 App 的自动化工具吗？**
不是。它从不登录、抓取或自动操作任何 App，只用公开资料和你提供的文件做新的内容。

**它会复制喜马拉雅、得到、多邻国这些 App 里的内容吗？**
不会。付费和有版权的内容都留在原 App 里。每个蓝图都有一行 `stays_in_app`，写明智能体不替代什么。

**智能体能替我用微信吗？为什么不支持微信？**
微信的价值是上面的人。关系网没法由智能体重建。电商、打车和支付也是同样的道理。

**为什么 Notion、Gmail、Spotify、高德地图不在目录里？**
它们已经有官方 MCP 或连接器，直接用就好。这个目录收的是智能体现在还够不着的 App。

**支持哪些个人智能体？**
任何能加载 Agent Skills 文件夹的智能体。已经在 OpenClaw 2026.12.12 和 Hermes Agent 0.19.0 上安装并加载成功，目录结构同时符合 Claude Code 和 Codex 的约定。

**需要什么环境？**
Python 3.9 以上。可选：语音引擎（出音频）、ffmpeg（出视频）、Pillow（出卡片图）。没有这些时交付网页和文字，并说明差别。

**我的数据在哪？**
在你自己的机器上，`~/.anyapp/` 里。脚本本身不联网，只有一个可以关掉的例外：如果装了可选的 `edge-tts` 语音引擎，稿子的文字会发给微软的语音服务来配音。把 `ANYAPP_TTS_BACKENDS` 设成本地引擎或 `none`，就全部留在本地。

## 项目结构

```
skills/anyapp-to-personalagents/
  SKILL.md              智能体遵循的方法
  catalog/              30 个蓝图、_excluded.json、_index.json
  references/           方法、蓝图字段、各宿主安装、目录页（中英）
  scripts/anyapp.py     list、find、show、fit、new、validate、check、scaffold、build
  scripts/runtime/      app.py（记忆和节奏）、kit.py（渲染工具）
tests/                  136 项测试，只用标准库
docs/selection.zh-CN.md 30 个 App 的依据和排除清单
docs/flows/             60 张工作流图（30 个 App，中英各一张）
docs/apps/              每个 App 一页
docs/field-test.zh-CN.md 三个全新智能体会话的实测记录
docs/llms.txt           给语言模型看的项目导览（纯文本）
tools/build_site.py     从目录生成图和页面
```

## 怎么引用

用 [`CITATION.cff`](CITATION.cff)，或：Zhong, Y. (2026). *AnyApp to Personal Agents*（2.19.0 版）. https://github.com/yuzhang-zhong/AnyAPP-to-PersonalAgents

## 许可

MIT。各 App 名称是其所有者的商标，这里只用来说明每个蓝图重建的是什么。本项目与它们没有任何关联。
