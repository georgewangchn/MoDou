# Changelog

本项目的全部显著变更记录在此。格式基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [Unreleased]

### 新增

- **万场景模拟套件 `scripts/sim10k/`**（报告 `docs/模拟报告_万场景.md`）：
  - `run.py`：10000 块语法生成的板过严格解码器与七个信号函数，与**独立编写的 oracle** 逐项比对
    ——修后 25468 个埋下信号 0 漏检 / 0 误报 / 0 崩溃。首次运行抓到 `AUTHORIZATION_GAP` R=0.757。
  - `fuzz.py`：30000 对抗输入打解码器 / 导出 adapter / 反馈导入——修前三轨共 385 处失败，修后 CLEAN。
  - `narrative_llm.py`：180 篇叙事改写文本 × 真实 LLM（崩溃 0、标题规范 158/158、明示召回 79/81、
    零编造），及决定性实验：换说法重提 **`candidate_matches` 对齐 26/26 vs 标题分去重 8/26**。
  - 固定种子，可复现。

### 修复

- **`AUTHORIZATION_GAP` 把 draft 作者当成决策受托人**（万板模拟暴露）：`_recorded_design_owners`
  此前不分 design 状态一律计入 owner。draft 没过拍板门，其作者只是提案人——只有
  agreed / decided / superseded（曾经过门）的 design owner 入记录链。
- **解码器裸异常**（万次模糊暴露，243 处）：PyYAML 把未加引号的 `2026-13-45` 当隐式日期构造抛
  裸 `ValueError`；`_parse_work_item` 的 `int()` 与列表迭代无护栏。修：`_load_yaml` 接住构造器
  异常；`_parse_work_item` 全体转换护栏，`contract` / `human_ack` / `depends_on` / `related_to` /
  `evidence` 类型违规一律 `SnapshotError`——契约是 fail-loud 的 BLOCKED，不是未分类异常。
- **导出 adapter 列表字段**（142 处崩溃 + dict 静默迭代键）：非字串标量 → `TypeError`，dict →
  静默造键。`_as_str_list` 与 MOSS `as_str_list` 同规则：假值 → `[]`，非列表真值 → `[str(v)]`。
- **`AUTHORIZATION_GAP` 按记录链判定，且不再依赖决策有无截止日**（U3 角色分离，真实板 dry-run
  （写入门 / 状态机 / 证据硬验证全过），然后 MOSS 导出 → `board-assess`（只读）→ 反馈信封 →
  `moss feedback-import` → `feedback-status`，一条命令跑通三 Runtime 回环。场景确定性命中
  真实 `git_commit`（RESOLVED）/ 悬空 `test_result` / 在做逾期 / `due_on` 晚于决策截止 /
  决策 owner≠item 问责。`LLM=1 DEEPSEEK_API_KEY=…` 开语义层（key 只经环境变量进 `$E/stage/
  opencode.json`，脚本退出即删）。维护者清单第 2 项（真实回环）由此完成，见评估文档 §14。

### 修复

- **真实板 dry-run harness** `scripts/loop_dryrun.sh`：用真实 `ousheng` 二进制按协议造一块 board
  （写入门 / 状态机 / 证据硬验证全过），然后 MOSS 导出 → `board-assess`（只读）→ 反馈信封 →
  `moss feedback-import` → `feedback-status`，一条命令跑通三 Runtime 回环。
- **`AUTHORIZATION_GAP` 按记录链判定，且不再依赖决策有无截止日**（U3 角色分离，真实板 dry-run
  首份证据）。此前是 `decision.owner != item.accountable_human` 的严格不等——决策发起人与任务
  问责人在真实组织里常合法地不是同一人（高管决策、design owner 领任务），最常见的委派形态
  会被每条 item 都标成缺口。现在记录链 = {决策 owner} ∪ {绑定到该决策的 design 的 owner}，
  design owner 是决策的登记受托人；问责人只在链外才触发，摘要列出记录链。顺带修一个顺序耦合：
  问责检查此前挂在 `if not d.deadline: return` 之下，决策没有截止日时根本不算。
  锁 `test_design_owner_counts_as_recorded_accountability_chain` /
  `test_pipeline_item_signal_honours_design_owner`。
