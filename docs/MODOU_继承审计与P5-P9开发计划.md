# MODOU 继承审计与 P5–P9 开发计划

**版本：Draft 1（2026-12-25）**
**定位：《三 Runtime 统一体系最终方案》Final 1.0 与《MODOU × OuSheng 偏差分析集成方案》Final 1.0 的续篇——不推翻既有基线，只修正"MoDou 从上游继承什么、怎么继承"的实施偏差，并给出下一阶段计划。**
**状态：能力断言按 Implemented / Experimental / Planned 标注；上游能力以代码核验为准，不以文档自述为准。**

审计方法：三方对读——① 目标方案（`opc/bisai/晋级赛/三Runtime统一体系最终方案.md` Final 1.0）；② 上游真实代码（MOSS `opc/src/moss` @3882943 v0.2.0、OuSheng `wth` @528bd464 cli 0.3.7）；③ MoDou 现状（本仓 @3.2.0）+ 真实板只读探针（`tide/project_datax` @e056987c，242 项）。所有"实证"条目均可在指名文件复现。

---

## 1. 结论

- **对 OuSheng：读侧合理，写侧半成品，校准失真。** 快照解析与真实板 242 项全兼容；MCP 写回工具名/参数与 `wth/cmd/mcp` 兼容（子集）；但纠偏详情下发、push、路由各有一缺口，校准集依赖生产板零使用的字段。
- **对 MOSS：继承为空。** 上游无可继承之物：MOSS 代码无决策版本、无验收标准字段、无导出、无反馈接收（`opc/src` 对 feedback/assessment/modou/DEP 全部 0 命中）；决策 ID 是 `YYWWnn` 序号（如 `260601`），无 `MOSS-DEC-…@vN`；`update_decision` 原地覆盖，SQLite 全量重写无历史。MoDou 的 `decision_ref` 无人产出、`modou/feedback@1` 信封无人消费。
- **三 Runtime 闭环今天不成立。** MOSS→OuSheng 无导出；OuSheng 对 MOSS/MoDou 零感知（`wth` 全仓 modou/MOSS/Assurance 0 命中，WorkItem 无 decision 字段）；MoDou 实质是 OuSheng 板上的独立保证工具 + 一个写给空目录的决策反馈通道。

据此定调：**继承必须"从权威源的真实形态出发，经 adapter，带显式来源标注"；不再对着想象中的 schema 校准。**

---

## 2. 继承矩阵

| 继承面 | 目标方案 | 上游真实（代码核验） | MoDou @3.2.0 现状 | 判定 |
|---|---|---|---|---|
| 职责边界 | §2/§3.1 独立评估、建议、复验；不接管决策/组织 | — | 只读、写回仅官方 MCP、PM 分诊=授权、非席位、显式 `actor` 贯穿 | ✅ 合理 |
| 四态 + 三完成态分离 | §3.2、§6.8（+WAIVED） | — | 四态 ✅；反馈信封只带 1/3 完成态（deliverable_accepted） | ⚠️ 部分 |
| 板读取 | Execution Contract + Evidence | WorkItem `schema_version=2` 严格解码（未知顶层键拒绝，`internal/model/codec.go:13`）；真实板 242 项全兼容 | 字段解析正确；`progress`/`env`/`superseded_by`/`doc`/`activity` 不读 | ⚠️ |
| 证据 | §5.5 evidence_id/完整性/可信级 | Evidence 6 字段，无 id 无 hash；仅 `git_commit` 在 add 时服务端校验，映射靠 `.ousheng/repos.yaml`（machine-local，未跟踪） | 位置索引寻址；真实板 `manual_check` 38% + `git_commit` 15% 全 UNRESOLVED（PMMARK [10]） | ❌ |
| 决策基准 | §4.3 Decision Contract 16 字段 + §4.5 版本化 | MOSS 11/16 字段缺失、无版本、无导出；`update_decision` 原地覆盖 | design.md 摘要当唯一基准；全局 opaque `--decision-ref` 盖整板所有 subject | ❌ |
| 写回 | §6.9 Recommend→Authorize→Execute | `create_work_item` 强制 backlog/rev1、**无 description 参数**；MCP 单次 commit 且**不 push**；会卷走 `.ousheng/` 下未提交手改 | 工具名/参数兼容 ✅；详情构造后从未发送、不 push、决策层 finding 漏入执行通道 | ⚠️ |
| 对象链 DEP | §7.3/§7.4 id 链 + 事件 | MOSS/OuSheng 均无 DEP 概念 | 自持 `modou/assessment@1.0`、`feedback@1`；无 correlation/causation id | ⚠️ |
| converge 对账 | — | 首行 `CONVERGED/IN_PROGRESS/BLOCKED`；`- `/`! ` 行（`cmd/ousheng/main.go:289-323`） | `xcheck.py` 解析兼容 | ✅ |
| cruise 退出码 | — | `cruise-loop.sh:191` 对非零退出仅记日志、继续下一轮 | 契约成立；1/2 区分对 cruise 无重试意义（联测 C1 可降级） | ✅ |
| 身份 | §3.4 一个 agent actor | `type: human|agent`，agent 必填 `responsible_human`；解析链显式 actor > `ousheng.json` > `.ousheng/me` | 每次调用显式传 `actor=modou` ✅（保持该不变量） | ✅ |

