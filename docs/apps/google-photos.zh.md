<img src="../icons/google-photos.svg" alt="" width="56" height="56">

# 把谷歌相册 (Google Photos)变成你的 personal agent 的一个组件

**用开源的 [AnyApp to Personal Agents](../../README.zh-CN.md)，agent 不去操作谷歌相册，而是把它的用处重建出来：** 把一趟旅行的照片文件夹整理成一本挑好的相册：选出最好的 30 张并配上说明，按天排成一页，再剪一段回顾短片，原片一张不动。

[English](google-photos.md) · [全部 30 条工作流](../../README.zh-CN.md#30-个-app30-条工作流) · [网页](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/zh/apps/google-photos.html) · 循环： `studio` · 蓝图： `catalog/google-photos.json`

![谷歌相册 的工作流：收材料 → 挑选 → 配字幕 → 出页面 → 出视频 → 交付](../flows/google-photos.zh.svg)

## 它替你做的是哪件事

把没人翻的相机胶卷，变成拿得出手给人看的东西。

## 你说什么，拿到什么

- **你说：** 这是十月去里斯本拍的 412 张照片，帮我做一本给爸妈看的相册，再剪一段一分钟的视频。
- **你拿到：** 一页相册，6 天共 30 张照片，每张配一句说明；一段 75 秒的 recap.mp4；并提醒第 4 天只有下雨时拍的几张。412 张原片都没动过。

## 具体分哪几步

1. **收材料** (`files`) `app.py job new --input 照片...` 开一单，并给每张照片记下校验值。`kit.py photos --images 照片... --out photos.json` 按拍摄时间排好、按天分组，并标出比其他照片糊得多的（`soft`）和跟前面某张几乎一样的（`like`）。
2. **挑选** (`vision`) 每张照片都看一遍，`photos.json` 里的标记只当提示，取舍要自己看了再定。去掉糊的、闭眼的和几乎一样的，每天留下最好的几张，总数不超过设定的张数，并确认必须出现的人和时刻都在。
   - 没有 `vision`： 只按时间来挑：连拍的只留一张，每天均匀取几张。把选中的文件名列给用户，请用户先换上自己最喜欢的，再往下做。
   - **你来确认**：就用这些照片吗？
3. **配字幕** 给选中的每张照片写一句简短说明：在哪里、有谁、值得记住的一个细节。只写照片里看得到的，或用户告诉过你的。
4. **出页面** 把选中的照片复制到相册文件夹，在里面写一份 `album.md`：每天一个 `## ` 标题，下面每张照片一行 `![说明](photo.jpg)`，按顺序排。`kit.py page --in album.md --out album.html` 生成相册页，结果里的 `missing_images` 必须是空的。用户想要一个能直接发出去的文件时，加上 `--embed-images`。
   - **退回「挑选」**：想要的照片被删了
5. **出视频** (`ffmpeg`) `kit.py video --images 选中的照片... --out recap.mp4 --seconds 2.5` 按顺序把选中的照片做成回顾短片。
   - 没有 `ffmpeg`： 不做短片，说明这台机器没装 ffmpeg，只交付相册页。
6. **交付** 说明从多少张里选了多少张、哪几天照片偏少。`app.py job done 单号 --output ...`，再 `app.py log`，然后请用户打 1 到 5 分。
   - **每次先问你**：你点头才分享

## 它只问一次的问题

- 照片在哪个文件夹？相册做好放到哪里？
- 这本相册给谁看：自己、家人，还是一起去的朋友？
- 哪些人、哪些时刻一定要有？
- 要不要回顾短片？要的话多长？

## 它怎么越用越懂你

用户换进或换出照片、改写某句说明，或者给相册打 1 到 5 分。

会调整：什么样的照片算好：人、风景还是吃的、一本相册放多少张、说明的长短和语气。

## 循环背后是什么算法

**创意多臂老虎机**。和剪映模板和广告平台的创意测试：每种风格选择都是一只「臂」是同一种方法，只是缩小到一个人。

1. 臂：蓝图记录的每个风格维度上的每个取值
2. 采样：按这个取值得到的星级做汤普森采样
3. 推荐：每个维度取最好的值，或在传进来的预设里排出最好的

学习来源：带这些标签记录的成品得到的星级，以及每次 `pick`。

## 交付前它核对什么

- 原片没有被改动或挪走：`app.py job done` 的结果里 originals_intact 为 true。
- 每句说明里的人名和地名，要么用户确认过，要么照片里一眼看得出来。
- 旅行中拍了照的每一天，相册里至少有一张。
- 相册页断网也能打开，上面每张图都能显示：`kit.py page` 的结果里 `missing_images` 是空的。

## 哪些事还得用谷歌相册

备份、在全部照片里搜索、按人脸分组、共享相册，这些还是用 Google 相册。它负责把所有照片存好，智能体负责把其中一个文件夹做成成品。

## agent 需要什么能力

必需： `write`, `files`。 有了更好： `vision`, `ffmpeg`。 缺少可选能力时，按上面写的替代办法做，并且会告诉你。

## 怎么用

装好这个 Skill（[安装说明](../../README.zh-CN.md#安装)），把上面那句话说给你的 agent。也可以自己生成独立的 Skill：

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold google-photos --out SKILLS_DIR --lang zh
```

完整蓝图：[`catalog/google-photos.json`](../../skills/anyapp-to-personalagents/catalog/google-photos.json)

## 为什么收录谷歌相册

- **使用情况：** 每月有超过 15 亿人使用 Google 相册，里面存了 9 万亿多张照片和视频（Google 官方，2025 年 5 月 28 日；之后没有找到更新的官方数字）。 ([来源](https://blog.google/products/photos/google-photos-10-years-tips-tricks/))
- **官方连接器：** 没有找到官方 MCP 或智能体连接器。Google 自己的 MCP 服务器列表（2026-12-11 更新）里没有相册。 核对于 2026-12-15。

## 同一种循环的其他 App

[扫描全能王](camscanner.zh.md) · [剪映](jianying.zh.md) · [谷歌翻译](google-translate.zh.md) · [Grammarly](grammarly.zh.md) · [领英](linkedin.zh.md) · [YouTube](youtube.zh.md)
