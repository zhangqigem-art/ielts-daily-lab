# IELTS 每日一篇 · 精读精听实验室

一天一篇原创学术短文 → 按雅思真题的题路出题 → 合成三轨英音 MP3 → 自动生成**可直接离线使用的学习页**与**可打印的英汉对照 PDF**。

目标不是刷题量，而是让同一篇文章在四条线上同时被你吃透：**阅读题型手感 · 学术词汇 · 听力辨音 · 口语复述**。

```
lesson.md ─┬─► make_audio.py ─► audio/*.mp3        三轨：正常速 / 慢速 / 词块
           ├─► build_page.py ─► study.html        学习页：播放器 + 倒计时 + 答案模式
           └─► make_pdf.py   ─► *.docx / *.pdf    5 页英汉对照，可打印
translation.md ─────────────┘                    只写中文，英文从 lesson.md 取
```

> **当前进度**：Day 01–27 已交付（每天 5–6 页 PDF、三轨音频、学习页齐备）。Day 28–30 按第三节课程表逐日生成。

---

## 一、这是什么

每天产出三样东西，对应三个使用场景：

| 产物 | 用途 | 为什么是它 |
|---|---|---|
| `study.html` | 主学习页，双击用浏览器打开，**完全离线** | 把音频、题目、答案、词块、倒计时放在同一屏，不用在文件夹之间跳 |
| `lesson_bilingual.pdf` | A4 五页，英汉逐段对照 | 精读和回译需要纸笔；PDF 能打印、能批注、不打断注意力 |
| `audio/*.mp3` | 三轨英音 | 同一篇内容的三种速度/切分，覆盖「做题—跟读—背诵」三种听法 |

核心取舍只有一条：**听力素材和阅读素材是同一篇**。读过的内容再听，练的是「已知意义的语音解码」，比听陌生材料涨得快；而做题时先听不读，练的是「未知信息的抓取」。两个方向都要，所以一篇做出三轨。

## 二、快速开始

### 依赖

| 组件 | 版本 / 位置 | 用途 |
|---|---|---|
| Python | 3.13（`C:\Users\tc\anaconda3\python.exe`） | 跑三个脚本 |
| python-docx · PyMuPDF | 随 anaconda 自带 | 生成 docx；渲染 PDF 逐页做质检 |
| edge-tts 7.4.2 + aiohttp | **已随仓库放在 `tools/pylib`** | 微软神经语音合成（英音 `en-GB-RyanNeural`） |
| ffmpeg | `C:\Program Files\ffmpeg\bin\ffmpeg.exe` | 拼接、重编码、加静默 |
| Microsoft Word | 2016 及以上（Word COM） | `make_pdf.py` 用它导出 PDF |
| Node.js | 仅调试时用 | `node --check` 校验页面里的 JS |

`tools/pylib` 是手工放进去的依赖目录，跑音频前必须把它加进 `PYTHONPATH`，否则 `import edge_tts` 会失败。

### 三条命令（改动任意一天的内容后重跑）

```powershell
$p = "D:\笔记\02_学习与课程\IELTS\ielts-daily-lab"
$env:PYTHONPATH = "$p\tools\pylib"

python "$p\tools\make_audio.py" "$p\day03\lesson.md" --outdir "$p\day03\audio"
python "$p\tools\make_dict.py"  "$p\day03\lesson.md" --out "$p\day03\dict.json"   # 离线词典（可选，但划词查词要靠它）
python "$p\tools\build_page.py" "$p\day03\lesson.md"
python "$p\tools\make_pdf.py"   "$p\day03\lesson.md"
```

跑完打开 `day03\study.html` 即可开始。三个脚本都只吃命令行参数，不含任何硬编码路径，换目录、换天都不需要改代码。

## 三、课程表（阶段一：30 天）

**30 天只是一个阶段，不是上限。** `dayNN` 目录可以一直往后加，三个脚本都按目录名去找音频与译文，不关心总天数；课程表只是为了让前 30 天不偏科，往后照着自己的弱项继续排即可。

每 5 天一个小主题块，题型每天轮换，保证前 30 天把学术类阅读主要题型各练到 4–6 次。

