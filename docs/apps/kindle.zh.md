<img src="../icons/kindle.svg" alt="" width="56" height="56">

# 把Kindle变成你的 personal agent 的一个组件

**用开源的 [AnyApp to Personal Agents](../../README.zh-CN.md)，agent 不去操作Kindle，而是把它的用处重建出来：** 把你的 Kindle 划线变成读书笔记和复习习惯：把每本书的划线按主题归好、写成笔记，值得记住的想法各做一张卡片，再按间隔重复让它们回到你面前。

[English](kindle.md) · [全部 30 条工作流](../../README.zh-CN.md#30-个-app30-条工作流) · [网页](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/zh/apps/kindle.html) · 循环： `coach` · 蓝图： `catalog/kindle.json`

![Kindle 的工作流：收材料 → 做笔记 → 提炼 → 做卡片 → 规划 → 练一轮 → 收尾](../flows/kindle.zh.svg)

## 它替你做的是哪件事

书合上一年以后，当时划过线的想法还记得。

## 你说什么，拿到什么

- **你说：** 这是我 Kindle 里的 My Clippings.txt。先从《思考，快与慢》开始，帮我把它真正记住。
- **你拿到：** 一页读书笔记，把你的 64 条划线归成 5 个主题；导入 12 张卡片，另有可导入 Anki 的 deck.tsv；每晚 21:00 学五张新卡。没答上来的卡第二天再来，记住了的按 1、2、4、7、15、30 天的间隔回来。

## 具体分哪几步

1. **收材料** (`files`) 读 `My Clippings.txt` 或保存下来的导出文件，拆成一条条记录：书名、作者、位置、日期、内容，以及它是划线还是用户自己的批注。去掉完全重复的记录，两条划线有重叠时留长的那条，然后报告每本书各有多少条。
2. **做笔记** 针对选定的那本书，把划线归成三到六个主题并写成笔记：每个主题先用自己的话写一句，再列出支撑它的划线、位置和用户写过的批注。用 `kit.py page --in notes.md --out notes.html` 出成页面。
   - **你来确认**：哪些划线做成卡片？
3. **提炼** `kit.py page --in notes.md --out book.html` 把主题整理成一页能保存的读书笔记，每条划线都带位置。
4. **做卡片** 挑出值得记住的想法，数量不超过设置里的 `cards_per_book`。每个写成一张卡：正面是问题，背面用自己的话写两句答案并注明位置，标签写书名。存成 `cards.tsv`（正面、背面、标签三列），运行 `app.py card import cards.tsv --max-words 40`，它列出的重复卡、缺一面的行和太长的卡要改好；用户想放进 Anki 的话，再运行 `kit.py deck --in cards.tsv --out deck`。
5. **规划** `app.py plan` 给出今天到期的卡片和可以新学的卡片。先排到期的，不同的书穿插着来，别让同一本书的两张卡挨在一起。
6. **练一轮** 一次只问一张卡，等用户用自己的话回答。亮出背面，用一句话指出漏了什么，然后 `app.py grade 卡片 again|hard|good|easy` 记录。
   - **退回「做卡片」**：卡片有歧义
7. **收尾** 说一下今天复习了几张、哪些想法没记住、明天有几张到期，再用 `app.py log` 记录这次复习。有新书的划线进来时，从读取文件那一步开始再走一遍。

## 它只问一次的问题

- 划线文件在哪里：阅读器里的 My Clippings.txt，还是你另外导出保存、可以粘贴过来的内容？
- 先整理哪一本？想从里面留下什么？
- 每天学几张新卡，什么时候复习？

## 它怎么越用越懂你

每张卡记为 again、hard、good 或 easy；用户也可以直接说哪张卡不值得留，或者漏了哪个想法。

会调整：每张卡片什么时候再出现、每天学几张新卡、一本书做几张卡、哪类想法会做成卡片。

## 循环背后是什么算法

**掌握度追踪**。和多邻国的半衰期回归（Settles 和 Meeder，2016），叠在 Anki 式间隔复习之上是同一种方法，只是缩小到一个人。

1. 每张卡的特征：答对几次、答错几次
2. 半衰期 h = 2^(θ·x) 天
3. 当前记得的概率 p = 2^(−距上次复习天数 / h)
4. 排序：最容易忘的先练；每个标签的掌握度是 p 的平均

学习来源：每次 `grade` 都让 θ 朝实际结果走一步梯度。

## 交付前它核对什么

- 每张卡片、笔记里的每一条都能对上文件里的某条划线或批注，并标了位置。
- 这本书用到的记录数等于文件里的条数减去报告过的重复条数。
- 卡片答案是用自己的话写的；笔记里没有来自用户未划线部分的内容。
- 这次复习里出现的每张卡都记了结果。

## 哪些事还得用Kindle

买书、读书、多设备同步和划线都还在 Kindle 里完成。智能体只读你交给它的划线文件，不登录你的亚马逊账号，也不打开书的正文。

## agent 需要什么能力

必需： `write`, `files`。 有了更好： -。 缺少可选能力时，按上面写的替代办法做，并且会告诉你。

## 怎么用

装好这个 Skill（[安装说明](../../README.zh-CN.md#安装)），把上面那句话说给你的 agent。也可以自己生成独立的 Skill：

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold kindle --out SKILLS_DIR --lang zh
```

完整蓝图：[`catalog/kindle.json`](../../skills/anyapp-to-personalagents/catalog/kindle.json)

## 为什么收录Kindle

- **使用情况：** 亚马逊不公布 Kindle 的用户数。唯一查到的参考是 Similarweb 对美国安卓版的使用排名：全品类第 148 位，图书与工具书类第 4 位（2026 年 12 月 12 日的快照）。 ([来源](https://www.similarweb.com/app/google/com.amazon.kindle/))
- **官方连接器：** 没有找到官方 MCP 或智能体连接器。 核对于 2026-12-15。

## 同一种循环的其他 App

[百词斩](baicizhan.zh.md) · [驾考宝典](jiakaobaodian.zh.md) · [作业帮](zuoyebang.zh.md) · [多邻国](duolingo.zh.md) · [Anki](anki.zh.md)
