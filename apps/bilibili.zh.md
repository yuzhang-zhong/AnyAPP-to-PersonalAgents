<img src="../icons/bilibili.svg" alt="" width="56" height="56">

# 把哔哩哔哩 (Bilibili)变成你的 personal agent 的一个组件

**用开源的 [AnyApp to Personal Agents](../../README.zh-CN.md)，agent 不去操作哔哩哔哩，而是把它的用处重建出来：** 只为你一个人做讲解视频课：每节课写稿、画卡片、配音、合成一条短视频，从你已经会的地方讲起，连成一个系列。

[English](bilibili.md) · [全部 30 条工作流](../../README.zh-CN.md#30-个-app30-条工作流) · [网页](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/zh/apps/bilibili.html) · 循环： `feed` · 蓝图： `catalog/bilibili.json`

![哔哩哔哩 的工作流：规划 → 查资料 → 写脚本 → 核对 → 出画面 → 配音 → 剪辑 → 交付](../flows/bilibili.zh.svg)

## 它替你做的是哪件事

靠一条接一条讲得清楚的短视频，把一门东西学下来。

## 你说什么，拿到什么

- **你说：** B 站收藏了一堆线性代数视频都没看。给我做一个自己的系列：每节四分钟，一周三节，从高中数学讲起。
- **你拿到：** 每周一、三、五 20:00 一条四分钟的竖屏视频，第一节是「向量是什么：用你的通勤路线来讲」，十张卡片配旁白，结尾一道练习，附带来源的笔记。

## 具体分哪几步

1. **规划** 读 `app.py plan` 给的任务单。同一个主题的课组成一个系列。任务单里没有 `series`，或者 `series.finished` 为 true 时，先从用户已经会的地方起步，写一份四到八节课的提纲，存起来：`app.py series set "主题" --title "系列名" --episode "..." --episode "..."`；再运行 `app.py plan --show`，任务单里就有这节课在系列里的位置。讲 `series.this` 写的那一节，接着 `so_far` 往下讲，写下唯一的学习目标：看完以后用户能做到某一件具体的事。
   - **你来确认**：确认这一课的提纲
2. **查资料** (`web`) 为这节课找两个以上靠得住的来源，记下事实、常用例子和常见错误，每条注明出处。
   - 没有 `web`： 只讲有把握的定论或用户给的材料，并在课程笔记里说明这节课没有联网查证。
3. **写脚本** 把这节课写成 6 到 12 张卡片。每张有几个字的标题、屏幕上最多三行短句，以及对应的旁白，每张约 20 秒。用一个问题开头，结尾回顾并留一道练习。
4. **核对** 把卡片和旁白对着资料笔记读一遍。没有出处的事实、五秒内读不完的卡片、跳过了系列里还没讲的前置内容的地方，都改掉。
   - **退回「查资料」**：有说法没有出处
5. **出画面** (`image`) `kit.py cards --in cards.json --out frames` 画卡片。
   - 没有 `image`： 不做视频。用 `kit.py page` 把这节课做成一页，每张卡片一节；有语音引擎的话把音频附上。
6. **配音** (`tts`) `kit.py tts --in narration.md --out voice.mp3` 录旁白，一张卡片的台词一段。
   - 没有 `tts`： 做成无声视频，把旁白作为字幕写在每张卡片上。
7. **剪辑** (`ffmpeg`) `kit.py video --images frames/*.png --audio voice.mp3 --out lesson.mp4` 把卡片和配音剪在一起，每张卡片在读到它的时候出现。
   - 没有 `ffmpeg`： 把卡片和音频分开发，并写明顺序，说明这台机器没有装 ffmpeg。
   - **退回「写脚本」**：有张卡片停留太短，来不及看
8. **交付** 发出视频，带上标题、这是系列的第几节和那道练习。`app.py log` 记录时带上 `--tag series=...`，再请用户打 1 到 5 分，问一句节奏合不合适。

## 它只问一次的问题

- 想学什么？学完要能做到什么？
- 现在已经懂多少？一两句话说说就行。
- 一周几节？每节多长？
- 竖屏给手机看，还是横屏给大屏幕看？

## 它怎么越用越懂你

每节 1 到 5 分，练习做没做出来，以及「太快」「太简单」这样的一句话。

会调整：每节多长、每节往前迈多大一步、哪些系列继续做、一张卡片上放多少字。

## 循环背后是什么算法

**推荐系统**。和YouTube、抖音、今日头条信息流背后的「召回 → 排序 → 重排」流水线是同一种方法，只是缩小到一个人。

1. 召回：点名的要求、在讲的系列、兴趣，以及传进来的候选
2. 排序：兴趣匹配 × 新鲜度 × 长度匹配 × 系列加成
3. 探索：对每个主题的 Beta 后验做汤普森采样，没试过的主题也有机会
4. 重排：最大边际相关（MMR），不让一个主题占满一天

学习来源：每份的星级、「太长」这类评价，以及每次 `pick`。

## 交付前它核对什么

- 这节课只有一个学习目标，结尾的练习考的就是它。
- 每个事实都能对上记下的出处，课程笔记里列出来源。
- 没有哪张卡片超过三行，视频时长和任务单要求相差不超过 15%。
- 视频能从头播到尾，旁白和卡片的顺序对得上。

## 哪些事还得用哔哩哔哩

UP 主和他们的视频、番剧、弹幕、直播和社区都留在 B 站。智能体根据资料做新的课，不下载、不剪辑、不重配任何人的视频。

## agent 需要什么能力

必需： `write`。 有了更好： `web`, `image`, `tts`, `ffmpeg`。 缺少可选能力时，按上面写的替代办法做，并且会告诉你。

## 怎么用

装好这个 Skill（[安装说明](../../README.zh-CN.md#安装)），把上面那句话说给你的 agent。也可以自己生成独立的 Skill：

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold bilibili --out SKILLS_DIR --lang zh
```

完整蓝图：[`catalog/bilibili.json`](../../skills/anyapp-to-personalagents/catalog/bilibili.json)

## 为什么收录哔哩哔哩

- **使用情况：** 2026 年第三季度月活 3.94 亿、日活 1.24 亿（公司财报）。QuestMobile 只算 App 的口径是 2026 年 1 到 10 月月均 2.35 亿。 ([来源 1](https://finance.eastmoney.com/a/202611263940665780.html) · [来源 2](https://www.digitaling.com/articles/1643879.html))
- **官方连接器：** 没有找到官方 MCP 或智能体连接器。有社区自己做的，都不是哔哩哔哩官方出品。 核对于 2026-12-15。

## 同一种循环的其他 App

[得到](dedao.zh.md) · [番茄小说](fanqie.zh.md) · [墨迹天气](moji-weather.zh.md) · [今日头条](toutiao.zh.md) · [下厨房](xiachufang.zh.md) · [喜马拉雅](ximalaya.zh.md) · [Calm](calm.zh.md) · [Google News](google-news.zh.md) · [Nike Run Club](nike-run-club.zh.md) · [NYT Games](nyt-games.zh.md)