| 天 | 主题 | 主打题型 | 进度 |
|---|---|---|---|
| 01 | 夜车复兴（交通与气候） | 段落标题匹配 / T-F-NG / 摘要填空 / 单选 | ✅ |
| 02 | 城市热岛与屋顶绿化 | 段落信息匹配 / 句子填空 / 单选 | ✅ |
| 03 | 睡眠如何巩固记忆 | T-F-NG / 表格填空 / 摘要填空 | ✅ |
| 04 | 蜜蜂消失与授粉经济 | 段落标题匹配 / 匹配特征 / 单选 | ✅ |
| 05 | 深海采矿的账本 | Y-N-NG / 摘要填空（选词）/ 多选多答 | ✅ |
| 06 | 语言消亡与复兴（如威尔士语） | 段落信息匹配 / 句子结尾匹配 / T-F-NG | ✅ |
| 07 | 塑料回收的真相 | 段落标题匹配 / 流程图填空 / 单选 | ✅ |
| 08 | 远程办公与生产力 | T-F-NG / 摘要填空 / 匹配特征 | ✅ |
| 09 | 抗生素耐药性 | Y-N-NG / 表格填空 / 单选 | ✅ |
| 10 | 城市空气污染与治理 | 段落标题匹配 / T-F-NG / 摘要填空 / 单选 | ✅ |
| 11 | 一杯咖啡的产业链 | 段落标题匹配 / 句子填空 / 匹配特征 | ✅ |
| 12 | 共享单车为何退场 | T-F-NG / 流程图填空 / 单选 | ✅ |
| 13 | 森林碳汇能不能算清 | Y-N-NG / 摘要填空（选词）/ 段落信息匹配 | ✅ |
| 14 | 注意力经济 | 段落标题匹配 / T-F-NG / 句子结尾匹配 | ✅ |
| 15 | 模块化建筑 | 表格填空 / 匹配特征 / 摘要填空 | ✅ |
| 16 | 冷链物流与疫苗 | 流程图填空 / T-F-NG / 单选 | ✅ |
| 17 | 噪音污染与健康 | 段落信息匹配 / Y-N-NG / 摘要填空 | ✅ |
| 18 | 潮汐能 | 段落标题匹配 / 句子填空 / 多选多答 | ✅ |
| 19 | 博物馆的数字化 | T-F-NG / 匹配特征 / 单选 | ✅ |
| 20 | 肠道微生物组 | 摘要填空 / 表格填空 / Y-N-NG | ✅ |
| 21 | 城市农业 | 段落标题匹配 / 段落信息匹配 / 句子结尾匹配 | ✅ |
| 22 | 自动驾驶的电车难题 | Y-N-NG / 摘要填空 / 多选多答 | ✅ |
| 23 | 水危机与滴灌技术 | 流程图填空 / T-F-NG / 单选 | ✅ |
| 24 | 电子垃圾的去向 | 段落信息匹配 / 句子填空 / 匹配特征 | ✅ |
| 25 | 太空碎片 | 段落标题匹配 / 摘要填空 / T-F-NG | ✅ |
| 26 | 假新闻与记忆 | Y-N-NG / 匹配特征 / 单选 | ✅ |
| 27 | 合成生物学 | 摘要填空（选词）/ 表格填空 / 段落信息匹配 | ✅ |
| 28 | 老龄化与护理机器人 | T-F-NG / 句子结尾匹配 / 多选多答 | |
| 29 | 体育科技与公平 | 段落标题匹配 / Y-N-NG / 摘要填空 | |
| 30 | 全真模拟（40 题 60 分钟） | 三种 Passage 全套混合 | |

主题可以替换成你的弱项领域，但**题材熟悉度别超过一半** —— 考场遇到陌生题材才不会慌。

### 已完成的日子