---

## 3. 不合理之处（R1–R14，均实证）

**R1（P0）指纹取整板 sha，幂等门失效。** `pipeline.py::_stamp_fingerprints` 以板 commit 作 baseline 版本，且 `subject.revision` 从未填充（`assessor.py:112` 只产出 `work_item`）。探针实证：板上加一条无关 notice 提交后，同 item、同证据、同声明 → 全部指纹变化 → 周期 2 全记"new"、写回去重失效（OPEN 同指纹不匹配，重复建单）、趋势"复发/解决"口径全废。违基线 §6.2(4) 幂等门定义。

**R2（P0）校准对着生产不用的字段。** OuSheng schema 合法含 `contract`/`due_on`/`human_ack`/`related_to`，但真实板 242 项出现 **0 次**；校准集 T-E（DEADLINE_BREACH，靠 `due_on`）、T-G（AUTHORIZATION_GAP，靠 `contract.breaking`+`human_ack`）、接缝页全靠它们。另：分级把 `doing/blocked` 归 T2（`grading.py:56`），校准靠 `items=` 显式绕过分级 → 逾期项在 `board-watch` 默认路径永不进评估。"CALIBRATED" 只证明合成集 100%×3 轮，未证明生产分布。

**R3（P0）执行史零继承，确定性事实交 LLM 猜。** `.ousheng/activity/<月>/<actor>.jsonl`（`{ts,actor,action,work_item,detail}`）完全不读。真实板：执行者自己置 `done` 220/246（data 106/mlake 62/ui 44/lhcp 8）；892 条 evidence_added、866 条 status_changed；8 个 agreed design 中 4 个无 `design_decided` 记录。PMMARK 曾判 model-config-ownership「born-agreed 手写落地」，但其 activity 时间戳与 `decided_at` 精确到微秒一致 → 疑似误报；确定性检查可消除此类误报。

**R4（P0）决策锚点继承为空且粒度错。** 上游 MOSS 无版本/验收字段（见 §1）；MoDou 一个全局 `--decision-ref` 盖整板所有 subject（`pipeline.py:187`）；无 MOSS adapter（`adapters/` 只有 `OrganizationAdapter`）；基准层级与优先级未定义——design.md（OuSheng 执行侧产物）被当唯一基准，决策层缺位无标注。

**R5（P1）写回三缺口。**
- 详情丢失：`create_work_item` 无 description 参数（`cmd/mcp/v03.go:172-185`），`Correction.description`（expected/actual/recommendation）构造后从未发送；板上纠偏项只剩一行标题 + 不可解引用的 `modou-assessment://` 指针（存档在 MoDou 本机）→ 纠偏执行者看不到要求什么。
- 不 push：OuSheng MCP 只本地 commit；基线 §3.3「硬门全过 → git push」未实现 → 纠偏项到不了远端，闭环只在本地成立。
- 路由不对称：决策层 finding（BASELINE_DEFICIENT/SPEC_INCOMPLETE/TARGET_MISS）进了反馈信封，却未被 `plan_writeback` 排除（`feedback.py:56-84` 无码过滤）→「design 含混」会变成板上 bug 工单——正是信封设计想避免的空转。
- 边缘：账本丢失时 `MD-9xx` 撞旧项，`ErrExists` 被当「半成功恢复」认领（`feedback.py:179-186`），新指纹指针可能挂到旧纠偏项。

