# 智能组织 · MOSS × 㸸绳 × 墨斗 · 决策闭环演示动画

三个运行时**第一次同台**的形象化展现：一次关键会议形成决策，下发 㸸绳 组织执行（起方案 → PM 拍板 → AI 领活），墨斗独立验收（有偏差回流修复 / 无偏差 PASS 登记证据），验收结论写回决策——决策环第一次完整闭合。

- 成片时长：**177 秒（2:57）**
- 画幅：**1920 × 1080 / 30fps**，确定性逐帧渲染
- 镜头：**13 个**，六幕（同台 → 一个决策 → 组织执行 → 独立验收 → 回馈决策 → 闭环）
- 品牌配色：MOSS `#5BA8F5`（蓝）· 㸸绳 `#2DD4BF`（青）· 墨斗 `#A78BFA`（紫）
- 旁白：`zh-CN-YunyangNeural` +6%（配音读「偶绳」，画面显示「㸸绳」）
- 视频：`智能组织_决策闭环_1080p.mp4`

## 叙事线（D-2601 · 客户门户 2.0 重构）

| 幕 | 镜 | 内容 |
|---|---|---|
| 序 | 00 | 三 Runtime 第一次同台 |
| 一 · 一个决策 | 01 | 关键会议纪要 → ops ingest → D-2601 治理完备 |
| 一 | 02 | 决策写成契约/任务卡，上绳交 㸸绳 |
| 二 · 组织执行 | 03 | 起 design：架构/接口/里程碑，draft 等拍板 |
| 二 | 04 | 拍板门：PM 点击 agreed，方案成共识 |
| 二 | 05 | 任务卡上绳，四机 AI 各自领活，状态实时 |
| 三 · 独立验收 | 06 | 墨斗进场：asr assess 只读 + Analyzer |
| 三 | 07 | 有偏差：SEMANTIC_DRIFT → DEVIATION → 回流修复任务 |
| 四 · 复检通过 | 08 | 214/214 全绿 → 证据逐条 → PASS（独立验收给的） |
| 四 · 回馈决策 | 09 | 验收结论写回 D-2601（墨斗背书）→ MOSS 继续推进 |
| 五 · 闭环 | 10 | 决策环闭合：MOSS→㸸绳→墨斗→MOSS |
| 五 | 11 | 决策不被执行者评级，执行不被决策者美化 |
| 五 | 12 | 智能组织，有了形象 |

## 快速开始 / 导出

```bash
python3 tools/server.py 8791      # http://127.0.0.1:8791/
node tools/render.js && bash tools/build.sh   # -> 智能组织_决策闭环_1080p.mp4
```

## 重新生成旁白

```bash
/Users/siidt/Documents/siicode/asr/.venv-video/bin/python tools/tts.py   # 断点续传（已有句跳过）
/Users/siidt/Documents/siicode/asr/.venv-video/bin/python tools/mix.py
/Users/siidt/Documents/siicode/asr/.venv-video/bin/python tools/srt.py
```