| 天 | 文章 | 词数 | listen | slow | vocab | PDF |
|---|---|---|---|---|---|---|
| 01 | The Night Train Returns | 584 | 3:44 | 4:23 | 1:27 | 5 页 |
| 02 | Rooftops Against the Heat | 655 | 4:01 | 4:43 | 1:30 | 5 页 |
| 03 | What Sleep Does to Memory | 659 | 4:06 | 4:49 | 1:31 | 5 页 |
| 04 | Who Pollinates the Almond Bloom | 659 | 4:15 | 4:59 | 1:28 | 5 页 |
| 05 | The Ledger of the Deep Sea | 687 | 4:12 | 4:56 | 1:27 | 6 页 |
| 06 | When a Language Goes Quiet | 679 | 4:13 | 4:56 | 1:44 | 6 页 |
| 07 | What Actually Happens to Your Recycling | 634 | 3:50 | 4:30 | 1:42 | 6 页 |
| 08 | Why Working from Home Was Not the Easy Option | 638 | 3:48 | 4:27 | 1:32 | 6 页 |
| 09 | Why the Drugs Stopped Working | 678 | 4:07 | 4:50 | 1:30 | 6 页 |
| 10 | How a City Learns to Breathe | 670 | 3:53 | 4:34 | 1:29 | 6 页 |
| 11 | Who Gets Paid for Your Coffee | 654 | 3:51 | 4:32 | 1:29 | 5 页 |
| 12 | Why the Bikes Went Away | 648 | 3:45 | 4:24 | 1:27 | 5 页 |
| 13 | Can a Forest's Carbon Be Counted? | 658 | 3:52 | 4:32 | 1:27 | 6 页 |
| 14 | Who Is Selling Your Attention? | 632 | 3:48 | 4:28 | 1:28 | 5 页 |
| 15 | The Building That Came in a Box | 636 | 3:56 | 4:37 | 1:27 | 5 页 |
| 16 | The Unbroken Cold Chain | 680 | 3:59 | 4:41 | 1:25 | 5 页 |
| 17 | The Noise We Stop Hearing | 665 | 4:05 | 4:47 | 1:27 | 5 页 |
| 18 | The Tide on a Timetable | 660 | 4:00 | 4:42 | 1:24 | 5 页 |
| 19 | The Museum Without Walls | 637 | 4:01 | 4:43 | 1:27 | 5 页 |
| 20 | The Garden Inside | 631 | 4:17 | 5:02 | 1:29 | 5 页 |
| 21 | The Farm That Fits the City | 620 | 4:04 | 4:47 | 1:28 | 5 页 |
| 22 | The Car and the Trolley | 643 | 4:06 | 4:49 | 1:28 | 6 页 |
| 23 | The Drop That Does More | 640 | 3:55 | 4:36 | 1:25 | 5 页 |
| 24 | Where the Old Phones Go | 656 | 4:10 | 4:54 | 1:27 | 5 页 |
| 25 | The Junkyard Above Us | 624 | 3:54 | 4:35 | 1:24 | 5 页 |
| 26 | The Memory of a Lie | 639 | 3:58 | 4:40 | 1:26 | 5 页 |
| 27 | Life, Edited | 675 | 4:25 | 5:11 | 1:27 | 6 页 |

### 30 天之后怎么接着排

到 Day 30 时你手上会有一条可复用的产线，而不是一叠资料。之后有三种自然的走法：

| 走法 | 怎么做 | 适合 |
|---|---|---|
| 同难度续更 | 照第三列继续换题材，`day31`、`day32`… 一天一天加 | 还没考、想保持每天一小时的输入 |
| 升难度 | 词数提到 750–900，题量 13–14 题不变但时间压到 18 分钟；把 Passage 1 的题路换成 Passage 3（多选多答、匹配特征、句子结尾匹配） | 目标 7+，需要练长文与抽象论证 |
| 换线 | `writing/`、`speaking/` 各开一条，共用同一套 `tools/` 与写作素材库 | 四项要一起提，或写作单独立项 |

另外两条规律值得保留下来：**每 10 天插一个模考日**（40 题 60 分钟，三篇连做，用旧文章重排也行），以及**第 1、3、7 天回听旧音频**——这两件事决定了“练过”能不能变成“考得出”。