- `DecisionRecord.to_page()` 把**实际存在**的 `deadline` / `owner` 列进 `missing_fields`——
  `known` 只从四个契约字段算，而 missing 的全集含这两个字段。案卷对评佃员说「基准缺期限」而
  实际有，会诱发错误的 `BASELINE_DEFICIENT`。真实板 dry-run 暴露；`missing_fields` 现在只报
  真正缺失的字段。

## [3.7.0] — 2026-12-27

主题：**P9 统一测试集对账**——T01–T20 覆盖矩阵入 README（覆盖 10 ·
过渡 6 · 阻塞 4），补实四项确定性能力。

### 新增（Experimental）

- **结构事实信号**（T06/T07）：`dependency_signals`（done 建于未完成或
  缺失依赖 → DEPENDENCY_VIOLATION 候选）、`deadline_signals`（逾期未完成
  → DEADLINE_BREACH 候选；done/cancelled 不判）。不依赖 activity 日志，
  与执行史信号合并进同一 `signals/<ID>` 案卷页，仍只产事实。
- **复验标签**（T14/T15）：`--reassess-of` 现按**指纹**对比前次评估，在
  `scope.reassessment` 写入 `resolved` / `still_deviated` / `new` 与
  `verdict`（RESOLVED / STILL_DEVIATED）；只标注与前次同 subject 的评估；
  前档不可得显式 `PRIOR_UNAVAILABLE`。标签是指纹差分事实，不改状态。

### 文档

- README「能力状态」新增统一测试集覆盖矩阵，口径明示「覆盖 ≠ 真实 LLM
  三轮校准」；继承审计文档 P9 收口。

## [3.6.1] — 2026-12-26

主题：**code review 修复**——独立评审 + 自审合并 13 项，全部修复并配回归
（明细见审计文档 §10）。

### 修复（行为变更）

- **写回校准门禁强制化**：`board-writeback --execute/--push` 以 quality 账本
  **当前指纹方案** PM precision ≥0.8 且 n≥20 为前置，否则 BLOCKED（exit 2）
  ——「指标不可测 → 不写回，无例外」从文档约定变为 CLI 行为；旧代标记与
  空账本同样不通过。
- **pull/push 继承操作者 git 配置**：hermetic env（屏蔽全局 gitconfig）仅
  用于只读探针；此前凭据助手被屏蔽，HTTPS push 会在纠偏项已本地提交后失败。
- **同指纹孪生纠偏项**：任一开放孪生 ⇒ OPEN（关闭的孪生不再遮住开放的，
  避免每轮重复建单）；「最新」按整数后缀排序（MD-1000 > MD-999）。
- **模糊 create 认领**：不变（指纹证明），碰撞与恢复语义维持。
- **信号事实 grounded in 板面**：自证信号的「零证据」陈述以板面
  `item.evidence` 为准，不再取自 activity 计数（日志早于证据时曾断言假事实）。
- **路径 token 抽取**：ASCII 起始 + 前导散文不吞、CJK 紧随扩展名可抽、
  `./.hidden/x.md` 保留前导点、全角括号作边界；板内解析页声明「未应用
  locator 引用的 commit」。
- **决策绑定**：`cancelled` 项不再判 DEADLINE_BREACH；非 ISO `deadline`
  置空并在 `field_warnings` 明示（绝不静默比较）；核心不再 import
  `asr.adapters.moss`（中立 `AdapterError`，adapter 名经参数注入）。
- **契约**：`assessment-c@1.0` 的 `baseline_refs[].type` 补 `decision`
  （绑定后真实档此前过不了自家 schema），新增绑定路径契约测试。
- CLI 写回 docstring 与路由表对齐（TARGET_MISS 双路由照常建单）。

## [3.6.0] — 2026-12-26

主题：**P6b / P7b / P8 收口**——真实板定位符解析、巡检绑定贯通、纠偏闭环
板权威化与审计存档。

### 新增（Experimental）

