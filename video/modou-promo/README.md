# MoDou 墨斗 · Assurance Runtime · 演示动画

技术演示型动画，风格与结构沿用 `wth/内容/ousheng-promo`（欧声 · 三次穿越）同一套流水线。

- 成片时长：**203 秒（3:23）**
- 画幅：**1920 × 1080 / 30fps**
- 镜头：**11 个**，四幕（为什么 → 是什么 → 怎么用 → 定位）
- 旁白：中文 TTS（`zh-CN-YunyangNeural`，+6% 语速），带逐镜字幕
- 视频：`MoDou_演示视频_1080p.mp4`（H.264 + AAC）
- 字幕：`subtitles/zh-CN.srt`（外挂，与画面字幕一致）

## 时间轴

| 幕 | 镜 | 标题 | 起点 | 时长 |
|---|---|---|---|---|
| 一 · 为什么 | 01 | 一根墨线（开场） | 0:00 | 9.4s |
| 一 | 02 | 被评估方不能自证合格 | 0:09 | 14.9s |
| 二 · 是什么 | 03 | 评估，独立出来 | 0:24 | 14.5s |
| 二 | 04 | 评估链路总览（架构图） | 0:39 | 30.5s |
| 二 | 05 | 两条铁律（事实优先 / 判断不越权） | 1:09 | 21.9s |
| 三 · 怎么用 | 06 | 四条命令（init / doctor） | 1:31 | 16.6s |
| 三 | 07 | 核心命令 asr assess（只读 pytest → 验收证据 → PASS） | 1:48 | 24.0s |
| 三 | 08 | 四态结论 · 失败安全 | 2:12 | 22.2s |
| 三 | 09 | 工程收敛插件 asr run | 2:34 | 22.2s |
| 四 · 定位 | 10 | 三个 Runtime · 各司其职 | 2:56 | 15.7s |
| 四 | 11 | 一条可核验的墨线（收尾） | 3:12 | 11.5s |

镜头时长由旁白实测时长自动推导（`audio/narration_timing.json`），字幕与旁白逐句对齐。

## 快速开始

```bash
cd video/modou-promo
python3 tools/server.py 8788
# 浏览器打开 http://127.0.0.1:8788/
```

播放器支持：自动播放、暂停、重播、拖动时间轴、`空格` 暂停、`←/→` 前后 5 秒、`R` 重播。右下角"开启旁白"启用中文配音。

## 导出视频

```bash
node tools/render.js        # 逐帧渲染到 frames/（约 6097 帧）
bash tools/build.sh         # 合成 MP4（H.264 + AAC，响度归一化）
```

渲染需要本机 Chrome（默认 `/Applications/Google Chrome.app`，可用 `CHROME` 环境变量覆盖）与 `playwright-core`（已内置 node_modules）。

## 重新生成旁白（需要网络）

```bash
../.venv-video/bin/python tools/tts.py    # 逐句 TTS + 测时长 + 生成 timing
../.venv-video/bin/python tools/mix.py    # 拼整条 narration.wav / .mp3
../.venv-video/bin/python tools/srt.py    # 导出 SRT
```

改旁白文本请编辑 `narration.json`，然后依次重跑上面三条命令；镜头时长随旁白自动变化，但 **场景 JS 里的 `duration` 与字幕时间需按 timing 输出手工同步**。

## 文件结构

```
modou-promo/
├── index.html                 # 播放器入口
├── style.css                  # 全片视觉系统（深色技术演示风，青绿主色）
├── narration.json             # 旁白脚本（逐镜逐句）
├── js/
│   ├── main.js                # 时间轴 / 播放器 / 字幕 / 转场
│   ├── util.js                # 缓动 / 确定性随机等工具
│   └── scenes/
│       ├── index.js
│       └── scene01.js … scene11.js   # 每镜 { start, duration, captions, build, update }
├── audio/
│   ├── narration.mp3 / .wav   # 整条旁白
│   ├── narration_timing.json  # 逐句时间（镜头时长的唯一来源）
│   └── voice/                 # 逐句 TTS 源文件
├── subtitles/zh-CN.srt
├── tools/
│   ├── tts.py / mix.py / srt.py     # 旁白生产
│   ├── render.js              # playwright 逐帧截图（确定性 seek）
│   ├── build.sh               # ffmpeg 合成
│   ├── shot.js                # 抽帧视觉自检
│   └── server.py              # 本地静态服务（HTTP Range）
└── frames/                    # 渲染帧（导出后生成）
```

## 视觉系统

深色底 `#0E1116`，青绿主色 `#2DD4BF`（墨线 / 通过），紫色 `#A78BFA`（Analyzer / 偏差），
黄色 `#EAC54F`（INCONCLUSIVE / 存疑），红色 `#EF4444`（BLOCKED / 警告 / Builder 边界），
琥珀 `#F59E0B`（MOSS / 反馈）。全部对象用 HTML/CSS/SVG 程序化绘制，无外部素材。
中文使用系统 PingFang SC / Noto Sans SC，代码与数字使用等宽字体。

内容依据仓库 `README.md`：核心流程（交付物 → Verifier → Analyzer → Assessment ⇢ MOSS 反馈，
Builder 虚线交付不参与判定）、`asr assess` 只读评估、四态结论与退出码（0/1/1/2）、
收敛插件（Builder → Tester → Analyzer）与三 Runtime 定位。