| 步骤 | 做什么 | 用时 | 用什么 |
|---|---|---|---|
| 1 限时做题 | 先不看原文，只听 `listen` 边听边做题 | 20 min | `*_listen.mp3` + 顶栏倒计时 |
| 2 对答案 | 点右下角「显示答案 ✓」或按 `A`，露出答案、定位句、同义替换 | 10 min | study.html |
| 3 精读 | 逐段读，每段一句话写主旨；生词先猜后查 | 20 min | study.html 正文 |
| 4 影子跟读 | 播 `slow`，落后 1–2 个词跟着念，每段 2 遍 | 15 min | `*_slow.mp3` |
| 5 词块背诵 | 播 `vocab`，每个词块后有跟读空档 | 10 min | `*_vocab.mp3` |
| 6 回译 + 输出 | 看中文默写英文（页面每段的抄写框），再口头复述 2–3 段 | 10 min | 答案模式的抄写框 |
| 7 复现 | 第 1、3、7 天回听当天的 `listen`，不看文本 | 5 min | 旧日期音频 |

**做题的小规矩**：13 题 ≈ 18 分钟（真题 40 题 60 分钟，平均 1.5 分钟/题）；答案先写纸上再录入；错题只记三类原因 —— **没定位到 / 定位到但读错 / 看懂了但词填错形式（单复数、词性、字数）**，第三类最容易白丢分。

## 五、目录结构

目录名 `ielts-daily-lab`（2026-12-03 由 `ielts-30d` 改名而来，因为计划不再限定 30 天）。三个脚本都只吃命令行参数、按 `dayNN` 目录名找素材，**改名或移动目录都不会破坏任何东西**，只需同步 README 里的路径与 09:00 定时任务里的绝对路径。

```
ielts-daily-lab/
├─ README.md
├─ .gitignore
├─ day01/
│  ├─ lesson.md               文章 + 题目 + 答案 + 词块 + 句型（唯一内容源）
│  ├─ translation.md          中文标题 + 逐段译文 + 每段导读
│  ├─ dict.json               离线词典（当天正文全部单词，内嵌进 study.html）
│  ├─ study.html              学习页（离线可用）
│  ├─ lesson_bilingual.pdf    5 页英汉对照（交付物）
│  ├─ lesson_bilingual.docx   同上，可编辑
│  ├─ audio/
│  │  ├─ day01_listen.mp3
│  │  ├─ day01_slow.mp3
│  │  └─ day01_vocab.mp3
│  └─ _pages/                 质检用逐页 PNG（可删，已 gitignore）
├─ day02/  day03/             同上
└─ tools/
   ├─ make_audio.py           lesson.md → 三轨 MP3
   ├─ make_dict.py            lesson.md → dict.json（离线词典）
   ├─ build_page.py           lesson.md (+ translation.md) → study.html
   ├─ make_pdf.py             lesson.md + translation.md → docx + PDF
   └─ pylib/                  vendored edge-tts / aiohttp
```

## 六、四个脚本

| 脚本 | 输入 | 输出 | 关键点 |
|---|---|---|---|
| `make_audio.py` | `lesson.md` | 三个 MP3 | 只朗读 `<!-- article-start/end -->` 与 `<!-- vocab-start/end -->` 之间的内容；`listen` 语速 −4%、`slow` −18%、词块 −10%；段间静默 0.7 s（慢速 1.0 s）；词块轨为「词 +0.9 s 空档 + 例句 +2.4 s 空档」，方便跟读 |
| `make_dict.py` | `lesson.md` | `dict.json` | 用有道 `jsonapi` 逐词查（中文释义 + 音标 + 柯林斯英文释义 + 双语例句），被 `build_page.py` 内嵌进页面；增量写入、已有词自动跳过；**须走系统代理**（脚本自己从注册表读端口） |
| `build_page.py` | `lesson.md`、`translation.md`、`dict.json` | `study.html` | 单文件（CSS/JS 内联）、运行时不发任何网络请求；分钟数从「限时 20 分钟」这行解析 |
| `make_pdf.py` | `lesson.md`、`translation.md` | `.docx` + `.pdf` | python-docx 排版 + Word COM 导出；译文只从 `translation.md` 取，英文只从 `lesson.md` 取，两边永不串版 |