- **定位符 token 抽取解析**（P6b）：真实板证据定位符多为散文
  （`docs/x.md@9240d44`、`data.git@8f62c62..7e9a2aa（六 commit）`、
  `unittest discover 395 OK`）。三级机械解析：精确形 → 路径 token（板内
  pinned → 映射仓 HEAD，页内标注 unpinned）→ commit token（映射仓内
  核验，页内声明「commit 已核验、文档正文未取」）。纯文本结果串保持
  诚实 UNRESOLVED（「self-declared claim, not verified evidence」）。真实板
  可机械核验证据 171→263/871。
- **`board-watch --bindings/--moss-export`**（P7b）：每周期重读导出对账。
- **板权威纠偏状态**（P8）：`corrections_from_snapshot` 从板面派生
  OPEN / CLOSED / SUPERSEDED（`detected_by: modou` + `modou-assessment://`
  指针证据；同 subject+code 仅最新开放项为 OPEN，其余 SUPERSEDED——声明式
  启发式）；`CorrectionsLedger.reconcile` 写回前折入板态——账本丢失或第二
  实例也不会重复建单。
- **`CorrectionSink` 协议**（P8）：写路径下沉 `asr/adapters/ousheng/sink.py`，
  核心 `assurance/feedback.py` 不再含任何 MCP 工具名（继承审计 R8 闭环）。
- **审计存档**（P8/D8）：案卷 sidecar `<ASM>.dossier.md`（+ sha256）、
  prompt 哈希、token 计数、LLM 原文、协议版本、解析状态入
  `scope.audit`；模型标识经 opencode 后端不可观测则记 null（绝不猜）。
- **`asr assessment-show --fingerprint`**：把板上 `modou-assessment://`
  指针解析为可读的 expected/actual/recommendation/证据引用——T10
  「板上只放指针」不变，执行者与 PM 有了详情的去处（继承审计 R5 正解）。

### 行为变更（模式 C）

- **模糊 create 以指纹认领，不以 id 认领**：create 失败且项已存在时，只有
  `get_evidence` 证明既有项携带**同一指纹**才按半成功恢复；否则视为 id
  碰撞（账本丢失后重新编号等），记 PENDING、绝不改指、留人处理。
- 写回去重集合 = 账本 OPEN ∪ 板面 OPEN（板为权威，统一方案 §3.1）。

### 文档

- 继承审计文档：P6b/P7b/P8 标完成并列余项；§9 实测追加解析率数据。
- 联测清单 B7：指针解析命令与板面派生状态说明。

## [3.5.0] — 2026-12-25

主题：**P6 余项 + P5 收口 + P7 决策绑定**（按继承审计 review 顺序 1→2→3
落地）。设计依据见
[docs/MODOU_继承审计与P5-P9开发计划.md](./docs/MODOU_继承审计与P5-P9开发计划.md)。

### 新增（Experimental）

- **确定性执行史信号**（`asr/assurance/checks.py`，P6）：自证完成
  （done-by-self 且证据全为 manual_check 纯自声明或零证据）、秒级自证
  （阈值冻结 300s）、born-agreed（frontmatter 声称拍板而 activity 无
  `design_decided`）。三条均只产 `signals/` 案卷页事实供评佃员引用裁决，
  **绝不自动成为 finding**；刻意收窄：自署但可验证的证据
  （git_commit/test_result）是健康常态，不打信号。负样本入校准集
  （T-A/T-H/T-K 必须静默）。
- **校准集 v2 按真实板分布重建**：activity 日志 + `design_decided` 溯源
  + 合成代码仓经工作树 `repos.yaml` 接线；新增 T-H（真 sha RESOLVED→
  CLEAN）/T-I（幽灵 sha）/T-J（120 秒自证）/T-K（test 席位交接→CLEAN）；
  注入 8 例 + 正常 3 例。
- **repo 相对路径证据解析**（P6）：路径形 locator 板内未命中时经 item
  映射代码仓 HEAD 二次解析，页面显式标注 unpinned；自由文本 ID 保持诚实
  UNRESOLVED。**解析率指标**：dossier.meta / assessment.scope / report /
  CLI 四层带分母输出（真实板 plumbing 27/80，34%）。