**R6（P1）基准只取摘要。** design.md 是 1–4KB 摘要，`doc:` 指向 17–33KB 正文（frontmatter 合法字段，`internal/model/design.go:30-51`），MoDou 不跟随 → 义务抽取建立在摘要上。`superseded` 设计静默跳过、`superseded_by` 不读 → 旧 finding 不会转 SUPERSEDED。

**R7（P1）证据解析死路，映射就在板上。** OuSheng 自身用 `.ousheng/repos.yaml`（system→本地仓路径）校验 `git_commit` 证据；MoDou 不读 → 联测 A4 其实可自解（读取工作树 repos.yaml + 本地覆盖配置）。

**R8（P1）结构性。**
- 双 Assessment/Finding 模型：模式 A JSON 无 `schema_version`，severity 大小写不一，`INCONCLUSIVE` 被当 finding 码。
- 偏差码只是集合（`compose.py:14`），基线 §7.2「每码必须带定义/适用基准/证据要求/默认严重度/是否可自动建单/复验条件」未落。
- 纠偏三态（OPEN→SUPERSEDED/CLOSED）只有 docstring，无迁移代码；本地账本当 OPEN 权威，违 §3.1「OuSheng 是任务状态权威」。
- 写路径把 `create_work_item`/`add_evidence`/`get_work_item` 硬编码在核心 `assurance/feedback.py` → 防腐层写侧漏。
- 案卷、LLM 原文、模型标识、prompt 哈希均不存档 → 基线 §6.4「可审计可归因、可重放」落不了地。
- 统一方案「DEP 先行」（阶段 1）被跳过且无兼容层 → 三份双边契约（退出码/MCP/信封）各自造词。

**R9（P2）小漂移。** 真实 `project.yaml` 为 `schema_version: 1` + 嵌套 `project: {id, name}` → `snap.project.get("id")` 为 None，`report.board` 退化为目录名；`progress` 不解析；信封 `subject` 对模式 A 是本地绝对路径。

**R10（P2）叙事越位。** `video/org-promo`「验收结论写回 D-2601 → MOSS 继续推进」当前不可实现（MOSS 无接收），违统一方案 §11.3「禁止把目标架构描述成已具备能力」。宣传物料应标注「目标架构演示」。

**R11（背景）联测清单若干项已可关闭/降级**（见 §7）。

> 未尽项：`asr run` 环境错误分类（F2/联测 C1）、校准无 LLM 环境耗时（F5）维持原判，属联测协调而非继承偏差。

---

## 4. 设计要点（D1–D9）

原则：**继承权威源的真实形态，经 adapter，带显式来源；不对上游提"为我加字段"的要求（硬约束一 + OuSheng 铁律 E3）。**