## 七、`study.html` 的交互

- **三轨播放器**（吸顶）：正常速 / 慢速 / 词块，各自独立播放，切换不打断已播放进度。
- **倒计时**（右上，快捷键 `T`）：点「开始」计时，「暂停 / 继续」来回切，「重置」回 20:00；剩 5 分钟转琥珀色，归零变红并响三声提示；中途刷新接着走（存 localStorage，每天独立）。
- **答案模式**（右下角按钮，快捷键 `A`）：展开答案、定位句、同义替换表，同时在**原文每段下面**补上 ①中文译文 ②该段导读 ③「抄写 / 默写这一段」折叠框。
- **抄写框**：打字内容自动存本地（每天每段独立），「清空」只清当段；在输入框里打字时 `A` / `T` 不会误触。
- **划词查词**：在正文里划选（或双击）任意单词，选区旁弹出小卡：音标、中文释义、一条例句。点「✓ 记住它」或按 `Enter`，这个词在全文所有位置被高亮标黄，并收进右侧生词本。
- **生词本**（右侧抽屉，快捷键 `D`）：每个词一张卡，有音标、原形（如 `understood → understand`）、全部释义、柯林斯英文释义、例句、**它在你今天这篇文章里的原句**（带高亮）。卡片上有「定位原文」（跳到文中并闪一下）和「移除」。
- **导出**：面板底部「导出今日生词 (CSV)」，可在 Excel / Anki 里继续用。
- **离线**：词典数据在 `dict.json`，由 `make_dict.py` 预先生成并内嵌进 `study.html`，页面本身不发任何请求——断网、换电脑、直接发给别人都能查。
- **打印**（Ctrl+P）：自动展开中文、隐藏播放器与抄写框。

## 八、PDF 版式（5 页 A4）

1. 封面 + 用法说明 + A、B 段对照
2. C、D 段对照
3. D 段续 + E 段对照
4. 核心词块 12 个（表头加粗、行不跨页断开）
5. 可迁移句型 5 条 + 今日操作清单（□ 可打勾）

排版约定：英文 Georgia，中文微软雅黑；英文段左侧砖红竖线，译文灰底块 + 首行缩进；页脚右对齐「Day NN · 页码」。译文与原文**逐段对照**，每段后跟一句导读，说明该段在全文中的作用 —— 这条导读是回译时最好的提示。

排版用了三处工程约束，改版式时别拆掉：

- 表格「表头 + 数据行」用 `keep_with_next` 串成一条链，整表放不下时整体挪页，避免只剩表头或半空页。
- 译文段与它的导读绑定（`keep_next`），防止导读孤零零落到下一页顶部。
- 每节标题都带 `keep_with_next`，避免「标题在页底、正文在下一页」的孤立标题。

## 九、输入文件的格式约定

`lesson.md`：

- `<!-- article-start -->` … `<!-- article-end -->` 包住正文（**只有这段**会被朗读成 `listen`）
- `<!-- vocab-start -->` … `<!-- vocab-end -->` 包住词块表（朗读成 `vocab`）
- `<!-- answers-start -->` 之后的内容在网页里默认隐藏
- 题目区用三级标题分题型；答案区用表格逐题给「答案 / 定位 / 同义替换」
- 正文里写一句「限时 20 分钟」，倒计时初始值就从这里取

`translation.md`：

- 首行 `> 中文标题：…`
- 每段 `### A` … `### E`，段内 `**导读**：…` 与 `**译文**：…`
- **英文不要再抄一遍** —— PDF 和网页都从 `lesson.md` 取，避免两边版本漂移

## 十、环境与踩过的坑

