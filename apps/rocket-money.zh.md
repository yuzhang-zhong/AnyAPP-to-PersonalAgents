<img src="../icons/rocket-money.svg" alt="" width="56" height="56">

# 把Rocket Money变成你的 personal agent 的一个组件

**用开源的 [AnyApp to Personal Agents](../../README.zh-CN.md)，agent 不去操作Rocket Money，而是把它的用处重建出来：** 读你自己导出的银行或信用卡 CSV，找出所有周期性扣款，列出每项订阅的下次扣款日和一年要花多少，每月再写一份对照目标的支出回顾。

[English](rocket-money.md) · [全部 30 条工作流](../../README.zh-CN.md#30-个-app30-条工作流) · [网页](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/zh/apps/rocket-money.html) · 循环： `ledger` · 蓝图： `catalog/rocket-money.json`

![Rocket Money 的工作流：记录 → 找固定支出 → 回顾 → 写稿 → 退订指引 → 交付](../flows/rocket-money.zh.svg)

## 它替你做的是哪件事

弄清楚每个月钱花到哪儿去了，别再为早就忘了的东西付钱。

## 你说什么，拿到什么

- **你说：** 这是我 Chase 信用卡最近六个月的 CSV。我都订了些什么？哪些该停掉？
- **你拿到：** 一张表列出 14 项周期性扣款，一年合计 2316 美元，下次扣款日做成了日历事件；其中三项从八月起就没再用过，已标出来，并各附一封取消信草稿。

## 具体分哪几步

1. **记录** (`files`) 先看 CSV 的表头和前几行，然后运行 `app.py import 文件.csv --unit USD --skip "转账相关的词" --dry-run`（表头认不出来时，用 `--at-column`、`--value-column`、`--kind-column`、`--note-column` 指明是哪一列；支出记成负数时加 `--negate`）。确认 `skipped` 里的都是自己账户之间的转账，再去掉 `--dry-run` 正式跑一遍。已经记过的行会自动跳过，读不出来的行都列在 `unreadable` 里。
2. **找固定支出** `app.py recurring --out subscriptions.csv` 找出同一商家、间隔稳定、金额相近的扣款，列出金额、周期、预计下次扣款日、一年的花费、有没有涨价、该扣没扣的。每一行都回到对应的记录里核对一遍再用；扣款不到三次的新订阅或年费它看不出来，要自己在记录里找，手动补进文件并说明是哪几项。
3. **回顾** `app.py plan` 提示该做回顾时，用 `app.py review --period month` 取出各类别合计、和上月相比的变化，以及目标完成情况。
   - **退回「找固定支出」**：有商户没归类
4. **写稿** 只根据这些数字写回顾：三处变化、按年花费排序的订阅表、一件值得做的事。用 `kit.py page` 出成页面，用 `kit.py ics` 把下次扣款日做成日历事件。
5. **退订指引** (`web`) 用户想停掉的订阅，逐个查清商家接受哪种取消方式，起草取消信或列出步骤。什么都不要发出去。
   - 没有 `web`： 起草一封写明扣款日期和金额的普通取消信，并说明没能核实该商家的具体取消步骤。
   - **每次先问你**：退订由你来做，我只写步骤
   - **有时才做**：用户标了要退订的订阅
6. **交付** 发出回顾和草稿，说明哪些行没能归类，再 `app.py log`，然后请用户打 1 到 5 分。

## 它只问一次的问题

- 你打算导出哪几个账户的流水？能导成 CSV 吗？
- 你想盯哪几类支出？有没有哪一类要设每月上限？
- 哪些订阅你已经确定要留着？

## 它怎么越用越懂你

用户改正某笔的类别、把某项订阅标成保留或取消，或者给回顾打分。

会调整：每个商家归到哪一类、各类的每月上限、哪些订阅会被点出来、回顾写多长。

## 循环背后是什么算法

**异常和趋势检测**。和银行和记账 App 的异常扣款提醒与消费洞察是同一种方法，只是缩小到一个人。

1. 基线：每个类别、每个商户的中位数和 MAD
2. 打分：稳健 z = 0.6745 (x − 中位数) / MAD；固定金额变了算价格变动
3. 标记：|z| ≥ 3.5（Iglewicz 和 Hoaglin 的阈值）
4. 趋势：本周和此前各周的指数加权平均相比

学习来源：每记一笔，基线都会跟着变。

## 交付前它核对什么

- 记进账本的金额合计，等于读到的 CSV 行合计减去已列明跳过的行。
- 表里每一项订阅都有至少两笔扣款记录作依据，并写明日期。
- 回顾里的每个数字都来自 `app.py review` 或订阅表，没有估算的。
- 没有发出、取消或支付任何东西；草稿都标明是草稿。

## 哪些事还得用Rocket Money

绑定银行账户、实时余额、代为砍价、代你取消订阅，这些都留在 Rocket Money。智能体不会要你的银行登录信息，也不会动你的钱，只读你导出的文件。

## agent 需要什么能力

必需： `write`, `files`。 有了更好： `web`。 缺少可选能力时，按上面写的替代办法做，并且会告诉你。

## 怎么用

装好这个 Skill（[安装说明](../../README.zh-CN.md#安装)），把上面那句话说给你的 agent。也可以自己生成独立的 Skill：

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold rocket-money --out SKILLS_DIR --lang zh
```

完整蓝图：[`catalog/rocket-money.json`](../../skills/anyapp-to-personalagents/catalog/rocket-money.json)

## 为什么收录Rocket Money

- **使用情况：** 会员超过 1000 万，累计为会员省下 25 亿美元以上（公司官网「关于」页，未注明日期，2026 年 12 月读取）。 ([来源](https://rocketmoney.com/about))
- **官方连接器：** 没有找到官方 MCP 或智能体连接器。公司提到 App 里有自带的助手，那是 App 的一部分，不是连接器。 核对于 2026-12-15。

## 同一种循环的其他 App

[Keep](keep.zh.md) · [Goodreads](goodreads.zh.md)