- **P7 决策绑定**：`DecisionAdapter` 协议 + `moss` adapter 消费
  **`moss-export@1` 文件导出**（不读 MOSS SQLite，统一方案 §3.1「不共享
  内部数据库」）；派生版本只哈希承诺字段（status/progress 流转绝不伪装
  新版本）并恒标 `version_source: derived`；绑定注册表
  `.modou/decisions.yaml`（`--bindings`）+ `--moss-export` 对账；决策页
  与确定性信号（版本漂移/期限违约/期限冲突/问责不一致）；`baseline_refs`
  决策层置顶（D3 优先级）。契约交付文档《MODOU 最小决策契约 v1》。
- **`modou/feedback@1.1`**：三完成态显式分离（`execution_completed`
  标注为执行方声明 / `deliverable_accepted` / `decision_outcome`）+
  `correlation_id`/`causation_id`（DEP §7.3 命名）+ `scope_limits`（采纳
  政策的诚实分母）+ `decision` 绑定块；schema 发布
  `schemas/modou/feedback-1.1.schema.json`。

### 行为变更（模式 C）

- **全局 `--decision-ref` 多 subject 直接 BLOCKED**：一个锚点盖整板是
  类别错误；逐 subject 绑定走 `--bindings` 注册表。单 subject 运行不受
  影响。
- **逾期 `doing`/`blocked`（due_on 已过）入 T1 采样池**（此前 T2 永不进
  默认巡检——继承审计 R2）。
- 模式 A Assessment JSON 补 `schema_version`（`modou/assessment@1.0`）
  与 `kind: "project"`（此前模式 C 有契约而模式 A 裸 dict）。

### 契约

- `schemas/modou/`：`assessment-c-1.0` / `assessment-a-1.0` /
  `feedback-1.1` 三份 JSON Schema（closed world 防漂移）；契约测试用自携
  最小结构校验器（不引新依赖），双形态 Assessment 与信封全部过检。

### 文档

- 《MODOU 最小决策契约 v1》：MOSS 侧最小字段集（P0：id/title/owner/
  deadline；P1：version/acceptance_criteria）、`moss-export@1` 文件形态、
  版本分代规则、三条不涉内部改造的请求。
- 继承审计文档：P5 收口（simlab `/tmp` 已被系统清理，验收口径如实改为
  仓内回归）、P6 余项完成、P7 增量完成并标注剩余（P6b/P7b）。
- 联测清单 Draft 2 增补 E6（MOSS 决策导出）与派生版本采纳政策。

## [3.4.0] — 2026-12-25

主题：**P5.1 hotfix + P6 增量一**——review 五项修正 + 执行史继承与
`git_commit` 证据解析。设计依据与真实板实测见
[docs/MODOU_继承审计与P5-P9开发计划.md](./docs/MODOU_继承审计与P5-P9开发计划.md)。

### 修复（行为变更，模式 C）

- **账本按指纹方案分代**：QualityLedger 条目带 `fingerprint_scheme`
  （`content-v1`），precision 与 fp 黑名单只认当前代——3.3.0 前的 21 条
  PM 标记（19 tp / 2 fp）自动失效，校准裁决诚实退回 SHADOW，直至 PM 按
  新指纹重标（指标不可测→不写回）。此前黑名单失配意味着已标 fp 的
  finding 可能被重新写回。
- **指纹声明摘要剔除 CAS 令牌与责任字段**：`revision`（每次更新都递增，
  含 report_progress/assign）与 assignee/priority 等不再参与摘要——无关
  编辑不再轮换指纹；摘要 = 声明字段（标题/描述/状态/期限/契约/依赖）。
- **写回预检修正与补强**：脏判定收窄到写门真实影响面（tracked 修改 +
  `.ousheng/` 下 untracked；根目录 untracked 如 macOS `.DS_Store` 不再
  误拒真实克隆）；`--execute` 一律要求 attached branch；`--push` 追加
  `assert_synced_clone`（本地领先 origin 即拒——绝不以 MoDou 名义发布
  他人未推送提交；无 origin 引用即 fail-loud）。
- **路由表**：`TARGET_MISS` 双路由——信封 outcome 信号照送 MOSS，同时
  恢复执行写回资格（缺端到端证据是执行方可补的缺口；此前被排除后无任何
  去处）。写回排除集收窄为 `BASELINE_DEFICIENT`/`SPEC_INCOMPLETE`。
