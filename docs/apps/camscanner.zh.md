# 把扫描全能王 (CamScanner)变成 personal agent 自己跑的 Skill

**用开源的 [AnyApp to Personal Agents](../../README.zh-CN.md)，agent 不去操作扫描全能王，而是把它的用处重建出来：** 把一文件夹的扫描件和拍下来的纸质材料，整理成有名字、有日期、搜得到的文件，再给一张表说明每份里有什么：谁发的、金额多少、哪个日期要紧。

[English](camscanner.md) · [全部 30 条工作流](../../README.zh-CN.md#每个-app-变成的工作流长什么样) · 循环： `studio` · 蓝图： `catalog/camscanner.json`

![扫描全能王 的工作流：收材料 → 读原文 → 归档 → 建索引 → 核对 → 交付](../flows/camscanner.zh.svg)

## 它替你做的是哪件事

把纸质的东西变成手机里干净、找得到的文件。

## 你说什么，拿到什么

- **你说：** 这是今年的 43 份扫描件，帮我归档，再告诉我还有哪些钱没交。
- **你拿到：** 43 份文件改成「2026-03-14 国家电网 电费单.pdf」这样的名字，按年份和类别放好，附一份 index.csv，以及一页列出 3 张还没交的账单和各自的截止日期。

## 具体分哪几步

1. **收材料** (`files`) `app.py job new --input 文件...` 开一单，并给每个文件记下校验值。原件绝不修改、绝不删除。
2. **读原文** (`vision`) 逐页读：自己看图，或者跑 OCR。记下文件类型、发件方、日期、金额和编号，并注明出自第几页。
   - 没有 `vision`： 如果 `kit.py caps` 显示有本地 OCR（tesseract）就用它。两样都没有时，只按文件名和日期整理，并列出还需要人看一眼的文件。
3. **归档** 按约定的名字把每份文件复制到输出文件夹，按年份和类别分组。拍成好几页的文件合成一个 PDF：`kit.py pdf --images 第1页 第2页 ... --out 文件名.pdf`，按阅读顺序给页。
4. **建索引** 写一份 `index.csv`，每份文件一行：新文件名、类型、发件方、日期、金额、编号、原文件。再用 `kit.py page` 出一页，列出哪些需要处理、什么时候到期。
5. **核对** `app.py job done 单号 --output ... --index index.csv` 会核对每个输入文件在索引的「原文件」一列里恰好出现一次、新文件名没有重复；把它列出的问题改掉后再跑一遍。随机抽三份重读，把每个字段和原页对一遍。
6. **交付** 汇报归档了多少份、哪些没读出来、最先要处理的是什么。再 `app.py log`。

## 它只问一次的问题

- 扫描件在哪个文件夹？整理好的放到哪里？
- 文件怎么命名？默认是「日期 发件方 文件类型」。
- 你最常要查的是什么：金额、截止日期、保单号，还是姓名？

## 它怎么越用越懂你

用户改了某个文件名、挪了位置，或者指出某个字段不对。

会调整：命名规则、分类列表、索引里放哪些字段。

## 交付前它核对什么

- 输入文件数等于索引行数，原件没有被改动（校验值一致）。
- 索引里的金额和日期都是从页面上读出来的，不靠猜；读不清的留空并标出来。
- 没有两份文件重名。

## 哪些事还得用扫描全能王

拍照、识别边缘、把纸拉平这些还是用扫描全能王。用它扫，扫完把这一堆交给智能体。

## agent 需要什么能力

必需： `write`, `files`。 有了更好： `vision`。 缺少可选能力时，按上面写的替代办法做，并且会告诉你。

## 怎么用

装好这个 Skill（[安装说明](../../README.zh-CN.md#怎么安装)），把上面那句话说给你的 agent。也可以自己生成独立的 Skill：

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold camscanner --out SKILLS_DIR --lang zh
```

完整蓝图：[`catalog/camscanner.json`](../../skills/anyapp-to-personalagents/catalog/camscanner.json)

## 为什么收录扫描全能王

- **使用情况：** 母公司合合信息披露 2026 年上半年主要 C 端产品月活 1.99 亿，没有单列扫描全能王。 ([来源](https://m.tech.china.com/articles/20260821/202608211946407.html))
- **官方连接器：** App 本身没有。母公司的 TextIn OCR 服务有 MCP，那是开发者工具，不是这个 App。 核对于 2026-12-15。

## 同一种循环的其他 App

[剪映](jianying.zh.md) · [谷歌相册](google-photos.zh.md) · [谷歌翻译](google-translate.zh.md) · [Grammarly](grammarly.zh.md) · [领英](linkedin.zh.md) · [YouTube](youtube.zh.md)