- **D1 契约层**：MoDou 自持 JSON Schema（`assessment@1.1`、`feedback@1.1`、`decision-binding@1`、`correction-request@1`），字段名对齐统一方案 §4.3/§5.3/§5.5/§7.3（`decision_id/decision_version/task_id/execution_id/evidence_id/assessment_id/correction_id/correlation_id/causation_id`）。不建总线；将来 DEP 仓库出现，这些即 MoDou adapter schema。Planned。
- **D2 决策绑定**：中立 `DecisionRecord` + `DecisionAdapter` 协议（对称于 `OrganizationAdapter`）。**存储契约 = 导出文件**（拉取式 JSON，对称于 feedback 通道）——不直读 MOSS 的 `governance.db`（SQLite 全量重写，直读即共享内部数据库，违统一方案 §3.1；MOSS `export_json` 已在但零调用，CLI `sync` 为 stub，文件契约待 MOSS 侧确认）。**派生版本只哈希承诺字段**（title/owner/deadline/raw_statement），排除 status/progress/last_update_at——状态流转不得伪装成新决策版本（否则 T18 误报）；派生版本 ≠ 决策修订，T18/T19 只靠注册表 v1→v2 模拟。绑定注册表 `.modou/decisions.yaml` 是 operator 声明而非权威：须带 provenance 记入 assessment 快照、MOSS adapter 可用时对账、显式过期规则；不得静默覆盖 Decision Contract 验收标准。Planned（P7）。
- **D3 基准分层与优先级**：`baseline_refs[].layer ∈ {decision, execution, governance}`；优先级 决策验收标准 > 执行契约 > design 义务 > 项目 spec；冲突 → `BASELINE_DEFICIENT(conflict)`。跟随 `doc:` 指针按标题分块（8KB 页上限内）。Planned（P7）。
- **D4 指纹内容寻址**：`H(subject, code, 基准内容摘要, 证据内容摘要)`——item：声明摘要（**不含 CAS 令牌 revision 与责任字段**——report_progress/assign 等无关更新不得轮换指纹）+ 证据列表摘要；design：design 内容摘要 + 承接项聚合摘要。永不用整板 sha。**Implemented（3.3.0；3.4.0 补账本分代与 CAS 剔除，见 §5 P5.1）**。
- **D5 执行史继承**：adapter 快照读 activity → 派生事实（`done_by`、`done_by_self`、`evidence_authors`、`self_evidence_ratio`、`lead_time_seconds`、`design_decided_by_tool`）→ `history/<ID>`、`history/design/<topic>` 案卷页。**增量一 Implemented（3.4.0，Experimental）**：真实板 2259 事件零丢弃、born-agreed 4/8 确认、model-config-ownership「手写落地」误报由确定性事实排除；**余项 Planned**：确定性检查（自证 done/秒级 done/agreed 无 decide 记录）必须配**合法快完成与 test 席位交接负样本**进校准集 v2，阈值冻结后方可入判定；`doing/blocked` 逾期项入级（级位/T2 之外的 Cap/未覆盖声明需先拍板）。
- **D6 证据解析**：读工作树 `.ousheng/repos.yaml` + `--repo-map` 覆盖；`git_commit` 核验。**增量一 Implemented（3.4.0，Experimental）**：存在性 + 作者/日期/主题落页（真实板 135/135 全 RESOLVED，此前 0）；**余项 Planned**：是分支祖先/触及路径 ∩ system/信息引用 item 三项核验；`document`/`test_result`/`log` 的 repo 相对路径解析（真实板该三类仍有大量 UNRESOLVED，locator 多指向代码仓路径）；`evidence_resolution_rate` 带分母指标输出。
- **D7 写回修正**：路由表——`BASELINE_DEFICIENT`/`SPEC_INCOMPLETE` 仅进决策通道（不建执行工单）；`TARGET_MISS` **双路由**（信封 outcome 信号 + 执行写回，缺端到端证据是可执行缺口）——**Implemented（3.4.0）**；干净克隆预检（tracked 修改 + `.ousheng/` 下 untracked；根目录 untracked 不误拒）+ attached branch 前置——**Implemented**；`--push`（pull --rebase → push）+ `assert_synced_clone`（本地领先 origin 即拒，绝不以 MoDou 名义发布他人提交）——**Implemented**；`ErrExists` 先核指纹再认领（Planned，P8）；去重与三态生命周期以板为准（扫 `detected_by: modou`，Planned P8）；`CorrectionSink` 协议下沉 adapter（Planned P8）；复验产出 `RESOLVED/STILL_DEVIATED`（Planned P8）。
- **D8 审计**：存档案卷全文、LLM 原文、模型标识、协议版本、prompt 哈希；偏差码注册表带全量元数据与路由（decision/execution）；统一模式 A/C 模型。Planned（P8）。
- **D9 信封 v1.1**：显式三完成态（`execution_completed` 标注为执行方声明，来源 activity 派生 / `deliverable_accepted` / `decision_outcome`）+ `scope_limits` + correlation/causation。Planned（P7）。

---

## 5. 开发计划（P5–P9）