- **审计链**：finding.subject 盖章 item revision；未知 subject 的 rev 回退
  显式记入 `scope.fingerprint_fallback_subjects`（不再静默）。

### 新增（Experimental）

- **执行史继承（P6 增量一）**：adapter 快照读 `.ousheng/activity/<月>/<actor>.jsonl`
  （容错解析，丢弃计数落 context 页）→ `asr/assurance/history.py` 确定性
  派生 `done_by`/`done_by_self`/`evidence_authors`/`self_evidence_ratio`/
  `lead_time_seconds`/`design_decided_by_tool` → 案卷 `history/<ID>` 与
  `history/design/<topic>` 页。真实板 2259 事件零丢弃；「born-agreed 手写
  落地」类判断从 LLM 猜测变为事实（model-config-ownership 的 PMMARK 判定
  被其 design_decided 活动时间戳推翻）。
- **`git_commit` 证据解析**：自动读板上工作树 `.ousheng/repos.yaml`
  （OuSheng 自身的 system→repo 映射约定）+ `--repo-map` 覆盖
  （`board-assess`/`board-watch`）；SHA 定位符在映射仓内做存在性核验，
  作者/日期/主题落证据页，来源记 context 页。真实板 135/135 全 RESOLVED
  （此前全部 UNRESOLVED，见联测清单 A4 关闭）。

### 文档

- 《MODOU 继承审计与 P5-P9 开发计划》按 review 修订：D2 改文件导出契约
  （不读 MOSS SQLite，违统一方案 §3.1）、派生版本只哈希承诺字段、绑定
  注册表 provenance/对账/过期规则、P6 余项细节（合成代码仓 fixture、合法
  快完成负样本、`doing/blocked` 分级拍板）、P5 余项与 simlab 收编；新增
  §9 真实板实测记录。
- 《MODOU × OuSheng 联测配合清单》Draft 2：A2 降级（代码级核验兼容）、
  A4 自解关闭、B3/B4 关闭或降级、B6 账本分代提醒、新增 C2 写回发布与
  预检（push 责任方确认）、MOSS 节改 E 并记录 TARGET_MISS 双路由；修复
  Draft 1 的重复 D 节编号。

## [3.3.0] — 2026-12-25

主题：**P5 契约对齐**——继承审计落档 + 写回/指纹四项修正。设计依据与
上游代码核验见 [docs/MODOU_继承审计与P5-P9开发计划.md](./docs/MODOU_继承审计与P5-P9开发计划.md)。

### 修复（行为变更，模式 C）

- **指纹内容寻址**：finding 指纹的 baseline/evidence 版本由「整板
  commit sha」改为 subject 自身声明/证据的内容摘要。旧行为下，板上任何
  无关提交都会轮换全部指纹——巡检把持续偏差当新发、写回幂等门永不匹配
  （活跃板每周期重复建纠偏项）、趋势「复发/解决」口径全为噪音。
  **旧档指纹与新算法不兼容：去重账本一次性重置，复跑评估即重新盖章。**
- **写回排除决策层 finding**：`BASELINE_DEFICIENT` / `SPEC_INCOMPLETE` /
  `TARGET_MISS` 不再成为板上执行纠偏项——它们的去处是 MOSS 反馈通道，
  「基准含混」变成 agent 的 bug 工单正是该避免的空转；CLI 显式列出被
  路由的决策层条目，不静默丢弃。
- **真实板 project.yaml 兼容**：OuSheng v0.3 嵌套形态
  （`schema_version: 1` + `project: {id, …}`）此前读出 `id=None`，报告的
  board 名退化为目录名；现平铺/嵌套两形态皆解析（真实板 tide-datax
  242 项只读复验通过）。

### 新增（Experimental）

- **`board-writeback --push`**：`--execute` 全部创建成功后
  `pull --rebase → push` 发布纠偏项到 board 远端（OuSheng MCP 只本地
  commit、不 push，发布是 MoDou 的步骤，集成方案 §3.3/§3.4）；失败
  fail-loud——条目已本地存在，绝不重建。默认关闭。
