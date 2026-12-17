<img src="../icons/nyt-games.svg" alt="" width="56" height="56">

# 把NYT Games变成你的 personal agent 的一个组件

**用开源的 [AnyApp to Personal Agents](../../README.zh-CN.md)，agent 不去操作NYT Games，而是把它的用处重建出来：** 每天给你出一道专属谜题：迷你填字、词梯（每步只改一个字母）或者十六词分四组的方格，内容取自你自己的兴趣，用词贴合你的词汇水平；做成一个页面，答案放在最后，难度按你花的时间来调。

[English](nyt-games.md) · [全部 30 条工作流](../../README.zh-CN.md#30-个-app30-条工作流) · [网页](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/zh/apps/nyt-games.html) · 循环： `feed` · 蓝图： `catalog/nyt-games.json`

![NYT Games 的工作流：规划 → 搭建 → 查证 → 解题 → 渲染 → 交付](../flows/nyt-games.zh.svg)

## 它替你做的是哪件事

每天一道小谜题，难度刚好有成就感，喝杯咖啡的工夫能做完。

## 你说什么，拿到什么

- **你说：** 给我做一道属于我自己的每日谜题，像纽约时报那种，但内容是观鸟、西班牙菜和字体排印。我做 The Mini 大概两分钟。
- **你拿到：** 每天早上 07:30 一个页面：周一是一道 5×5 填字，格子里有 WREN 和 SERIF；周二是一道五步的词梯；周三是十六个厨房和字体方面的词，要分成四组。答案是页面最后的一张卡片；你说一句「4 分钟，太简单」，之后的提示就会难一些。

## 具体分哪几步

1. **规划** 读 `app.py plan` 给的任务单：从哪个兴趣取材、目标用时多少、难度如何。再定题型，迷你填字、词梯、四组分类轮着来；评分明显偏向某一种时就多出那一种。
   - **你来确认**：难度和主题
2. **搭建** 从零开始出题：5×5 的填字，横竖每个词都是真实存在的词，提示自己写；或者四到七步的词梯，每步只改一个字母；或者十六个词，能分成四组、每组四个，其中留一处容易分错的地方。至少三分之一的答案取自用户的兴趣。
3. **查证** (`web`) 用词典核对每个答案的拼写和词义，用参考资料核对提示里用到的每个事实。
   - 没有 `web`： 只用有把握的常见词和事实；提示里有没法确认的事实，就换一条。
   - **退回「搭建」**：有答案不是真正的词
4. **解题** 只看用户会看到的内容，自己从头做一遍：交叉处的字母对得上，词梯每一步都是真词，十六个词只有一种分法能分成这四组。有问题就重出，直到恰好只有一个解；同时确认格子、提示和分组都没有取自任何已发表的谜题。
   - **退回「搭建」**：不止一个解
5. **渲染** 写 `puzzle.json`：格子用一行行文字表示，提示做成列表，答案做成最后的一张翻面卡片；然后运行 `kit.py page --in puzzle.json --out puzzle.html`。
6. **交付** 发出页面，用一句话点出今天的主题，用 `app.py log` 记录并带上 `--tag type=crossword` 这样的题型标签。问用户用了多久、打几分，再 `app.py rate last 分数 --note "6 分钟，太简单"`。

## 它只问一次的问题

- 谜题从哪些领域取材？说三到六个：你的专业、爱好、去过的地方、在追的剧都行。
- 用哪种语言出题？你在这门语言里的词汇量大概是日常水平、读书多，还是专业级？
- 喜欢哪几种：迷你填字、词梯，还是四组分类？一道题做几分钟合适？

## 它怎么越用越懂你

实际用时和目标用时的差距、1 到 5 分的评分，加上「太简单」「太难」「多来点这种」这类一句话。

会调整：用词和提示的难度、目标用时、哪种题型多出、主题多从哪个兴趣里取。

## 循环背后是什么算法

**推荐系统**。和YouTube、抖音、今日头条信息流背后的「召回 → 排序 → 重排」流水线是同一种方法，只是缩小到一个人。

1. 召回：点名的要求、在讲的系列、兴趣，以及传进来的候选
2. 排序：兴趣匹配 × 新鲜度 × 长度匹配 × 系列加成
3. 探索：对每个主题的 Beta 后验做汤普森采样，没试过的主题也有机会
4. 重排：最大边际相关（MMR），不让一个主题占满一天

学习来源：每份的星级、「太长」这类评价，以及每次 `pick`。

## 交付前它核对什么

- 谜题恰好只有一个解，页面上给的答案能解开它。
- 每个答案都是在词典或参考资料里核对过的真实词语或名称，难度符合用户的词汇水平。
- 谜题是原创的：格子、提示和分组都没有照搬《纽约时报》或其他已发表的谜题，页面也不用它们的名称和样式。
- 答案和最近 30 道题里用过的不重复。
- 答案排在页面最后，不点开就看不到。

## 哪些事还得用NYT Games

Wordle、Connections、Spelling Bee 和填字游戏本身，编辑出的题、你的连胜记录、一起比成绩的朋友，都留在 NYT Games。这里是另一道围绕你自己世界的题，不复制也不预测他们的题。

## agent 需要什么能力

必需： `write`。 有了更好： `web`。 缺少可选能力时，按上面写的替代办法做，并且会告诉你。

## 怎么用

装好这个 Skill（[安装说明](../../README.zh-CN.md#安装)），把上面那句话说给你的 agent。也可以自己生成独立的 Skill：

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold nyt-games --out SKILLS_DIR --lang zh
```

完整蓝图：[`catalog/nyt-games.json`](../../skills/anyapp-to-personalagents/catalog/nyt-games.json)

## 为什么收录NYT Games

- **使用情况：** 2025 年全年这些游戏被玩了超过 112 亿次，其中 Wordle 42 亿次（美联社 2026 年 1 月报道）。游戏业务的用户数和订阅数没有单独公布；《纽约时报》全公司 2026 年第三季度有 1376 万订阅用户，其中纯数字订阅 1322 万（2026 年 11 月 4 日公布）。 ([来源 1](https://wtop.com/consumer-news/2026/01/this-just-in-from-the-new-york-times-its-first-2-player-game-and-an-evolving-business-model/) · [来源 2](https://www.niemanlab.org/2026/11/the-new-york-times-stays-on-track-to-reach-15-million-subscribers-by-the-end-of-2027/))
- **官方连接器：** 没有找到官方 MCP 或智能体连接器。 核对于 2026-12-15。

## 同一种循环的其他 App

[哔哩哔哩](bilibili.zh.md) · [得到](dedao.zh.md) · [番茄小说](fanqie.zh.md) · [墨迹天气](moji-weather.zh.md) · [今日头条](toutiao.zh.md) · [下厨房](xiachufang.zh.md) · [喜马拉雅](ximalaya.zh.md) · [Calm](calm.zh.md) · [Google News](google-news.zh.md) · [Nike Run Club](nike-run-club.zh.md)