| 阶段 | 内容 | 时间盒 | 验收 |
|---|---|---|---|
| **P5 契约对齐** ✅（3.3.0 + P5.1 hotfix 3.4.0；余项 3.5.0 收口） | D4 指纹内容寻址（含 CAS 剔除 + 账本分代）；写回路由表（A5）；嵌套 project.yaml；`--push` + 干净/同步克隆预检；模式 A 补 `schema_version`/`kind`；`schemas/modou/` 契约文件 + 结构校验契约测试。~~simlab 收编~~：`/tmp/modou-simlab` 已被系统清理不可恢复——12 场景断言早已内化为仓内回归（S1→`test_assess`、S5→`test_board_snapshot`、S8→`test_board_writeback`、S9→`test_board_watch`、S12→CLI 退出码测试），验收口径以仓内测试为准 | ✅ 全部收口 | ✅ 无关提交指纹不变/证据变更指纹变；真实板只读跑通 `board=tide-datax`；push 往返本地 bare 复验；A/C 两形态 Assessment 过 schema 契约测试 |
| **P5.1 hotfix** ✅（review 五项，3.4.0） | A1 账本按指纹分代（旧 21 条自动失效，校准诚实退 SHADOW）；A2 脏判定收窄到写门影响面（根目录 untracked 不误拒）；A3 声明摘要剔 CAS 令牌；A4 `assert_synced_clone` + attached branch；A5 TARGET_MISS 双路由 | 0.5 天 | ✅ `tests/test_board_calibration.py::test_ledger_ignores_legacy_scheme_marks` 等 13 项新回归 |
| **P6 执行史与证据** ✅（增量一 3.4.0 + 余项 3.5.0，Experimental） | activity 继承 + `history/`、`signals/` 案卷页（确定性信号：自证完成/秒级自证/born-agreed，阈值冻结 300s，负样本 T-A/T-H/T-K 入校准集）；`repos.yaml` + `--repo-map` + repo 相对路径二次解析；逾期 `doing/blocked` 入 T1 采样池；解析率带分母指标（CLI/report/scope 三层）。校准集 **v2** 已按真实板分布重建（activity + 合成代码仓 + T-H 真.sha/T-I 幽灵.sha/T-J 秒级自证/T-K 席位交接）。**P6b ✅（3.6.0）**：真实板定位符是散文（`path@sha`、`data.git@sha..sha`、纯文本 pytest 摘要）——机械抽取路径 token / commit token 三级解析（精确 → 路径 token 板内再 repo HEAD → commit token 仓内核验），纯文本声明保持诚实 UNRESOLVED（「self-declared claim, not verified evidence」）；全板可机械核验证据 171→263/871。**剩余**：确定性信号经真实 LLM 三轮校准后如需入判定再冻结 | 已完成部分见 3.5.0/3.6.0 CHANGELOG | ✅ 真实板：2259 事件零丢弃；git_commit 135/135、document +5 经 repo；plumbing 解析率 27/80 带分母输出；注入 8/8 + 误报 0/3（合成集） |
| **P7 决策绑定** ✅（增量 3.5.0，Experimental；见《[MODOU 最小决策契约 v1](./MODOU_最小决策契约_v1.md)》） | D2 落地：`DecisionAdapter` 协议 + `moss` adapter 消费 **`moss-export@1` 文件**（不读 SQLite，§3.1）；派生版本只哈希承诺字段、恒标 `derived`；绑定注册表 `.modou/decisions.yaml`（`--bindings`）+ `--moss-export` 对账；逐 subject 绑定（全局 `--decision-ref` 多 subject 直接 BLOCKED）；决策页/确定性信号（版本漂移/期限/问责/期限冲突）；baseline_refs 决策层置顶（D3）；信封 **v1.1**（三完成态 + correlation/causation + scope_limits + `decision` 块，schema 已发布 `schemas/modou/feedback-1.1.schema.json`）。**P7b ✅（3.6.0）**：`board-watch --bindings/--moss-export` 每周期对账（导出刷新即生效）。**剩余（外部）**：MOSS 侧确认接出与锚点格式（E1/E6）；决策信号经真实 LLM 校准 | 3.5.0/3.6.0 完成 | ✅ 绑定解析/漂移/期限/问责/未对账五类路径全测试；`--decision-ref` 多 subject 拒绝；导出坏档 BLOCKED；T18/T19 过渡形态（注册表 vs 导出版本漂移）为确定性事实 |
| **P8 纠偏闭环与审计** ✅（3.6.0，Experimental） | **板权威去重与三态**：`corrections_from_snapshot` 从板面派生 OPEN/CLOSED/SUPERSEDED（`detected_by: modou` + 指针证据；同 subject+code 仅最新开放项为 OPEN，其余 SUPERSEDED——声明式启发式）；`CorrectionsLedger.reconcile` 每次写回前把板态折入账本，账本降为缓存与审计史（§3.1 OuSheng 才是任务状态权威）；**碰撞 ≠ 恢复**：模糊 create 只有在 `get_evidence` 证明既有项携带**同一指纹**时才认领，否则记 PENDING 留人处理；**`CorrectionSink` 协议**下沉 adapter，核心零 MCP 工具名（R8 闭环）；**D8 审计**：案卷 sidecar（`<ASM>.dossier.md` + sha256）、prompt 哈希、token、LLM 原文、协议版本入 `scope.audit`，模型标识不可观测则记 null 绝不猜；**T10 指针可解析**：`asr assessment-show --fingerprint` 把 `modou-assessment://` 指针解析为可读详情（板上仍只放指针，不注入 LLM 自由文本——R5 的正解）。**剩余**：真 `ousheng-mcp` 硬门下复验（联测 A2 复验项）；LLM 原文体量大时的分文件存档 | 3.6.0 完成 | ✅ 账本丢失仍零重复（板权威）；碰撞不认领；SUPERSEDED/CLOSED 对账幂等；sidecar sha 与 audit 块一致；plumbing 模式 audit 如实为空 |
| **P9 统一测试集对账** ✅（3.7.0） | T01–T20 矩阵入 README「能力状态」：**覆盖 10 · 过渡 6 · 阻塞 4**。本阶段补实确定性项：T06 `dependency_signals`（done 建于未完成/缺失依赖）、T07 `deadline_signals`（逾期未完成；完成态不判）、T14/T15 `scope.reassessment`（按指纹对比前次评估 → RESOLVED / STILL_DEVIATED / new；前档不可得显式 PRIOR_UNAVAILABLE，绝不假设干净）。阻塞项 T02/T03/T16/T17 均依赖上游（MOSS 契约字段、跨运行时纠偏循环） | 3.7.0 完成 | ✅ 19 项新回归；矩阵口径声明「覆盖 ≠ 真实 LLM 三轮校准」 |