- **干净克隆预检**：`--execute` 前校验可写克隆工作树干净——OuSheng 写门
  单次 commit 会卷走 `.ousheng/` 下全部未提交改动，脏克隆拒绝执行
  （exit 2），且不打开 MCP 通道。

### 文档

- 新增《MODOU 继承审计与 P5–P9 开发计划》：MOSS/OuSheng/真实板三方代码
  核验、R1–R14 实证发现、D1–D9 设计要点、P5–P9 路线；联测清单
  A2/A4/B3/B4/C1 据实更新（A2 降级为真服务端复验、A4 可经板上
  `.ousheng/repos.yaml` 自解、B3 格式确认兼容、B4/C1 降级）。

## [3.2.0] — 2026-11-21

主题：**MoDou → MOSS 决策反馈通道**（三 Runtime 统一体系的第三条集成边）。

### 新增（Experimental）

- **`modou/feedback@1` 反馈信封**（`asr/assurance/decision_feedback.py`）：
  拉取式文件契约——MoDou 只落盘、从不推送，MOSS 按自己的节奏拉取并挂回决策
  版本；与 cruise 退出码、PM last-run.json 同姿态（非席位、无常驻、非阻塞）。
  三条反馈流：
  ① 决策结果（status + 验收证据计数）；② 规格质量（仅
  `BASELINE_DEFICIENT`/`SPEC_INCOMPLETE`/`TARGET_MISS` 路由给决策层——
  执行层 findings 保持 MCP 写回通道，不进决策通道）；③ 置信度（PM 抽检
  precision 与校准状态，无账本时如实为 null，绝不猜值）。
- **`decision_ref` 决策锚点贯穿**：spec YAML 可带 `decision_ref`（MOSS 自有
  格式，MoDou 透传不解释）→ Assessment → 反馈信封；`reassessment_of` 链保留
  （MOSS 原地更新决策结果，不新开）。
- **CLI**：`asr assess --decision-ref/--feedback-dir`、`board-assess` 同、
  `board-watch --feedback-dir`（每周期顺带产出）、独立子命令 `feedback-export`
  （对存档 Assessment JSON 追溯生成信封——MOSS 接入期不必重跑评估）。
- 模式 A Assessment 增加 `assessment_id` 与 `decision_ref` 字段（新增字段，
  向后兼容）。

### 修复

- **验收基准不完整时不得 PASS**（反馈通道联调演示发现）：spec 缺 goal 等
  `SPEC_INCOMPLETE` 场景下，测试全绿+验收有证据曾判 PASS——证据建立在
  残缺基准上，现降为 INCONCLUSIVE（该信号同时是 MOSS 规格质量反馈流的
  主载荷）。含回归测试。

## [3.1.0] — 2026-11-21

主题：三 Runtime 统一体系的**高内聚低耦合**落地（设计基线 §1 硬约束一、§3.1
内聚判据）。全部新能力标 **Experimental**。

### 新增（Experimental）

- **防腐层结构化**：中立 board 数据模型上移至 `asr/assurance/board_model.py`
  （核心零组织运行时词汇）；`asr/adapters/base.py` 定义 `OrganizationAdapter`
  协议与注册表——**第二个组织运行时接入 = 注册一个新 adapter，核心零改动**
  （设计文档承诺从约定变为结构保证）。OuSheng adapter 照常工作，旧 import
  路径保持兼容（re-export）。
- **公共 API 面 v1**（`modou/public-api@1`）：`import asr` 即可用
  `assess` / `run_verification` / `Assessment` / 四态常量；`run`（收敛插件）
  刻意不再导出——它会改写项目，保持 CLI-only。
- **Verifier Plugin SDK**：确定性验证器插件协议（`asr/plugins.py`），显式
  启用（`asr assess --enable-verifier <name>`），第三方经 `modou.verifiers`
  entry-point 组发现；插件异常降级为 `VERIFIER_ERROR` finding，永不崩溃评估、
  永不促成 PASS。内置示例 `compile_check`（生产代码 ast 语法门，HIGH 级
  finding）。
- 通用只读 git 工具中立化（`asr/git_read.py`），核心不再借用 adapter 私有函数。

### 依据

