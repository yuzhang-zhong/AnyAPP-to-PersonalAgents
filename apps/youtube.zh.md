<img src="../icons/youtube.svg" alt="" width="56" height="56">

# 把YouTube变成你的 personal agent 的一个组件

**用开源的 [AnyApp to Personal Agents](../../README.zh-CN.md)，agent 不去操作YouTube，而是把它的用处重建出来：** 把一个长视频变成一份观看计划：根据字幕文本挑出最值得看的 20 分钟，列成带时间戳的片段清单，配上笔记和五道小测题，做成一个页面，你回到 YouTube 只看这几段就行。

[English](youtube.md) · [全部 30 条工作流](../../README.zh-CN.md#30-个-app30-条工作流) · [网页](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/zh/apps/youtube.html) · 循环： `studio` · 蓝图： `catalog/youtube.json`

![YouTube 的工作流：取数据 → 收材料 → 画地图 → 剪辑 → 做笔记 → 出小测 → 交付](../flows/youtube.zh.svg)

## 它替你做的是哪件事

不用搭上一整晚，也能把一个长视频里有用的部分看到、记住。

## 你说什么，拿到什么

- **你说：** 这个大会演讲有 2 小时 10 分钟，我只有 20 分钟。字幕文本在这里，我想看他们怎么把云服务账单降下来的那部分。
- **你拿到：** 一个 watch-plan.html：七个片段共 19 分 40 秒，比如 00:41:10 到 00:44:30「把批处理任务迁到竞价实例」；八条带时间戳的笔记；五道小测题，答案在卡片背面；最后一句话说明略过了哪三个话题。

## 具体分哪几步

1. **取数据** (`web`) 用户给的是链接而不是字幕文本时，读取视频的标题、频道、时长和带时间戳的公开字幕，把字幕存成 `transcript.txt`。只读文字，绝不下载视频或音频。
   - 没有 `web`： 请用户打开视频下方的转写文稿面板（Show transcript），连同时间戳一起复制，粘贴过来或者存成文件发来。
   - **有时才做**：用户发的是链接而不是逐字稿
2. **收材料** (`files`) 粘贴来的文字先存成 `transcript.txt`，再用 `app.py job new --input transcript.txt` 开一单并记下文件的校验值。确认时间戳一直标到视频结尾；完全没有时间戳的话，请用户换一份带时间戳的。
3. **画地图** 在话题转换的地方把字幕切成若干段，每段记下开始时间、结束时间和一句话的内容概括。再按用户想从视频里得到的东西，把每段标成核心、辅助或可跳过。
   - **你来确认**：哪些部分值得看
4. **剪辑** 按原来的先后顺序选段，直到总时长达到目标，误差不超过一分钟。每段写明开始时间、结束时间、时长和一句值得看的理由，最后用一句话交代没选进来的内容。
5. **做笔记** 用自己的话写六到十条笔记，每条标出对应的时间戳，原话最多引一个短句。再出五道只看选中片段就能答的小测题，每题附答案和时间戳。
   - **退回「剪辑」**：时间点和字幕对不上
6. **出小测** 就值得看的部分写五个问题，每题都能在某一段里找到答案，答案里写上时间点。
7. **交付** 把片段清单（每段写成 `12:30-15:10` 加上理由）、笔记和小测题（写成 `Q:`、`A:` 两行，页面上会变成翻面卡片，每个答案带时间戳）放进 `plan.md`。运行 `kit.py timecheck --transcript transcript.txt --plan plan.md --target 分钟数 --questions 题数`，把它列出的问题全部改掉，再运行 `kit.py page --in plan.md --out watch-plan.html`。然后 `app.py job done 单号 --output watch-plan.html`，用 `app.py log` 记录并带上 `--tag subject=...`，请用户打 1 到 5 分。

## 它只问一次的问题

- 看这个视频是想得到什么：主要观点、操作步骤，还是某个具体问题的答案？
- 打算花多少分钟看？默认 20 分钟。
- 这个话题你已经了解多少？了解的部分计划里可以跳过。

## 它怎么越用越懂你

每份计划 1 到 5 分，加上「太长」「太单薄」「题太简单」这类一句话，以及用户说自己跳过了哪几段。

会调整：目标时长、保留多少背景铺垫、笔记写几条、小测题的难度。

## 循环背后是什么算法

**创意多臂老虎机**。和剪映模板和广告平台的创意测试：每种风格选择都是一只「臂」是同一种方法，只是缩小到一个人。

1. 臂：蓝图记录的每个风格维度上的每个取值
2. 采样：按这个取值得到的星级做汤普森采样
3. 推荐：每个维度取最好的值，或在传进来的预设里排出最好的

学习来源：带这些标签记录的成品得到的星级，以及每次 `pick`。

## 交付前它核对什么

- 片段清单里的每个开始和结束时间都能在字幕里找到；片段按顺序排列，互不重叠。
- 各片段时长相加等于目标时长，误差不超过一分钟。
- 每条笔记、每道题的答案都指向选中片段内的时间戳，并且在那里确实找得到。
- 小测题的数量和设置里的一致，每题只有一个明确的答案。
- 没有下载、剪辑或重新上传任何视频和音频；每条笔记引用的原话不超过一个短句。

## 哪些事还得用YouTube

视频本身、创作者的频道、评论、订阅和推荐都留在 YouTube。选出来的片段你还是去 YouTube 上看；智能体只读字幕文本，不下载、不剪辑、不重新上传任何东西。

## agent 需要什么能力

必需： `write`, `files`。 有了更好： `web`。 缺少可选能力时，按上面写的替代办法做，并且会告诉你。

## 怎么用

装好这个 Skill（[安装说明](../../README.zh-CN.md#安装)），把上面那句话说给你的 agent。也可以自己生成独立的 Skill：

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold youtube --out SKILLS_DIR --lang zh
```

完整蓝图：[`catalog/youtube.json`](../../skills/anyapp-to-personalagents/catalog/youtube.json)

## 为什么收录YouTube

- **使用情况：** YouTube 不公布总月活，官方媒体页只说登录用户「数以十亿计」。每月有超过 20 亿登录用户观看音乐视频（YouTube，2025 年 10 月 23 日）；YouTube Music 和 Premium 的订阅用户为 1.25 亿，含试用（YouTube，2025 年 3 月 5 日）。这两个数字是从一个引用 YouTube 官方博客的二手页面上读到的。 ([来源](https://www.digitalapplied.com/blog/youtube-statistics-2026-platform-data-points))
- **官方连接器：** 没有找到官方 MCP 或智能体连接器。Google 自己的 MCP 服务器列表（2026-12-11 更新）里没有 YouTube。Anthropic 的目录里有第三方 vidIQ 做的 YouTube 研究连接器，社区也有读取字幕的服务器，都不是 YouTube 官方出品。 核对于 2026-12-15。

## 同一种循环的其他 App

[扫描全能王](camscanner.zh.md) · [剪映](jianying.zh.md) · [谷歌相册](google-photos.zh.md) · [谷歌翻译](google-translate.zh.md) · [Grammarly](grammarly.zh.md) · [领英](linkedin.zh.md)