**统一方案 20 组测试现状**：全过 7（T01/05/09/10/11/12/20）；部分 2（T07 依赖 due_on/决策期限投影、T13 仅 TARGET_MISS 代理）；未做 11（T02–T04 决策转换、T06 依赖、T08 越权、T14/T15 纠偏复验标签、T16/T17 跨运行时振荡、T18/T19 决策版本变更）——多数阻塞于 MOSS 无契约、OuSheng 无纠偏任务语义。

---

## 6. 上游配合事项（不要求 OuSheng/MOSS 改代码，仅运营/契约确认）

1. PM 注册 `modou` actor（`type: agent` + `responsible_human`，OuSheng `validate.go:206-208` 要求）；确认 `MD-` 纠偏编号约定与分诊可见性（联测 A3/B7）。
2. push 责任方确认：MoDou `--push` 以 board 协作凭据直推（基线 §3.4(7)）；或 PM 代收本地 commit 自行 push——前者为设计默认。
3. MOSS 侧确认《MoDou 最小决策契约》字段表（P7 交付物）；接入期 MoDou 以派生版本（内容哈希）过渡，不要求 MOSS 先行改造。
4. 真实 board 只读克隆 + 巡检主机（联测 A1/B8）不变。

---

## 7. 联测清单即时更新（对《MODOU_OuSheng_联测配合清单》Draft 1）

- **A2（降级）**：MCP 工具 schema 已代码级核验兼容（MoDou 发送的是 `v03.go` 参数子集：`path/id/type/title/system/detected_by/actor` + 证据 `type/locator/source/note/expect`）；真服务端联测仍待，但不再是"未知契约"。
- **A4（自解）**：system→repo 映射约定即板上 `.ousheng/repos.yaml`（OuSheng `machine.go:125-130` 自用）；MoDou 读工作树该文件即可，无需 OuSheng 另行提供（本地路径需巡检机上存在）。
- **B3（关闭疑问）**：converge 首行 `CONVERGED/IN_PROGRESS/BLOCKED` + `! `/`- ` 行格式与 `xcheck.py` 兼容；`cycle:` 行被忽略，无碍。
- **B4/C1（降级）**：cruise-loop 对非零退出仅记日志继续（`cruise-loop.sh:191`）→ MoDou 1/2 区分对 cruise 无重试意义，F2 维持"低优先级协调项"。
- **新增阻塞项**：`create_work_item` 不收 description → 纠偏详情必须走证据 note/指针解析命令（P8 落实）；MCP 单次 commit 会卷走 `.ousheng/` 未提交手改 → 写回前克隆必须干净（P5 已实现预检）；写回后 push 责任（见 §6.2）。

---

## 8. 纪律

