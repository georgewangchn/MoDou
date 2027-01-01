# 《三 Runtime 统一体系最终方案》引用重建稿（非权威 · 原件待补）

> ## ⚠️ 这不是原件
>
> **本稿性质**：把 MOSS / OuSheng / MoDou 三仓中**所有对原件的引用**按章节号汇编，每条带出处。只记录「引用方说原件某节讲了什么」，**不补写、不推断、不改写原文**。原件里没被任何仓库引用的章节，本稿一概标「内容未知」。
>
> **本稿不能用作**：契约裁决依据、设计评审基线、对上游提要求的凭据。任何需要原件原文的场合，请先补齐原件。
>
> **原件身份**：《三 Runtime 统一体系最终方案》Final 1.0，原路径 `opc/bisai/晋级赛/三Runtime统一体系最终方案.md`（`opc` 为 MOSS 仓旧目录名；`bisai/` 是 MOSS 仓的 gitignored 工作区——**从未入库**）。
>
> **检索结论（2027-01-01）**：本机 Spotlight 全盘、`~/Documents`（含 OntologyOps / tide）、`~/OuSheng`、`.omo` / `.workbuddy` / `.config/opencode`、GitHub `georgewangchn` 全部公共仓——零命中。
>
> **替换协议**：原件到位 → 用原件替换本文件并改名为 `三Runtime统一体系最终方案.md` → 删除本提示块 → 下文「出处」列降级为历史注释。在那之前，本文件名与标题**不得**去掉「引用重建稿 / 非权威」字样。

---

## 0. 为什么需要这份文件

三个仓库的定位、契约与测试矩阵都把《统一方案》当上级依据，但没有任何一个仓库存有正文——引用悬空。后果：

- 「统一方案 §3.1」到底是什么措辞，三仓各自凭记忆转述；
- 跨仓契约（如 MoDou 向 MOSS 索取字段）无法回溯到一条可引的原文；
- 新人（或新 agent）读到的「依据 Final 1.0」是一个找不到的文件。

本稿把悬空引用**收敛到一处、标明出处**，使「谁在哪说了原件的什么」可核验。它是索引，不是原文。

## 1. 原件身份（可核验事实）

| 项 | 值 | 出处 |
|---|---|---|
| 名称 | 《三 Runtime 统一体系最终方案》 | MoDou `README.md:59`；`docs/MODOU_继承审计与P5-P9开发计划.md:4` |
| 版本 | Final 1.0 | 同上 |
| 原路径 | `opc/bisai/晋级赛/三Runtime统一体系最终方案.md` | 继承审计 `:7` |
| 入库状态 | **未入库**（`bisai/` 在 MOSS AGENTS.md 中列为 gitignored 工作区） | MOSS `AGENTS.md`「Project layout」 |
| 审计时点被对读 | 继承审计以其为「目标方案」对读 MOSS `opc/src/moss` @3882943、OuSheng `wth` @528bd464 | 继承审计 `:7` |
| 章节跨度 | 至少 §1–§11（引用中出现 §11.3） | 继承审计 `:68` |

## 2. 三 Runtime 定位（README 明示「依据原件整理」）

出处：MoDou `README.md:57-69`。

| 系统 | Runtime | 职责 |
|---|---|---|
| MOSS | Decision Runtime | 决策形成、治理、版本化与反馈接收 |
| OuSheng | Organization Runtime | 任务组织、Agent 协作、执行与证据提交 |
| MoDou（墨斗） | Assurance Runtime | Tester 验证 + Analyzer 偏差分析 → 独立验收结论 |

README 同段从原件继承的两条原则：

1. LLM 是语义理解与辅助诊断的能力组件，**不是第四个 Runtime**，也不拥有最终验证裁决权（`README.md:67`）。
2. 三种完成状态不得合并：`Execution Completed` ≠ `Deliverable Accepted` ≠ `Decision Outcome Achieved`（`README.md:69`）。

另：README `:256` 的状态标注纪律（Implemented / Experimental / Planned，禁止把设计写成现状）与原件 §11.3 精神一致，但 README **未标明**继承关系——此处仅并列记录，不作归属。

## 3. 章节引用索引

每行 = 一次引用。「引用方说」是引用方的转述，不是原文。**同一章节被不同文件转述出不同侧面时并列保留，不做合并推断。**