设计基线 §10 不做清单排除"六对象 DEP 与事件机制"——本轮以 adapter 协议 +
公共 API + 插件 SDK 落地跨系统集成，而非引入 DEP。

## [3.0.0] — 2026-11-20

首个打标签的公开版本（此前无 release）。品牌名 MoDou（墨斗），技术标识
`asr-runtime` / `asr` / `asr/` 保留不变。

### 新增

- `asr assess` 独立评估引擎：Verifier（只读 pytest）+ Analyzer（语义偏差分析）
  + 验收证据登记，四态结论 `PASS` / `DEVIATION` / `INCONCLUSIVE` / `BLOCKED`，
  退出码契约 0/1/2。
- 模式 C（绳上保证，Experimental）：`board-assess` / `board-calibrate` /
  `board-writeback` / `board-watch` / `board-trend` / `board-mark`——对 OuSheng
  board 的只读影子偏差分析、注入校准、经官方 MCP 的授权写回与定时巡检。
- 软件工程收敛插件（保留能力）：Builder → Tester → Analyzer，RepairMode 状态机、
  增量测试、自适应 patch 限幅、Formal Guards、振荡检测、事件溯源回放。
- 本版本同步引入的开源产品化基础设施：LICENSE（MIT）、CHANGELOG、
  ruff + mypy 质量门禁、GitHub Actions CI（Python 3.11–3.13 × Linux/macOS）、
  PyPI 发布流水线。

### 安全（行为变更，升级必读）

- `asr init` 不再把 `.env` 中的 `FEASIBILITY_LLM_API_KEY` 明文写入
  `asr_config.yaml`（一律写 `empty` 占位）；`asr doctor` 对配置文件中的明文
  密钥给出告警。真实密钥只应存在于 `.env`（已 gitignore）或 opencode 配置中。
- opencode 子进程默认不再追加 `--auto`：权限决策回到各项目 `opencode.json`
  白名单（`asr init` 生成的模板已收紧 deny 列表）。需要旧行为时显式设置
  `ASR_OPENCODE_AUTO=1`。
- `ASR_OPENCODE_TIMEOUT` 真正生效（此前从未被使用，opencode 挂起会永久阻塞
  整个运行时），默认值从 24400s 收紧为 1800s；超时会终止子进程并抛出明确错误。
- 解耦模式（`--decoupled`）AgentRunner 的轮询异常不再静默吞掉，记入日志。
- board 快照 / 巡检 / 校准的 git 子进程不再硬编码 Homebrew 风格 `PATH`，
  改为继承当前环境并做最小化隔离（屏蔽全局 gitconfig 与交互提示），
  nix/conda/非标准 git 位置与 Linux 发行版环境可正常工作。

### 修复

- `board-assess` 未指定 `--workdir` 时的临时 staging 目录现在会被清理
  （此前每次运行泄漏一个 `modou-assess-*` 目录）。
- Tester 沙箱内 `pip install -r requirements.txt`（LLM 生成的依赖清单）失败
  不再静默，记录警告日志。
- 收敛控制器在未注入 logger 时（测试/库内嵌场景）调用日志不再潜在崩溃
  （`_log` 空值保护）。
- `Event` 基类补齐 `payload` 字段声明，与全部子类及消费方的多态访问一致。
- 类型与 lint 基线清零：ruff（209→0）与 mypy（74→0）全绿，其中顺带修复
  振荡检测中 `list[str]`/`list[float]` 变量复用、回归回滚对空快照的访问等
  真实缺陷。
- 模拟测试（12 场景 × 84 轮，确定性链路）发现并修复三处：
  ① Analyzer 显式开启但降级时曾伪造 `PASS`（现降为 `INCONCLUSIVE`，
  `analyzer_mode` 如实标 `degraded`）；② `board-assess --as-of HEAD` 落档
  符号名而非 sha（现解析固定，快照可追溯）；③ `board-writeback` 对
  report 格式 JSON 曾 KeyError 崩溃（现可读拒绝并指引正确输入）。
- README 徽章与事实对齐：版本 3.0.0、测试数 346（此前为过期的 2.0 / 259）；
  删除与 `pyproject.toml` 重复且混入测试依赖的根目录 `requirements.txt`。