| 现象 | 原因 | 处理 |
|---|---|---|
| `pip install edge-tts` 报 `PermissionError: [Errno 13]` | 目标目录带 `Everyone: Deny DeleteSubdirectoriesAndFiles` ACE | 手工下载 wheel 解压到 `tools/pylib`，用 `PYTHONPATH` 指过去 |
| `ClientConnectorError: Cannot connect to host speech.platform.bing.com` | DNS 先返回 IPv6，本机无 IPv6 路由，aiohttp 不回退 | `make_audio.py` 顶部 monkeypatch `socket.getaddrinfo` 只返回 `AF_INET`，并加重试 |
| `tempfile.mkdtemp` 建的目录写不进去 | 0700 目录 + 该机 ACL 策略 | 改用 `os.makedirs(".build_<uuid>")`，跑完手动删 |
| ffmpeg concat 报 `non monotonically increasing dts` | `-c copy` 拼接时间戳不连续 | 重编码：`libmp3lame -b:a 64k -ar 24000 -ac 1` |
| 用 PowerShell 改中文文件后 `SyntaxError` / 乱码 | `Get-Content -Raw` 再 `Set-Content` 写回，把 UTF-8 按 GBK 往返毁掉 | 中文文本只用编辑器/写入工具改，不用 shell 重定向 |
| headless Edge 截图 0 字节或 crashpad 报拒绝访问 | 默认临时目录不可写 | 加 `--user-data-dir=D:\…` 指定可写盘，必要时重试一次 |
| Word COM 退出报 `AttributeError('Word.Application.Quit')` | 文档对象已释放 | `Quit` 包 `try/except` |

## 十一、扩展、限制与免责

- **加第 31 天之后**：在课程表里加一行，然后按第四节三条命令生成；`dayNN` 目录名就是天号，脚本按目录名找音频与译文。
- **换主题 / 换难度**：只改 `lesson.md` 的正文与题目；词汇难度靠词块表与句型区控制，不必改脚本。
- **想要更多口音**：`make_audio.py` 顶部 `VOICE = "en-GB-RyanNeural"` 改成 `en-US-…` / `en-AU-…` 即可，三轨会一起换。
- **写作线**：这套材料提供可迁移句型和论证语料，但 Task 2 需要单独的结构训练，建议单开一条线（每周 2 篇大作文）。
- **限制**：文章是按雅思学术文风写的原创教学文本，文中数字、机构、年份为训练定位与同义替换而构造，**不构成事实来源**，对外引用前请自行核实；本项目与 IELTS 官方、Cambridge 无任何关联。
- **同步**：抄写框、勾选进度、计时状态都存在浏览器 localStorage，属本机数据，换设备不同步。

## 十二、版本管理

仓库约 16 MB，其中音频占九成。`.gitignore` 已忽略 `_pages/`、`.build_*/`、`__pycache__/` 这些可重生成的中间产物；音频与 PDF 作为交付物保留入库。`.gitattributes` 把文本统一成 LF，避免 Windows 上整库 CRLF 噪音。

远程：`https://github.com/zhangqigem-art/ielts-daily-lab`（分支 `main`）。仓库最初叫 `-`（一个减号，不可搜索），2026-12-03 改了名；GitHub 会保留旧地址重定向，但本地仍要执行一次 set-url：

```powershell
cd D:\笔记\02_学习与课程\IELTS\ielts-daily-lab
git remote set-url origin https://github.com/zhangqigem-art/ielts-daily-lab.git
git push -u origin main
```

日常提交（每生成一天就一条，历史按天可读）：

**网络**：这台机器访问 GitHub 走本地代理 `127.0.0.1:52562`（系统代理是开着的，但 git 不读系统代理，直连会 `Recv failure: Connection was reset`）。已经写进仓库级配置：

```powershell
git config http.proxy  http://127.0.0.1:52562
git config https.proxy http://127.0.0.1:52562
```

代理端口每次启动客户端都可能变，报 `Failed to connect to github.com port 443` 时先 `curl.exe -x http://127.0.0.1:52562 https://github.com` 验证端口，再改上面两行。

```powershell
git add day03; git commit -m "Day 03: What Sleep Does to Memory（睡眠与记忆）"
git push
```

如果以后嫌音频太大，可以把 `**/audio/*.mp3` 加入 `.gitignore` —— 它们完全由 `lesson.md` + `make_audio.py` 确定性重建，代价是克隆后要自己跑一遍合成（约 1–2 分钟/天）。