| 原件章节 | 引用方说它讲了什么 | 出处（仓 · 文件:行） | 引用形态 |
|---|---|---|---|
| §2 / §3.1 | 职责边界：MoDou 独立评估、建议、复验；不接管决策 / 组织 | MoDou · 继承审计 `:25`（继承矩阵「目标方案」列） | 转述 |
| §3.1 | 不共享数据库 | MoDou · 最小决策契约 `:4` | 转述 |
| §3.1 | 「不共享内部数据库」——决策经导出文件到达 | MoDou · CHANGELOG `:120` | 引号转述 |
| §3.1 | no shared internal stores; exchange via file contracts and adapters | MoDou · `asr/adapters/base.py:113`；`asr/adapters/moss/__init__.py:6`；`asr/assurance/decision_model.py:6` | 英文转述 |
| §3.1 | 不直读 MOSS 的 `governance.db`——直读即共享内部数据库 | MoDou · 继承审计 `:81` | 转述 |
| §3.1 | OuSheng 是任务状态权威；板为权威 | MoDou · CHANGELOG `:89`；继承审计 `:61, :100`；`asr/assurance/feedback.py:15` | 转述 |
| §3.1、§6.3、§6.8 | MoDou 职责边界：Verifier 给确定性事实判定；Acceptance Checker 无证据不判 PASS；Analyzer 只提供 finding 不覆盖 Verifier；Builder 不参与 | MoDou · `asr/assurance/project.py:3-7` | 转述 |
| §3.2 | 三完成态显式分离：`execution_completed` / `deliverable_accepted` / `decision_outcome` | MoDou · 最小决策契约 `:74`；`asr/assurance/decision_feedback.py:9` | 转述 |
| §3.2、§6.8 | 四态 + 三完成态分离（+WAIVED） | MoDou · 继承审计 `:26` | 转述 |
| §3.4 | 身份：一个 agent actor | MoDou · 继承审计 `:34` | 转述 |
| §4.3 | Decision Contract 16 字段；字段名含 `decision_id` / `decision_version` | MoDou · 继承审计 `:29, :80` | 转述 |
| §4.5 | 版本化：Decision 模型加 `version` 字段并停止原地覆盖 | MoDou · 最小决策契约 `:81`；继承审计 `:29` | 转述 |
| §5.3 | 契约字段命名对齐（引用列出的 id 族中含 `task_id` / `execution_id`；**归属为推断**） | MoDou · 继承审计 `:80` | 推断 |
| §5.5 | `evidence_id` / 完整性 / 可信级 | MoDou · 继承审计 `:28, :80` | 转述 |
| §6.9 | 写回：Recommend → Authorize → Execute | MoDou · 继承审计 `:30` | 转述 |
| §7.3 / §7.4 | DEP 对象链：id 链 + 事件 | MoDou · 继承审计 `:31` | 转述 |
| §7.3 | `correlation_id` / `causation_id` 命名（DEP §7.3） | MoDou · 继承审计 `:80`；最小决策契约 `:75`；CHANGELOG `:128` | 转述 |
| §9.1 | 统一测试集 T01–T20 | MoDou · README `:272` | 转述 |
| §11.3 | 「禁止把目标架构描述成已具备能力」 | MoDou · 继承审计 `:68` | 引号转述 |
| 阶段 1 | 「DEP 先行」——分阶段实施中的第一阶段 | MoDou · 继承审计 `:64` | 引号转述 |
| T18 / T19 | 决策版本变更场景（decision changed under the task） | MoDou · `asr/assurance/binding.py:9`；`decision_model.py:28` | 英文转述 |

**未被引用的章节**：除上表外，原件的其余章节（含 §1、§8、§10 等以及在引用中从未出现的所有子节）三仓零引用，**内容未知**。本稿不为其预留占位。

## 4. 统一测试集 T01–T20（§9.1）——引用方整理的场景清单

出处：MoDou `README.md:276-297`（3.7.0 对账）。此处只列**场景名**；各场景在 MoDou 的覆盖状态以 README 为准，不在本稿重复。