- 本计划不放松任何既有铁律：评估只读、退出码 0/1/2、校准达标为写回唯一前置、状态标注 Implemented/Experimental/Planned。
- 指纹算法变更（3.3.0）是**用户可见行为变更**且**带账本分代**（3.4.0）：旧档/旧账本指纹与 `content-v1` 不兼容，质量账本旧代条目自动失效（precision 与 fp 黑名单只认当前代），PM 需按新指纹重标后校准裁决才可能回到 CALIBRATED——已在 CHANGELOG 声明。
- 本文档随各阶段推进更新状态列；每阶段验收不达标即停，停在影子模式是合法终态。

## 9. 实测记录（真实板 tide-datax @e056987c，只读）

- P5：`board-assess --no-llm` 全管线 8 designs → INCONCLUSIVE（plumbing 诚实态），`board=tide-datax`（嵌套 project.yaml 修复前为目录名）。
- P5.1：`.ousheng/.gitignore`（`me`/`repos.yaml`）实证——收窄后的脏判定在真实 macOS 克隆（`?? .DS_Store`）可执行；质量账本 21 条旧代标记（19 tp / 2 fp）按分代规则自动失效。
- P6b：定位符 token 抽取后全板可机械核验证据 171→263/871（document 18→49、deployment 1→27、log 0→17、manual_check 5→26、test_result 2→9）；纯文本声明保持 UNRESOLVED。
- P6 增量一：activity 2259 事件零丢弃（status_changed 866 / evidence_added 892 / created 218 / design_decided 5）；`git_commit` 证据 135/135 RESOLVED（修复前 0，映射源 = 板上工作树 `repos.yaml`）；design provenance：4/8 agreed 无 `design_decided` 记录（doc-lifecycle / layered-data-dev / mq-datalayer / om-data-plane），model-config-ownership 有记录（其 activity 时间戳与 frontmatter `decided_at` 微秒级一致）——PMMARK 对其「born-agreed 手写落地」的判定被确定性事实推翻，属疑似误报。

## 10. Code review 记录（2026-12-26，`95be8ea..c73372a` 全量 diff）

独立评审员 + 自审，合并去重 13 项，**全部修复并配回归**（3.6.1）：

| # | 级别 | 发现 | 修复 |
|---|---|---|---|
| R1 | P1 | `transport` 的 pull/push 沿用 hermetic env（全局 gitconfig→/dev/null）→ 凭据助手/insteadOf 丢失，HTTPS push 在条目已本地提交后失败 | 网络命令继承操作者 git 配置（仅禁交互提示）；`transport_git_env(network=True)` |
| R2 | P1 | `corrections_from_snapshot` 同指纹多孪生项先到先得 → 关闭的孪生遮住开放的 → 下轮再建重复项 | 任一开放孪生 ⇒ OPEN，取最新项 |
| R3 | P1 | CLI docstring 称 TARGET_MISS 不建单，与路由表（双路由）矛盾 | 文案对齐行为 |
| R4 | P1 | schema `baseline_refs[].type` 缺 `decision` → 绑定后的真实档过不了自家契约 | 枚举补齐 + 绑定路径契约测试 |
| R5 | P1 | 核心直接 import `asr.adapters.moss`（决策运行时词汇泄漏） | `AdapterError` 中立基类；adapter 名经参数注入 |
| R6 | P2 | 路径 token 正则：CJK 紧随扩展名漏抽；`lstrip("./")` 吞前导点；起始可吞前导散文；全角括号被当路径字符 | ASCII 起始 + lookbehind、`removeprefix`、CJK/全角括号作边界 |
| R7 | P2 | `cancelled` 项被判 DEADLINE_BREACH；非 ISO 日期静默不比较 | 排除 cancelled；adapter 校验日期、置空并 `field_warnings` 明示 |
| R8 | P2 | 「最新」按字符串排序（MD-1000 < MD-999） | 整数后缀排序 |
| R9 | P2 | 板内路径 token 解析未声明「未应用 locator 引用的 commit」 | 页面声明 |
| R10 | P2 | `--execute/--push` 未强制校准前置（仅文档约定） | CLI 强制 quality 账本当前方案 precision≥0.8 且 n≥20，否则 BLOCKED |
| S1 | P1 | 信号「零证据」陈述取自 activity 计数——日志早于证据时会断言假事实 | 以板面 `item.evidence` 为准 |
| S2 | P2 | `detected_by` 硬编码与策略可配不一致 | 参数化 |
| S3 | P2 | 分级中 `_today()` 循环内逐项调用 | 每次 run 取一次 |
