<img src="../icons/jianying.svg" alt="" width="56" height="56">

# 把剪映 (Jianying)变成你的 personal agent 的一个组件

**用开源的 [AnyApp to Personal Agents](../../README.zh-CN.md)，agent 不去操作剪映，而是把它的用处重建出来：** 用你自己的素材出一版粗剪：交来视频片段，附上台词稿或一段说明，它给出剪辑表、字幕文件和标题卡；机器上有 ffmpeg 的话，再拼出一条草稿视频，剩下的精修你回剪映做。

[English](jianying.md) · [全部 30 条工作流](../../README.zh-CN.md#30-个-app30-条工作流) · [网页](https://yuzhang-zhong.github.io/AnyAPP-to-PersonalAgents/zh/apps/jianying.html) · 循环： `studio` · 蓝图： `catalog/jianying.json`

![剪映 的工作流：收材料 → 记录 → 上字幕 → 做卡片 → 剪辑 → 汇总 → 交付](../flows/jianying.zh.svg)

## 它替你做的是哪件事

把一堆拍好的素材剪成一条拿得出手的视频，不用一晚上都耗在时间线上。

## 你说什么，拿到什么

- **你说：** 周六逛集市拍了 14 段素材，每段说了什么我都记下来了。帮我出一版 60 秒的竖屏粗剪，配中文字幕，音乐我自己回剪映加。
- **你拿到：** 一份 `cutlist.csv`，从 14 段素材里用了 11 段，共 17 个镜头，合计 58 秒；一份 21 条的 `captions.srt`；3 张 PNG 标题卡；一条 `draft.mp4`。另附说明：第 4、9、12 段风噪太大没有用，配乐和转场还要回剪映做。

## 具体分哪几步

1. **收材料** (`files`) `app.py job new --input 素材...` 开一单，并给每段素材记下校验值。读一遍台词稿或说明，记下目标时长和横竖屏。原素材绝不修改、挪动或删除。
2. **记录** (`vision`) 每段素材抽几帧看一遍，写一份场记：文件名、每个可用片段的起止时间、画面里发生了什么、说了什么，以及抖动、虚焦、收音差这类毛病。
   - 没有 `vision`： 只根据台词稿或用户的说明来写场记，每一条都标明「没看过画面」，并请用户确认最要紧的三个镜头从哪里开始、到哪里结束。
3. **上字幕** 根据逐字稿写 `captions.srt`，每行最多 16 个汉字或 42 个字母，时间和说话对齐。
4. **做卡片** (`image`) 把片头标题和需要的分段标题写进 `titles.json`，每张几个字，用 `kit.py cards --in titles.json --out cards --center` 画成图片，文件名是 `cards/card-01.png` 这样往下排。用 `--width` 和 `--height` 调成和视频一样的横竖屏比例。
   - 没有 `image`： 不出图片。把每个标题的文字写进 `cutlist.csv` 里对应镜头的 `note` 一栏，用户回剪映套一个文字模板打上去就行。
5. **剪辑** 写出 `cutlist.csv`，表头是 `file,in,out,seconds,note`，按顺序每个镜头一行：素材文件、在这段素材里的入点和出点，`note` 里写为什么用它。标题卡也占一行：`file` 写图片，`seconds` 写停留几秒。最抓人的画面放在前三秒。`kit.py cut --in cutlist.csv --check --target 目标秒数` 会对照素材检查每一行，并在 `timeline` 里给出每个镜头在成片里的起止时间；`problems` 里列出的问题都要改掉。再根据台词稿写 `captions.srt`，时间照这份 `timeline` 来算，每条字幕最多两行短句，然后加上 `--captions captions.srt` 再检查一遍。
   - **你来确认**：渲染前确认剪辑表
6. **汇总** (`ffmpeg`) `kit.py cut --in cutlist.csv --out draft.mp4 --width 宽 --height 高` 会按剪辑表把每个镜头从素材里截成新文件，标题卡作为静帧停留，再按顺序拼起来，分辨率和帧率统一。横竖屏不一样的镜头会留黑边，加 `--fill` 就裁切成满屏。看一下结果里的 `seconds` 和 `planned_seconds` 是否一致。`captions.srt` 作为单独的文件放在视频旁边。
   - 没有 `ffmpeg`： 不拼视频。交付剪辑表、字幕文件和标题卡，说明这台机器没有装 ffmpeg，用户可以照着剪辑表在剪映里一行一行地剪。`kit.py cut --check` 仍然会给出时间线。
   - **退回「剪辑」**：片段超时
7. **交付** 汇报成片时长、哪些素材没用以及原因，再列出还要回剪映做的事：配乐、转场、特效、调色。`app.py job done 单号 --output cutlist.csv captions.srt ...`，再 `app.py log`，然后请用户打 1 到 5 分。

## 它只问一次的问题

- 素材在哪个文件夹？有没有台词稿？没有的话，用几句话说说每段拍了什么。
- 这条视频是做什么用的、给谁看、想剪多长？
- 竖屏还是横屏？字幕用什么语言？
- 有没有一定要留的镜头，或者一定不能出现的？

## 它怎么越用越懂你

用户调了镜头顺序、改了长短、删了某个镜头、改了某句字幕，或者给这版粗剪打了 1 到 5 分。

会调整：镜头切得多快、开头怎么起、字幕的长短和断句、标题卡用几张、写什么。

## 循环背后是什么算法

**创意多臂老虎机**。和剪映模板和广告平台的创意测试：每种风格选择都是一只「臂」是同一种方法，只是缩小到一个人。

1. 臂：蓝图记录的每个风格维度上的每个取值
2. 采样：按这个取值得到的星级做汤普森采样
3. 推荐：每个维度取最好的值，或在传进来的预设里排出最好的

学习来源：带这些标签记录的成品得到的星级，以及每次 `pick`。

## 交付前它核对什么

- 原素材没有被改动或挪走：`app.py job done` 的结果里 originals_intact 为 true。
- `kit.py cut --check --target 目标秒数 --captions captions.srt` 的结果里没有 `problems`：每一行写的都是真实存在的文件，入点和出点都在那段素材之内；总时长和目标相差不超过 10%；字幕按时间先后排列、互不重叠，每条至少停留一秒。
- 拼了草稿视频的话，视频时长和剪辑表的总数一致：`seconds` 和 `planned_seconds` 相差不超过半秒。
- 每句字幕都出自台词稿，没有替任何人编话；没有台词稿时，字幕文件里只有标明由智能体所写的标题。

## 哪些事还得用剪映

模板、特效、转场、音乐库、语音识别字幕、逐帧精修、导出和发布都留在剪映。智能体交出一版粗剪和配套文件，不打开剪映，不碰草稿文件夹，也不替你发布任何内容。

## agent 需要什么能力

必需： `write`, `files`。 有了更好： `ffmpeg`, `vision`, `image`。 缺少可选能力时，按上面写的替代办法做，并且会告诉你。

## 怎么用

装好这个 Skill（[安装说明](../../README.zh-CN.md#安装)），把上面那句话说给你的 agent。也可以自己生成独立的 Skill：

```bash
python3 skills/anyapp-to-personalagents/scripts/anyapp.py scaffold jianying --out SKILLS_DIR --lang zh
```

完整蓝图：[`catalog/jianying.json`](../../skills/anyapp-to-personalagents/catalog/jianying.json)

## 为什么收录剪映

- **使用情况：** 没有找到剪映最新的用户数字。QuestMobile 关于 2026 年上半年的一份报告提到了它，但没有给出月活。（来源：未披露）
- **官方连接器：** 没有找到剪映的官方 MCP 或智能体连接器。社区里有处理剪映、CapCut 草稿的 MCP 服务器，都不是官方的。国际版 CapCut 有一个以技能形式安装的官方 ChatGPT 插件，它自己的页面说明这不是以 CapCut MCP 的名义提供的。 核对于 2026-12-15。

## 同一种循环的其他 App

[扫描全能王](camscanner.zh.md) · [谷歌相册](google-photos.zh.md) · [谷歌翻译](google-translate.zh.md) · [Grammarly](grammarly.zh.md) · [领英](linkedin.zh.md) · [YouTube](youtube.zh.md)