| # | 场景 | # | 场景 |
|---|---|---|---|
| T01 | 正常执行 | T11 | 质量不合格 |
| T02 | 决策转换 · 目标遗漏 | T12 | 虚假完成 |
| T03 | 决策转换 · 预算丢失 | T13 | 业务目标未达成 |
| T04 | 决策转换 · 截止错误 | T14 | 补证后复验通过 |
| T05 | 任务遗漏 | T15 | 多轮修正 |
| T06 | 依赖错误 | T16 | 振荡 |
| T07 | 任务超期 | T17 | 超最大重试 |
| T08 | Agent 越权 | T18 | 决策版本更新 |
| T09 | 交付缺失 | T19 | 旧任务与新标准冲突 |
| T10 | 证据缺失 | T20 | 证据不足 → INCONCLUSIVE |

## 5. 两个「基线」——引用时极易混淆

三仓的文档里同时存在两份 Final 1.0，且都被称为「基线」：

| 文档 | 范围 | 被引用时的写法 |
|---|---|---|
| **《三 Runtime 统一体系最终方案》Final 1.0** | 体系级：三 Runtime 的职责、契约对象、测试集 | 「统一方案 §X」「unified scheme §X」「三 Runtime 方案 §X」；继承矩阵「目标方案」列的裸章节号 |
| **《MODOU × OuSheng 偏差分析集成方案》Final 1.0**（`docs/MODOU_OuSheng_偏差分析集成方案.md`） | MoDou 模式 C 的开发基线 | 「基线 §X」「设计基线 §X」「集成方案 §X」 |

据此，以下引用**不属于**原件，本稿不收录：CHANGELOG `:281`「设计基线 §1 硬约束一、§3.1 内聚判据」；继承审计 `:40`「基线 §6.2(4) 幂等门」、`:50`「基线 §3.3」、`:60`「基线 §7.2」、`:63`「基线 §6.4」、`:110`「基线 §3.4(7)」；联测配合清单 `:38`「集成方案 §3.3/§3.4」——均指《偏差分析集成方案》。

## 6. 跨仓影响——哪些设计依赖这些引用

| 原件章节（按引用） | 依赖它的设计 | 仓 | 状态 |
|---|---|---|---|
| §3.1 不共享内部数据库 | `moss-export@1` 文件契约 + `asr/adapters/moss` | MoDou | Implemented 3.5.0，Experimental |
| §3.1 不共享内部数据库 | `decision_export.py` + `moss export-decisions`（M6 D4） | MOSS | 设计稿（`docs/研发方案/子方案/M6-决策契约与导出.md`） |
| §3.2 三完成态 | `modou/feedback@1.1` 显式三完成态 | MoDou | 3.5.0 |
| §4.3 Decision Contract / §4.5 版本化 | 《MODOU 最小决策契约 v1》向 MOSS 索取 `version` | MoDou | Draft 1 |
| §4.5 版本化 | `Decision.version`（承诺版本）+ `decision_ref = MOSS-DEC-<id>@v<n>`（M6 D2） | MOSS | 设计稿 |
| §7.3 id 链 | `feedback@1.1` 的 `correlation_id` / `causation_id` | MoDou | 3.5.0 |
| §9.1 T02 / T03（决策转换 · 目标遗漏 / 预算丢失） | 解锁依赖 MOSS 导出 `goal` / `constraints`（M6 D1） | MOSS → MoDou | MoDou 侧 ⛔ 阻塞，待 M6 P1 |
| §11.3 禁止把目标架构写成现状 | 能力状态标注纪律；继承审计 R10（宣传物料须标「目标架构演示」） | MoDou | 持续（MOSS / OuSheng 零引用此节） |

这张表说明：MOSS 的 M6 子方案不是凭空新增，而是对原件 §4.3 / §4.5 / §9.1-T02/T03 **在引用层面**已被三仓承认的缺口的补齐。原件到位后，须用原文核对 M6 的字段集是否与 §4.3 的「16 字段」一致——这是本稿无法替代的核验。

## 7. 待办

- [ ] 从原 `opc` 机器或备份取回 `bisai/晋级赛/三Runtime统一体系最终方案.md`，按文首「替换协议」落地。
- [ ] 原件到位后：核对 §4.3 Decision Contract 16 字段 ↔ MOSS M6 D1 字段集；核对 §9.1 T01–T20 场景名与 README 一致。
- [ ] 原件入库后，MOSS / OuSheng 的 README「相关项目」或 AGENTS.md 增加指向原件的一行（当前两仓零引用，故本稿未在两仓加交叉引用，避免把非权威索引当依据扩散）。
