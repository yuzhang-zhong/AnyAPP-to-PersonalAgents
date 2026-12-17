<img src="../icons/grammarly.svg" alt="" width="56" height="56">

# 把Grammarly变成你的 personal agent 的一个组件

**用开源的 [AnyApp to Personal Agents](../../README.zh-CN.md)，agent 不去操作Grammarly，而是把它的用处重建出来：** 按你自己的口吻改稿：给回一份干净的版本和一张简短的修改清单，每条都说明理由；同时维护一份文风表，记下你爱用和不用的词，每次你接受或退回修改，它都会更新。

[English](grammarly.md) · [全部 30 条工作流](../../README.zh-CN.md#30-个-app30-条工作流) · [网页](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/zh/apps/grammarly.html) · 循环： `studio` · 蓝图： `catalog/grammarly.json`

![Grammarly 的工作流：收材料 → 修改 → 查证 → 核对 → 交付 → 学习](../flows/grammarly.zh.svg)

## 它替你做的是哪件事

发出去的文字没有错、读着清楚，而且不像别人替你写的。

## 你说什么，拿到什么

- **你说：** 帮我当一回 Grammarly，改改这封给董事会的进展邮件。收紧一点，还得像我写的，数字别动。
- **你拿到：** 邮件从 540 词改到 390 词，六条修改各附一句理由，另有一条提醒：第 2 段写的是「Q3」，第 4 段写的是「third quarter of 2025」，留给你自己定。

## 具体分哪几步

1. **收材料** (`files`) 把稿子存成文件，用 `app.py job new --input draft.md` 开一单。记下这篇写给谁、要达到什么目的。
2. **修改** 先读状态文件夹里的 `style.md`，再按约定的力度改：改错、删废话、拆开绕的长句；用户自己的说法只要通顺就保留。
   - **你来确认**：逐条接受或拒绝修改
3. **查证** (`web`) 用法、拼写或事实拿不准的地方，先查清楚再改。
   - 没有 `web`： 拿不准的地方保持原样，列到「未核实」里，让用户自己决定。
4. **核对** 运行 `kit.py compare --source draft.md --result edited.md --no-longer`；状态文件夹里有了 `avoid.txt` 之后再加上 `--avoid`（用户要求扩写时去掉 `--no-longer`）。它列出的少了或多了的数字、查到的禁用词，要么改回来，要么写进提醒。再把改稿和原稿逐句对一遍：凡是会改变意思、人名或承诺的修改，都恢复原文，改成提醒。
   - **退回「修改」**：意思被改了
5. **交付** 先给干净的版本，再列最多八条修改、每条一句理由，最后是提醒事项。`app.py job done 单号 --output edited.md`，再 `app.py log`。
6. **学习** 用户接受或退回某条修改时，在 `style.md` 里加一行：用户保留的词、用户不用的词，或要尊重的写作习惯。不用的词同时在旁边的 `avoid.txt` 里单独写一行，`kit.py compare --avoid` 读的就是这个文件。用 `app.py rate last 分数 --note` 记下这次改得怎么样。

## 它只问一次的问题

- 贴两三段你自己写的、比较满意的文字，让我先熟悉你的口吻。
- 有哪些词或写法，你绝对不想出现在自己的文字里？
- 改到什么程度：只改错、收紧一些，还是可以放手重写？
- 你用哪种语言写（比如美式还是英式英语）？最常写给谁看？

## 它怎么越用越懂你

用户接受了哪些修改、退回了哪些，以及给这次改稿打的 1 到 5 分。

会调整：文风表：常用词和禁用词、改动的力度、每类文字的正式程度、哪些修改需要解释。

## 循环背后是什么算法

**创意多臂老虎机**。和剪映模板和广告平台的创意测试：每种风格选择都是一只「臂」是同一种方法，只是缩小到一个人。

1. 臂：蓝图记录的每个风格维度上的每个取值
2. 采样：按这个取值得到的星级做汤普森采样
3. 推荐：每个维度取最好的值，或在传进来的预设里排出最好的

学习来源：带这些标签记录的成品得到的星级，以及每次 `pick`。

## 交付前它核对什么

- 事实、数字、人名、日期和承诺都和原稿一致，有出入的都列在提醒里。
- 改好的稿子里没有禁用词表里的词。
- 修改清单里每条都有理由，总数不超过八条。
- 改稿不比原稿长，除非用户要求扩写。

## 哪些事还得用Grammarly

在各个 App 和浏览器输入框里边打字边检查，这还是 Grammarly 的事。智能体只改你交给它的稿子，不会待在你的键盘里。

## agent 需要什么能力

必需： `write`, `files`。 有了更好： `web`。 缺少可选能力时，按上面写的替代办法做，并且会告诉你。

## 怎么用

装好这个 Skill（[安装说明](../../README.zh-CN.md#安装)），把上面那句话说给你的 agent。也可以自己生成独立的 Skill：

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold grammarly --out SKILLS_DIR --lang zh
```

完整蓝图：[`catalog/grammarly.json`](../../skills/anyapp-to-personalagents/catalog/grammarly.json)

## 为什么收录Grammarly

- **使用情况：** 日活用户超过 4000 万，服务 5 万家机构（公司新闻稿，2025 年 10 月 29 日，当时公司更名为 Superhuman）。 ([来源](https://www.businesswire.com/news/home/20251029236844/en))
- **官方连接器：** Grammarly 写作助手本身没有找到官方 MCP 或智能体连接器。同公司的 Superhuman Mail 和 Superhuman Docs 有连接器。 核对于 2026-12-15。

## 同一种循环的其他 App

[扫描全能王](camscanner.zh.md) · [剪映](jianying.zh.md) · [谷歌相册](google-photos.zh.md) · [谷歌翻译](google-translate.zh.md) · [领英](linkedin.zh.md) · [YouTube](youtube.zh.md)
