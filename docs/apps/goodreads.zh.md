<img src="../icons/goodreads.svg" alt="" width="56" height="56">

# 把Goodreads变成你的 personal agent 的一个组件

**用开源的 [AnyApp to Personal Agents](../../README.zh-CN.md)，agent 不去操作Goodreads，而是把它的用处重建出来：** 替你记阅读日志：书从你导出的 Goodreads 书库文件里来，或者读完一本时你说一句；每个月它写一份回顾，读了几本、多少页、哪些打了高分以及为什么，再挑出接下来的三本并各给一个理由；每年还做一页「年度阅读」。

[English](goodreads.md) · [全部 30 条工作流](../../README.zh-CN.md#30-个-app30-条工作流) · [网页](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/zh/apps/goodreads.html) · 循环： `ledger` · 蓝图： `catalog/goodreads.json`

![Goodreads 的工作流：记录 → 记一笔 → 回顾 → 写稿 → 下一步 → 交付](../flows/goodreads.zh.svg)

## 它替你做的是哪件事

清楚自己读了什么、读出了什么、接下来读哪本。

## 你说什么，拿到什么

- **你说：** 这是我的 Goodreads 导出文件。帮我记阅读日志：说说我十一月读得怎么样，接下来该读什么。
- **你拿到：** 一个 reading-review.html：最近 30 天读了 3 本、1040 页，目标是 2 本，前 30 天是 2 本；其中两本打了 5 星，理由都是你自己写的那句「工作里用得上」；再从你的「想读」书架里挑出三本，各附一个理由。到了一月，还会收到一页「年度阅读」。

## 具体分哪几步

1. **记录** (`files`) 先读 CSV 的表头，再逐行读：书名、作者、用户的评分、页数、读完日期、书架和书评。留下「已读」书架上有读完日期的书，「想读」书架先放一边，留给 `next` 那一步用。
   - 没有 `files`： 请用户把读完的书列出来：书名、作者、读完日期、1 到 5 星的评分，再加一句为什么。
2. **记一笔** 每本读完但还没进账本的书（`app.py export` 能看到已有记录），按读完那天的日期记几条：`app.py add --kind book --value 1 --at 日期 --note "书名 | 作者"`，`app.py add --kind pages --value 320 --unit pages --at 日期 --note "书名"`，打过分的再加一条 `app.py add --kind rating --value 5 --at 日期 --note "书名：理由"`。没有读完日期的书列出来请用户补，不要自己猜。
   - **有时才做**：来了新的导出文件或刚读完一本
3. **回顾** `app.py plan` 会说明月回顾是否到期。到期就运行 `app.py review --period month`，得到这个自然月的本数和页数（月初第一周运行时是上一整个月）、平均评分、和上个月相比的变化以及目标完成情况。`--period year` 给出今年到目前为止的数字。
4. **写稿** 只根据这些数字写回顾：读了几本、多少页，每本 4 星和 5 星的书配上用户自己说的理由，再写这些高分书有什么共同点。做「年度阅读」时，从 `app.py export` 里把全年的记录加总，再列出最厚的一本、评分最高的五本和读得最多的那个月。
   - **退回「回顾」**：数字和记录对不上
5. **下一步** (`web`) 挑出接下来的三本书，优先从「想读」书架里选，每本给一个理由，并且要和用户打过高分的某本书挂上钩。核对每本的书名、作者和页数，确认它不在已读记录里。
   - 没有 `web`： 只从「想读」书架和你确定存在的书里选，并说明书目信息没有联网核对。
   - **你来确认**：从下一本书的候选里挑
6. **交付** `kit.py page --in review.md --out reading-review.html` 出成页面，接下来的三本书做成勾选清单。发出时用一句话概括这个月，`app.py log` 记录，再请用户给这三本的推荐打 1 到 5 分。

## 它只问一次的问题

- 你能导出书库（My Books，Import and export，Export Library）把 CSV 交给我吗？还是每读完一本告诉我一声？
- 每个月想读几本？没有目标也可以。
- 你给一本书打 4 星或 5 星，通常是因为什么：观点、文笔，还是故事？
- 接下来已经想读哪些书？

## 它怎么越用越懂你

用户给每期推荐打的 1 到 5 分、三本里实际接着读了哪本，以及读完后给它打了几星。

会调整：推荐偏向哪些类型和作者、推荐的书有多厚、回顾里数字和感想各占多少、每月的目标。

## 循环背后是什么算法

**异常和趋势检测**。和银行和记账 App 的异常扣款提醒与消费洞察是同一种方法，只是缩小到一个人。

1. 基线：每个类别、每个商户的中位数和 MAD
2. 打分：稳健 z = 0.6745 (x − 中位数) / MAD；固定金额变了算价格变动
3. 标记：|z| ≥ 3.5（Iglewicz 和 Hoaglin 的阈值）
4. 趋势：本周和此前各周的指数加权平均相比

学习来源：每记一笔，基线都会跟着变。

## 交付前它核对什么

- 回顾里的每个数字都来自 `app.py review` 或 `app.py export` 里的记录，没有估算。
- 每本读完的书在账本里恰好出现一次，日期来自文件或用户本人。
- 每个高分理由都是用户自己的，出自用户写的书评或者说过的话。
- 推荐的三本书都真实存在、不在已读记录里，理由里点出了用户打过高分的某本书。
- 没有替用户在 Goodreads 上发书评、打分或改书架。

## 哪些事还得用Goodreads

好友动态、社区的书评和评分、小组、年度阅读挑战和图书数据库都留在 Goodreads。智能体只根据你的导出文件记一本私人日志，不替你登录、发书评或改书架。

## agent 需要什么能力

必需： `write`。 有了更好： `files`, `web`。 缺少可选能力时，按上面写的替代办法做，并且会告诉你。

## 怎么用

装好这个 Skill（[安装说明](../../README.zh-CN.md#安装)），把上面那句话说给你的 agent。也可以自己生成独立的 Skill：

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold goodreads --out SKILLS_DIR --lang zh
```

完整蓝图：[`catalog/goodreads.json`](../../skills/anyapp-to-personalagents/catalog/goodreads.json)

## 为什么收录Goodreads

- **使用情况：** 截至 2023 年 9 月会员超过 1.5 亿（维基百科引用的数字）；没有找到更新的官方数据。 ([来源](https://www.wikiwand.com/en/articles/GoodReads))
- **官方连接器：** 没有找到官方 MCP 或智能体连接器。Goodreads 从 2020 年 12 月起不再发放公开 API 密钥，个人数据要靠导出书库 CSV 才拿得出来。 核对于 2026-12-15。

## 同一种循环的其他 App

[Keep](keep.zh.md) · [Rocket Money](rocket-money.zh.md)
