# 三 Runtime 统一体系 · 第一性原理评估（对照李彦宏「智能组织」）

> **版本** v1.0 ｜ 2027-01-01 ｜ **性质**：决策记录——记下为什么改、为什么不改，每条判断附逻辑推演与反事实推演。
> **上级**：[引用重建稿](./三Runtime统一体系_引用重建稿.md)（原件待补）｜ **对象**：MOSS · OuSheng · MoDou 三仓 dev 分支
> **方法**：① 取李彦宏原始论述为参照系（不凭记忆转述）；② 剥到组织的第一性原理；③ 逐项推演，有分歧的做反事实；④ 按推演结果自动执行，延后项写明判据。

---

## 0. 一句话结论

**三件器物各自都对，但此前它们不是一个组织——回环不闭合。** MoDou 会量（可衡量），量完的结果写进一个无人读的目录（没有 Looping）。本次补上最后一环：MOSS 消费 MoDou 的验收反馈（M7）。其余不合理处多为**表达**问题而非**结构**问题，已明示；真正的结构选项经反事实推演后维持现状。

---

## 1. 参照系：李彦宏的「智能组织」

出处：百度世界 2026 主论坛《下一幕，智能组织》（2026-11-12；新华网、潮新闻全文）。

- **核心命题**「换电机 ≠ 重新设计工厂」：企业「Token 花费越来越多但收入利润不见涨」，是因为只换了 AI 工具（电机）、没改组织（厂房）。「只有当一家企业能够围绕 AI 能力重构它的组织，才能抓住这个时代赋予它的成功机会。」
- **组织进化三原则**：
  - ① **打破岗位边界，释放组织活力**——「岗位是工业时代的单元，任务则是智能时代的单元，未来的组织就是一个任务的网络」；岗位收敛为 Builder 与 Seller 两类；「一张人和 Agent 协作的任务网络」。
  - ② **沉淀隐性知识，构建组织智能**——「真正的组织智能是让这些知识显性化，沉淀到公司的平台上，可以持续累积、随时调用、人人可用」「组织智能才是企业最深的护城河」。
  - ③ **设计流程闭环，推动组织进化**——「**可衡量 + Looping = 持续进化**」；「人和 AI 围绕一个任务形成一个 Loop」「公司就变成了一个由无数 Loops 组成的高度自动化运营的组织」。
- **他度量什么**：Daily Agent 0.5 万→3.7 万；有效工作任务数 8.4 万→100 万+/周；4300+ Workspace；公司级 Style 2 万+。
- **2025 年补充**（极客公园对话）：「真正的内化是在组织层面，不是在个人层面」；AI 三种角色——助手 / 搭子 / 「信它就完了」。

---

## 2. 第一性原理：组织的不可约功能集

剥掉一切，组织 = **让多个 agent（人或 AI）可靠地产出单个 agent 产不出的结果的最小结构**。它不可约地需要七个功能：

| # | 功能 | 回答的问题 | MOSS | OuSheng | MoDou |
|---|---|---|---|---|---|
| ① | 决策 | 做什么、为什么、谁负责 | **Decision Runtime** | `designs/`（任务级共识） | — |
| ② | 分解派工 | 拆成可分配单元 | — | **design → 拆单 → WorkItem** | — |
| ③ | 执行 | 谁来做、做到哪 | — | **seats / cruise / 证据** | Builder 插件（模式 B） |
| ④ | 验证 | 凭什么说做完 | compile（完备性） | C1 证据门（`git_commit` 硬验） | **Assurance Runtime** |
| ⑤ | **学习** | 结果如何改变下一次决策 | **✗ 反馈无人消费 → M7 补上** | converge（板级） | 趋势 / 复验（本地） |
| ⑥ | 知识留存 | 组织知道什么 | 岗位本体 DSL（行业原型） | `architecture/` `handover` `AGENTS.md` | 校准账本 |
| ⑦ | 问责 | 谁担责 | owner / owner_role / RBAC / 哈希链审计 | `accountable_human` / activity | `actor=modou` / PM 标记 |

①②③④⑥⑦ 都有归属且边界清楚；**⑤ 是唯一的功能性空位**。

---

## 3. 合理的（保留）

| | 合理之处 | 为什么对（第一性原理 / 对照李彦宏） |
|---|---|---|
| R1 | **三权分立**：决策 ≠ 执行 ≠ 验证，三个独立运行时 | MoDou「被评估方不能自证合格」是组织版的三权分立。一个运行时同时决策、执行、验收，就是自证。 |
| R2 | **LLM 提议、确定性/人裁决**——MOSS「LLM 只做提取，推理机做裁判」；MoDou「Tester 是地面真值」；OuSheng「human 门不豁免」 | 三仓同构。李彦宏的第三种角色「信它就完了」只在**验证便宜且确定**时成立（围棋）；组织决策的验证昂贵 → 人的门。**系统比李彦宏保守，且正确**：它把「可衡量」这个前提做成了结构。 |
| R3 | **三种完成态分离**：Execution Completed ≠ Deliverable Accepted ≠ Decision Outcome Achieved | 这正是「可衡量」的严格版。把「agent 说做完了」等同于「做完了」，Looping 就是在错误信号上迭代。 |
| R4 | **pull 式低耦合**：不共享库、文件契约、无常驻 | 合并运行不要求任何一方改代码——开源采用的必要条件。 |
| R5 | **git 作协调基底**（OuSheng）：无服务器、clone 即恢复 | 对开发组织，git 已是事实源；「git 就是通讯总线，也是审计日志」。 |
| R6 | **任务中心**（OuSheng）：WorkItem / assignee / design→拆单 | 直接命中原则①「以任务为核心」。 |
| R7 | **证据门**：C1 `git_commit` 硬验、`done` 必有证据 | 「凭什么说做完」是组织对 agent 的正确提问。 |
| R8 | **成本护栏**：`OUSHENG_TOKEN_BUDGET`、MoDou `scope_limits` 诚实分母 | 李彦宏点出的「Token 花得多收入不涨」正是缺这个。 |

---

## 4. 不合理的（推演与决策）

每项：现状 → 第一性原理判断 → 逻辑推演 → 反事实推演 → 决定 → 执行状态。

### U1（致命）回环不闭合——没有 Looping

- **现状**：MoDou 产出 `modou/feedback@1.1` 信封落盘；MOSS 侧对 feedback / assessment / modou **零命中**（继承审计实证）。
- **判断**：功能⑤空缺。李彦宏公式「可衡量 + Looping = 持续进化」只满足左半。
- **逻辑推演**：MoDou 判定某决策「验收标准不足」（BASELINE_DEFICIENT）→ 信封落盘 → 无人读 → 决策 owner 不知道 → 下一个决策照旧 → 同类缺陷无限复发。三个工具各自正确，但组织不学习。
- **反事实**：若不补——「Assurance Runtime」是只写的 theatre，MoDou 全部产出等于零。若补但补错（反馈直接改 status/risk）——MoDou 自己的采纳政策说 `INCONCLUSIVE` 与派生版本漂移须人工核验；自动应用会把一次误校准放大成 P0 告警。
- **决定**：**执行**。MOSS 消费反馈，落为决策上一条 `source=modou` 的 Update——**信息不是裁决**，不改 status/progress/risk；用 `add_update` 既有公共写路径，零冻结层改动，全审计。`feedback_id` 幂等；未匹配 fail-loud。
- **执行**：MOSS `cf0a2c8`（模块）/ `adfdac4`（CLI `moss feedback-import`）/ `08a89de`（文档）。

### U5（高）`DONE` 把两种完成态合并了

- **现状**：MOSS `Decision.status` 只有 OPEN/BLOCKED/RUNNING/DONE；`engine.py` 注释「转 DONE 即验收」。
- **判断**：违反系统自己的 R3。谁验收的？没有机制说。
- **逻辑推演**：三个选项——(a) 加 `Decision.outcome` 字段存 MoDou 结论；(b) 不动 status，反馈落 Update，分歧可见；(c) 什么都不做只在文档里说明。
- **反事实**：(a) 把「owner 声明完成」与「MoDou 验收」并进一条记录——当两者冲突时谁覆盖谁？无论谁覆盖都重建了「自证」问题。(c) 分歧不可见，等于没有。(b) 两个独立来源并列，**分歧本身就是信号**：owner 说 DONE、MoDou 说 DEVIATION → 这条决策需要人看。
- **决定**：**(b)**，随 U1 一并落地。`moss show` 的进展列表可见「[MoDou 验收] deliverable=DEVIATION …」。
- **后续**（不在本次）：驾驶舱加一个度量——DONE 决策中 MoDou 判 PASS / DEVIATION / 未评估 的分布。这是李彦宏式「可衡量」在决策层的对应物。判据：反馈目录里积累 ≥10 封信封。

### U7（中）范围未明示

- **现状**：三仓文档称「三 Runtime 统一体系」；MOSS 有制药/医院/电池等行业原型；OuSheng/MoDou 是 AI coding 专用。
- **判断**：回环只对**软件交付物**闭合——MoDou 靠 pytest / git 证据验收。药企的 GMP 决策在 MOSS 里没有 OuSheng 执行、没有 MoDou 验证。
- **反事实**：药企客户读到「统一体系」→ 期望决策自动被执行和验收 → 落空。这违反 OuSheng §11.3「禁止把目标架构描述成已具备能力」。
- **决定**：**执行**——§6 范围声明。

### U2（中，但现状正确）MOSS → OuSheng 没有边

- **现状**：MOSS 的决策怎么变成 OuSheng 的工单？人读 MOSS、手工在 OuSheng 建 design/item。`decision_ref` 锚点（M6）已有，但 OuSheng 严格 schema 拒未知键，WorkItem 带不了它。
- **逻辑推演**——三个选项：
  - (a) OuSheng WorkItem 加 `decision_ref`：schema v2→v3、全舰队迁移、MoDou 对 v3 fail-loud、四路验证、S7 剧本。
  - (b) OuSheng `designs/` frontmatter 加：低频、已有 `doc:` 指针先例，但仍动 OuSheng schema。
  - (c) 桥活在 **MoDou 的绑定注册表** `.modou/decisions.yaml`——**已存在**（3.5.0）。
- **反事实**：(c) 的桥只对 assurance 可见，OuSheng 用户在板上看不到「这个 design 执行的是哪条决策」。这是问题吗？OuSheng 的「绳不是牛」原则要求它对上游决策零感知——知道「执行哪条决策」不是它的职责，是 PM 的。(a)/(b) 让每个席位升级二进制，换到的只是把 MoDou 已经有的绑定信息复制一份到板上。
- **决定**：**维持 (c)，补文档（本文），不动 schema**。(a) 的判据：出现第二个 Assurance Runtime 需要从板上读决策锚——届时再评估。

### U3（低）三套问责词汇未链接

- **现状**：MOSS `owner_role`（岗位本体）/ OuSheng actor 角色 / MoDou `responsible_human`。
- **推演**：MoDou 的 AUTHORIZATION_GAP 已按**名字**对账决策 owner 与 item accountable_human——80% 解。形式化统一要求 OuSheng 导入 MOSS 的 DSL，违反 R4。
- **反事实**：统一后能多发现什么？只有「同名不同人」这一类误报。代价是一个单向依赖。
- **决定**：**延后**。判据：第二个组织真实上绳且出现跨组织同名歧义。

### 看似不合理、推演后合理（不动）

| 疑点 | 推演 | 结论 |
|---|---|---|
| MOSS 以岗位为本体，李彦宏说岗位会收敛为 Builder/Seller | MOSS 的岗位是**问责锚**（谁对决策负责），不是执行分工；执行分工在 OuSheng 的 assignee。李彦宏的任务中心说的是执行侧。DSL 是数据——岗位真收敛时改 YAML 不改代码。 | 合理 |
| 三仓无共享总线，李彦宏说要有「共同 Backbone」 | 总线是耦合点与单点故障；DEP「先不做」是明确裁决。开源场景下 backbone 是**契约 schema**（`moss-export@1` / `modou/feedback@1.1`）而非运行时。 | 合理 |
| OuSheng「绳不是牛」拒绝编排 agent，李彦宏说数字员工要进业务 | 编排在 cruise 驱动器（协议资产，`adapter install` 分发），OuSheng 只给方向与信任边界。职责分离正确：方向与引擎解耦，引擎可换。 | 合理 |
| MoDou 的 Analyzer 用 LLM 做语义判断，是否违反「LLM 不裁决」 | Analyzer 只产 finding 与建议，永不覆盖 Tester 的事实判定、永不促成 PASS。与 MOSS 同构。 | 合理 |
| 一人多功能（李彦宏原则①）在 OuSheng 支持不完整 | 已登记延后清单并带判据（「agent↔系统 n:1 严格化」判据：多 agent 多系统出现归属歧义）。 | 已知延后 |

---

## 5. 对三原则的逐条对照

| 原则 | 评估前 | 评估后 |
|---|---|---|
| ① 打破岗位边界 / 任务中心 | OuSheng 任务中心 ✓；MOSS 岗位=问责锚 ✓；一人多功能延后（带判据） | 不变 |
| ② 沉淀隐性知识 | 三仓各自沉淀 ✓；**跨运行时学习无处沉淀**（MoDou 对「这个组织怎么决策」的发现到不了 MOSS） | **U1 补上**：MoDou 的决策层 finding 落回决策本身 |
| ③ 流程闭环 | 可衡量 ✓（MoDou 层）；**Looping ✗**；决策层无可度量 | **U1 补上** Looping；**M7 `feedback-status`** 补上决策层可衡量（已评估 / 结论分布 / DONE 未经独立评估）；**跨仓 E2E** 验证回环以三方真实代码跑通 |

---

## 6. 范围声明（U7）

**三 Runtime 回环只对软件交付物闭合。** MoDou 的验收手段是确定性的：pytest、`git_commit` 核验、board 证据。因此：

- **AI coding 组织**：三仓构成完整回环——MOSS 定决策与验收标准，OuSheng 组织执行并留证据，MoDou 独立验收并把结论送回 MOSS。
- **其它行业（制药 / 医院 / 电池 / 互联网医疗…）**：**仅 MOSS 适用**——决策治理、岗位对齐、完备性检查、审计。执行与验收发生在 MOSS 之外的既有系统里；MOSS 以零侵入方式（邮件 / 文档）摄入决策，不接管执行。不要向这类客户宣称「自动执行与验收」。
- MOSS 的行业原型是**决策治理的词汇表**，不是执行能力。

---

## 7. 延后项与触发判据

| 项 | 延后理由 | 触发判据 |
|---|---|---|
| U2 (a)/(b) OuSheng schema 加 `decision_ref` | 桥已在 MoDou 注册表；改 schema 代价是全舰队迁移 | 第二个 Assurance Runtime 需从板上读锚 |
| U3 问责词汇统一 | 名字对账已是 80% 解；统一引入单向依赖 | 第二个组织上绳且出现同名歧义 |
| MOSS 岗位本体随 Builder/Seller 收敛调整 | 当前企业仍有这些岗位 | 客户组织真实收敛 |

---

## 8. 本次执行清单

| 仓 | 提交 | 内容 |
|---|---|---|
| MOSS | `4c4ea5d` … `0262b6a` | M6：决策契约字段 + 承诺版本 + `moss export-decisions`（回环的**出口**） |
| MOSS | `cf0a2c8` `adfdac4` `08a89de` | **M7：`moss feedback-import`——回环的最后一环（U1 / U5）** |
| MoDou | `f33500a` | 跨仓契约锁：adapter 消费 MOSS 真实导出 |
| MoDou | 本文 + 联测清单 E1/E6/E7 | 范围明示（U7）、桥的推演记录（U2）、契约状态更新 |

**PDCA 第 1 轮（回环验证与可观测）**

| 仓 | 提交 | 内容 |
|---|---|---|
| MoDou | `c05401b` | **跨仓 E2E** `tests/test_loop_e2e.py`：MOSS 真实钩子推 v2 → 真实导出 → MoDou 真实 `load_export` / `build_feedback` / `write_feedback` → MOSS 真实 `import_feedback`。零 E2E 覆盖的回环等于未闭合；缺 MOSS 则跳过 |
| MOSS | `cecf7a1` | **M7 `feedback-status`**：`acceptance_summary` 从 `source=modou` Update 派生验收分布，含「DONE 但未经独立评估」；`moss show` 加「MoDou 验收」行。原判据「反馈 ≥10 封」是对生产有用性的，E2E 能确定性产反馈，构建与验证提前 |

Check：MOSS 186 passed + 覆盖率 57.71%；MoDou 457 passed；各仅 1 预存环境失败。
Act：文档回写（本节）；下一轮 Plan 见 §9。

---

## 9. PDCA 第 2 轮 · 契约字段抽取（M6 P2）

**P · 判断**：回环已闭合且可观测，但**流经它的东西是空的**——决策的 goal / 验收标准 / 约束此前只能靠人手工录入（`moss amend` / `review approve --set`）。MOSS 的 LLM 抽取提示词不索取这些字段。

**反事实**：不做 P2 → 每条决策都要人工补基准 → 采用摩擦 → 回环跑在空基准上 → MoDou 对每条决策都报 BASELINE_DEFICIENT → 信号退化为噪音，「可衡量」失去分母。做 P2 → LLM 从纪要里**提议**目标 / 验收 / 约束 → 人在确认环采纳或改 → 基准自然存在，回环有东西可流。

**Plan**：
- **D**：`prompts.py` OUTPUT FORMAT 与 `agent_extractor.py` 内联 schema 在 `decisions[]` / `assignments[]` 加四个可空键（`goal` / `acceptance_criteria` / `evidence_requirements` / `constraints`）；规则沿用「只在明示时抽取、不推断、不猜」；确认卡（`inbox.html`）展示这些字段供人改。引擎侧读取已在 M6 Commit B 落地（`_ingest_in` 读可选键）。
- **C**：`moss eval tests/corpus` 跑通——**须先核 `eval.py` 只按金标键计分**（M6 R3：30 份语料无新字段，若按预测键计分会误报）；人工抽检 5 份纪要看抽取质量。
- **A**：据 eval 结果决定是否调提示词措辞；CHANGELOG 记录；本文件回写第 2 轮。

**不在本轮**：U2（判据未到）；真实板 E2E（需 opencode + 校准达标，本机无 LLM）。

**D · 执行**（MOSS）：`prompts.py` 与 `agent_extractor.py` 两条抽取路径的 `decisions[]` / `assignments[]` 加四个可空键；规则 11「只在明示时抽取（目标是… / 验收时须… / 预算不超过…），**禁止从标题推导目标、禁止编造验收标准**」；新增一个目标 / 验收 / 预算都明示的示例，并与王处长示例（有 owner 有 deadline 但无契约字段）形成对照。收件箱确认卡 `OVR` 扩展四字段，人可改。引擎读取路径在 M6 Commit B 已就位，本轮零引擎改动。

**P 的前置核实（R3）**：`eval.py` 按固定常量 `DECISION_FIELDS` 计分，`_merge_items` 只拷贝固定键集——预测里的契约键在合并时即被丢弃，30 份语料的度量零漂移。**由构造保证，T-19 锁。**

**C · 检查**：三条机器接缝锁（提示词 prose 不做断言）——T-17 `_ingest_in` 读 LLM 形态 dict 带 4 键直落决策、裸字符串列表经 `as_str_list` 归一、同事务填充保持 v1；T-18 两条模板 `.format()` 渲染无错（示例 `{{ }}` 配对）；T-19 eval 对契约键零敏感。MOSS 189 passed + 覆盖率 57.72%，四关全绿；MoDou E2E + 契约锁 4 passed。

**A · 处置**：CHANGELOG / AGENTS 同步；本文回写；§10 交棒。

**残余（需维护者）**：真实 LLM 下的抽取质量本机无法验证（无 LLM）——须在有 LLM 的环境跑 `moss eval tests/corpus` 并人工抽检 5 份纪要，据结果决定是否调措辞。这是本轮唯一未闭合的 Check，已写入 §10。

---

## 10. PDCA 第 3 轮 · 驾驶舱可见的回环度量

**P · 判断**：回环可观测了，但只在 CLI 里——`moss feedback-status` 要有人去敲。驾驶舱状态栏显示决策总数 / 高危 / 超期 / 已完成，**唯独没有「DONE 但未经独立评估」**。

**反事实**：PM 日常看驾驶舱不开 CLI → 这个数字从未被看见 → 回环在实践中未被观测 → 「可衡量」沦为装饰。李彦宏的度量之所以驱动进化，是因为它在实时看板上。

**前置（维护者）**：第 2 轮的 LLM eval 抽检结果——驾驶舱工作与抽取质量正交，不等它，先行。

**D · 执行**（MOSS）：`/api/dashboard` 带 `acceptance` 块——`AcceptanceSummary` 加 `latest`（决策 → 最新结论）映射，在 `_engine_view` 的 RBAC 裁剪视图上计算，Web 层不重算；`/api/decisions/{id}` 带 `acceptance.latest_verdict`。状态栏加「未经评估 N」，N>0 红色、N=0 灰色不渲染噪音；详情面板加「MoDou 验收」行（PASS 绿 / 其它黄）；更新时间线把 `source=modou` 标为独立来源。

**自审发现并修复**：M7 新增了从**反馈文件**到 Update 的摄入路径，而详情面板更新时间线渲染 `u.content` **未转义**（预存 sink）。新 source 接上既有 sink = 新暴露面——信封里的 `subject` / `correlation_id` / finding 码都会流入 `content`。修 sink：`esc(u.content)`。

**C · 检查**：T-13 三条——`/api/dashboard` 契约（结构五键、无反馈零计数、有反馈计数与 `latest` 映射）/ **RBAC 裁剪下计数正确**（owner 只看见自己那条，别人的反馈不进他的分母）/ 详情 `latest_verdict` 有无。MOSS 192 passed + 覆盖率 57.83%，四关全绿。

**A · 处置**：CHANGELOG / AGENTS / README 同步；本文回写；§11 交棒。

---

## 11. PDCA 第 4 轮 · 「未经评估」可点击过滤（建设止于此）

**判断**：回环在结构、可观测、输入三方面都闭合了。三轮建设下来的每一步都是合成数据上的验证——**它从未在真实数据上跑过**：真实 LLM 抽取的契约字段质量未知（第 2 轮残余），真实板上的 MoDou 评估未经实测。

**反事实**：继续加功能而不验证 → 在未经验证的地基上叠楼 → 第 2 轮的提示词若抽取不达标，第 3 轮的驾驶舱显示的就是噪音的分母。「可衡量 + Looping」的前提是衡量对象是真的。

**D · 执行**（MOSS）：复用既有 `boardFilter` 模式加 `unassessedOnly` 开关——过滤条件 `status==='DONE' && !acceptance.latest[id]`，与 API 的 `done_without_assessment` 定义一致。开过滤时切到「全部」（DONE 本不在默认视图），记住之前的过滤；关时**还原**。过滤中点看板标签即退出。`boardCount` 显示「N 未经评估」。

**C · 检查**——**真浏览器**：Playwright MCP 经代理起不来，改用 CDP 驱动本机 Chrome（Node 24 内置 WebSocket）：`moss serve` 指向 tmp 工作区，种三条决策（DONE 未评估 / DONE 已评估 / RUNNING）+ 一封 PASS 反馈，在真页面里执行真 JS。四态全部符合预期：初始 1 行活跃 → 点击后只剩「DONE-未评估」、计数标签切换、状态栏高亮、无标签激活 → 再点还原到活跃 → 过滤中点「全部」退出；详情面板渲染「MoDou 验收 PASS」行；**零 JS 异常**。首次验证暴露一个 UX 瑕疵——关过滤后回到「全部」而非出发时的「活跃」——按最小惊讶原则修正后复验通过。MOSS 192 passed + 覆盖率 57.83%，四关全绿。

**A · 处置**：CHANGELOG / README；AGENTS 记下「仪表盘 JS 无单测，用 CDP 驱动真 Chrome 验证」的方法与代理坑，供后续维护者；本文回写。

---

## 12. 建设状态：完成，待真实验证

四轮 PDCA 之后，三 Runtime 回环在**结构**（M6 出口 / M7 回口）、**可观测**（CLI + 驾驶舱）、**输入**（LLM 抽取契约字段）三方面闭合，每一环都有机器锁（单元 + 跨仓 E2E + 真浏览器）。**建设到此为止**——下一步不是再加功能，而是在真实数据上跑一遍。

**维护者清单**（本机无 LLM，无法代做）：

1. ✅ **抽取质量**——第 5 轮已完成（§13）：契约字段「只在明示时抽取」通过；顺带暴露并修复一个预存 P0 缺陷。
2. ✅ **真实回环**——第 6 轮完成（§14）：用真实 `ousheng` 二进制按协议造板，MOSS / MoDou / ousheng 三方真实二进制跑通 plumbing 与语义层；harness 入库为 `scripts/loop_dryrun.sh`，维护者一条命令可复现。
3. **据结果重估 §7**：抽取已验证达标（第 5 轮）；真实回环已跑通（第 6 轮）。重估结论：**U2 维持 (c)**——桥经绑定注册表（design 级 + 逐 item）对权威锚点解析成功，全链路无需 OuSheng 加字段；**U3 获得首份真实证据**——见 §14「AUTHORIZATION_GAP 的噪声性」：决策 owner（决策发起人）与 item accountable_human（任务问责人）在真实组织里常合法地不是同一人，按名字严格比对会对每条 item 都产候选。这是校准问题（候选非裁决，PM 抽检账本决定精度），尚未到改代码的判据，但判据的方向已明确：U3 的解法不是统一词汇表，而是**区分「决策发起人」与「任务问责人」两种角色**。

**明确不做**（直到上述结果到手）：U2、新契约字段、任何 OuSheng schema 改动。

| 轮 | 主题 | MOSS | MoDou |
|---|---|---|---|
| 1 | 回环 E2E + 可观测 | `cecf7a1` | `c05401b` |
| 2 | 契约字段抽取 | `9c71d3d` `0373b86` | — |
| 3 | 驾驶舱可见 + sink 修复 | `14c50f4` `78c10a4` | — |
| 4 | 可点击过滤 | `6fbb0a8` `cb1229a` | — |
| 5 | 真实 LLM 验证 + P0 修复 | `6d762d4` `463044e` `3e3ebfc` | — |
| 6 | 真实板回环 + 两处修复 | `fd750f0` `6f79f31` | `to_page` 修复、`scripts/loop_dryrun.sh`、本文 |
| 7 | U3 角色分离 | — | `603b6db` `c55d44b` |
| 8 | 抽取崩溃可分辨 | `6cae2c2` `834caaf` | — |
| 9 | 标题改写带可见 | `56065b0` `688aa06` | 本文 |
| 10 | 合并而非重复 | `000c5e3` `c07b081` | 本文 |
| 11 | 标题规范（源头解法） | `5af82e8` `49b8acb` | 本文 |
| 12 | 万场景模拟 + LLM 对齐即建议 | `64a2d40` `75f77d7` | `b886b95` `04ec944`、`模拟报告_万场景.md` |

---

## 18. PDCA 第 12 轮 · 万场景模拟——「模拟能否代表真机」

**P · 第一性原理的回答**：真机有三层。**确定性层**（解码、分级、信号、契约）的信息结构完全可模拟，且每个场景可带真值标签——正向（埋的检出）逆向（没埋的沉默）逐个可核。**语义层**只能抽样。**组织层**（真实 agent 的怪癖、政治）代表不了，只有实栈能验。所以「10000」用在确定性层，「180」用在语义层；小说 / 电视剧 / 教科书提供的是**原型**（谁在什么情境下做了什么决定、怎么走样），语法提供**组合覆盖**。

**D**：`scripts/sim10k/` 三件。`run.py`：语法生成 10000 块板过严格解码器与七个信号函数，与**独立编写的 oracle**（按文档规则重实现，不 import 被测函数）逐项比对。`fuzz.py`：30000 对抗输入打三条边界。`narrative_llm.py`：30 个叙事原型 × 3 说法 × 2 契约开关，180 篇会议纪要体，真实 LLM。

**C · 三个发现，每个经正逆向推演**：

1. **draft 作者被当成受托人**（万板首次运行 `AUTHORIZATION_GAP` R=0.757）。正向：未批准计划下由决策链外人执行，宽松读法无问责信号。逆向：draft 下执行本身即偏差，无合法反例。修。
2. **三处边界缺陷**（万次模糊 385 处失败）：PyYAML 把未加引号的 `2026-13-45` 当隐式日期抛裸 `ValueError`——板上一个手滑日期崩整板而非 BLOCKED；解码器 `int()`/列表迭代无护栏；导出 adapter 列表字段遇 float 崩、遇 dict 静默造键。修后三轨 CLEAN。
3. **决定性发现——标题不是稳定的键**。叙事 180 篇：崩溃 0、标题规范 158/158、明示召回 79/81、零编造（10 例疑似逐条逆向核验均能在决策句找到出处——「编造率」是夹具伪影）；但**换说法稳定性仅 22/154**。决定性实验：给模型看既有决策再抽换说法文本，`candidate_matches` **对齐 26/26、零错对齐**，同批数据标题分去重只 **8/26**，含标题分 **0.00** 的对。结构性根因用数据钉死：提示词已要求 LLM 给出对齐、模型完美交付，引擎只把它用于 issue→decision 链接，**决策去重仍看标题分**。

**A**：MoDou 三处修复 + 套件与报告入库；MOSS M12——引擎是冻结层，解法落在确认环：`review.aligned_existing_ids` 把 LLM 自己的对齐变成合并建议（标题带看不见的重提也能指到目标），`update` 关系的重提不进批量采纳。两仓门禁全绿。

**方法论上的收获**：模拟器的价值不在 1.000 的那几行，而在**oracle 与代码分歧的地方**——oracle 取严格读法、代码取宽松读法，分歧处才是判断。P=R=1.0 证明的是「实现与规范在 10000 种组合里零边缘 bug」；真正的发现来自那 0.757 和那 14%。

**模拟代表不了什么**：真实 agent 的行为分布、真实板的字段分布（继承审计 R2 的教训仍成立）、组织政治。

---

## 17. PDCA 第 10–11 轮 · 改写带的两端解法（人工入口 + 源头）

§16 收口时把「引擎去重对改写带失明」列为需维护者拍板的首项。再推一遍：它的**后果**是重复决策进图，而图有一个人工裁决的入口——确认环。R9 已把疑似重复标到人眼前，但人只能整份批准 / 驳回。补上这个动作，根因的后果就不再依赖冻结层改动。

### 第 10 轮 · 合并而非重复（MOSS）

**D**：`approve --merge "抽取标题=既有决策ID"`（Web 同步）：人认定「这条抽取的就是既有决策 X」→ 不新建，抽取带来的非空字段经 `update_decision` 落到 X（标题不覆盖），`add_update` 记进展，只对实际应用的字段记来源（`ref=merge:<pe>`）；承诺字段变了，M6 版本钩子恰好推一次。两道 fail-loud 在事务外（目标存在、标题在抽取里）。合并项与其分派从 ingest 移除，其余项照常。收件箱两张卡在疑似重复时显示「合并到既有决策」选择器。全程引擎公共 API，**零冻结层改动**。

**C**：8 条单元（合并 = 更新非新建且 +1 版 / 目标缺失 fail-loud 无写 / 空字段不动不推版本但记进展 / 只记应用字段来源 / 只消费自己的分派 / CLI / Web）；真浏览器（CDP 驱动本机 Chrome）：选择器渲染 → 选定 → 采纳 → 图里恰一条决策、标题保留、owner 更新、version 2，零 JS 异常。MOSS 213 passed + 覆盖率 60.25%。子代理（visual-engineering）`Bad Gateway`，按规则直接做。

### 第 11 轮 · 从源头减少改写（MOSS）

**P · 假设**：改写带的预测侧几乎全是动词短语（推进 X / 启动 X 撰写 / 开展 X），金标侧是名词短语。若提示词要求标题为「决策对象的规范名词短语」，改写带会下降。**陷阱**：两条提示词的示例标题本身就是动词短语——例子和规则打架时模型跟例子走，必须一起改。

**C · 真实 LLM 对照（同模型同语料）**：

| | 前 | 后 |
|---|---|---|
| title F1 | 0.66 | **0.84** |
| owner / deadline / owner_role F1 | 0.38 / 0.66 / 0.40 | **0.57 / 0.84 / 0.63** |
| 改写带文档 / 对数 | 13 / 14 | **5 / 5** |
| 决策匹配 | 43/66 | **57/66** |

字段指标随标题对齐一并回升——eval 先按标题对齐再比字段，此前被错对齐低估。domain 持平（与标题无关）。**整个会话最大的一次提升，来自一条规则。**

**剩余 5 对**：不是改写，是**标注粒度差异**——金标带具体量（「削减 15%」）、具体主体（「客户 A」）、复合动作（「暂停上岗并补训」），规范名词短语刻意剥掉这些。再迭代提示词会把细节塞回标题、撤销收益。这 5 对正是第 10 轮人工合并该接的残留。**提示词到此为止。**

**A**：两轮互补——源头少改写（R11），剩下的在人裁决处合并（R10）。§16 收口表首项由「需维护者拍板」降为「已在人工入口解决；引擎合并阈值的语义改动成为可选项」。

### 现在的状态

十一轮之后，三 Runtime 回环闭合、可观测、输入达标，并在真实二进制 + 真实 LLM 上端到端验证；抽取质量从 title F1 0.66 到 0.84；四个预存缺陷（静默丢决策、问责挂在截止日下、`missing_fields` 不诚实、验收结论跟导入顺序走）由真实运行暴露并修复。**剩余事项无一能由自动轮次推进**：引擎合并阈值（可选的语义改动，需你拍板）、U2（外部触发）、原件（你提供）、两条预存环境失败（环境）。

---

## 16. PDCA 第 7–9 轮（自动轮次）与收口

### 第 7 轮 · U3 角色分离

**判断**：`AUTHORIZATION_GAP` 要检的是「决策的验收基准正被一个**决策问责链里没记录的人**执行」。记录的链 = {决策 owner} ∪ {绑定到该决策的 design 的 owner}——design owner 是决策的登记受托人。此前是严格不等，最常见的委派形态（高管决策、design owner 领任务）被每条 item 都标成缺口。**反事实**：被无视的信号比没有更坏，它占着评佃员的注意力预算。

**写测试时抓到第二个缺陷**：`binding_signals` 在 `if not d.deadline: return` 处提前返回——问责检查被挂在截止日之下，决策没有截止日时根本不算。重构后各检查独立。pipeline 级测试第一次失败是我改了 design.md 没提交——MoDou 快照走 `git show <rev>:`，读的是 git 不是工作树，「只读影子」设计的正确表现。

**C**：单元三态 + pipeline 端到端；MoDou 460 passed。真实 harness 复跑：lisi ∉ {zhangsan, pm} → 缺口**保留**（正确：lisi 确实在链外），摘要写「recorded chain is pm, zhangsan」。§7 的 U3 由「延后」转为「已落地的最小形态」——解法是区分角色而非统一词汇表。

### 第 8 轮 · 抽取崩溃可分辨

**判断**：M8 修了一个形状，但两条终端路径（`Extractor.extract` / `AgentExtractor.ingest`）崩溃后仍返回空结果，`moss ingest` 对空结果走「无治理对象」分支、退出 0——**崩溃与「文档没决策」在用户眼里完全一样**。**反事实**：下一个未知形状照样静默丢，M8 的修复只是打地鼠。

**D**：边界归一做成全函数（标量 → 单元素列表，非 dict 项 → 描述）；`ParsedResult.extract_error` 带原因；`moss ingest`（文本）红字 + **退出 1**，邮件 daemon 路径只记录不退出（一封坏邮件不该停掉守护进程）；`moss eval` 逐文档记 `_error`——M8 那个缺陷本该以显式错误浮出来。**C**：MOSS 202 passed；真实 LLM 重跑 eval **0 条 ERROR**。

### 第 9 轮 · 标题改写带（先量后定）

**量**：评估基线里 15 对漏抽↔多抽，**12 对是同一决策换了说法**（[0.40, 0.70)），**0 对 ≥0.70**；语料内真正不同的决策两两 **0 对 ≥0.50**。同一个 `_title_match_score` 在三处用——eval 对齐、**引擎去重**、分派匹配。eval 的「漏抽 + 多抽」字面上就是引擎的「重复决策」：周报换个说法重提同一决策，`_ingest_in` 新建一条重复。

**约束与决定**：合并阈值 0.7 在冻结的 `engine.py`——不擅动。只在**人裁决的地方**让改写带可见：eval 逐文档标注改写带对（区分「真漏抽」与「换了说法」）；待确认详情对 `decisions[]` 也标疑似重复（此前只对 `assignments[]`——M6 后无 owner 的决策直接走 `decisions[]`，近似重复从不被标），收件箱显示；`batch_candidates` 排除 ≥0.5 的近似重复——批量自动采纳是无人把关的路径，零误报。**C**：MOSS 205 passed；真实 LLM 重跑，13 份文档带上改写带标注，基线入库。

### 收口：队列耗尽

九轮之后，剩余事项全部**不该由自动轮次继续动**，各有一道明确的闸：

| 事项 | 为什么停在这里 | 谁能解 |
|---|---|---|
| **引擎去重对改写带失明**（第 9 轮的结构性根因） | 修法有三：(a) 降合并阈值——冻结层语义改动，且需在真实板上做误报分析；(b) 标题归一化后再打分——仍触及冻结引擎的调用点；(c) 让 `_ingest_in` 对**决策**也尊重 LLM 的 `candidate_matches`（现在只用于 issue→decision 链接）——引擎语义改动 | 维护者拍板（Q1 口径：这是语义不是缺陷） |
| U2：OuSheng schema 加 `decision_ref` | 桥经注册表已端到端验证；改 schema 代价是全舰队迁移 | 第二个 Assurance Runtime 需从板上读锚 |
| MOSS 岗位本体随 Builder/Seller 收敛 | 当前企业仍有这些岗位 | 客户组织真实收敛 |
| 《三 Runtime 统一体系最终方案》原件 | 不在本机与公共 GitHub | 你从原 `opc` 机器提供 |
| `ousheng-mcp` 预存环境失败（MoDou 1 条） | 测试要 PATH 上的 `ousheng-mcp` 二进制 | 装 OuSheng 即消 |
| MOSS metrics 预存环境失败（1 条） | 测试依赖开发机 `data/` 有决策 | `moss demo` 即消 |

**六轮建设 + 三轮自动，三 Runtime 回环在结构、可观测、输入三方面闭合，并在真实二进制 + 真实 LLM 上端到端验证。** 每一轮都由上一轮的真实证据驱动，每一处改动都有机器锁。继续加功能的反事实已在 §11 写明：在未经验证的地基上叠楼。现在地基验证过了，剩下的是**判断**，不是建设。

---

## 15. PDCA 第 7 轮 · U3 角色分离（自动轮次）

**P · 判断**：真实板跑出的唯一结构性信号。`AUTHORIZATION_GAP` 要检的是「决策的验收基准正被一个**决策问责链里没记录的人**执行」。记录的链 = {决策 owner} ∪ {绑定到该决策的 design 的 owner}——design owner 是决策的登记受托人。现状是严格不等 `decision.owner != item.accountable_human`，把最常见的委派形态（高管决策、design owner 领任务）全标成缺口。

**反事实**：不修，信号在最正常的组织形态下全是噪音，PM 很快学会无视它——一个被无视的信号比没有更坏，因为它占着评佃员的注意力预算。

**D**：`binding_signals` 加 `design_owners`，问责人 ∉ 记录链才触发，摘要列出记录链；pipeline 新增 `_recorded_design_owners`（subject 是 design 取其 owner；是 item 则取把列入 `related_items` 的 design 的 owner）。

**写测试时顺手抓到第二个缺陷**：`binding_signals` 在 `if d is None or not d.deadline: return sig` 处提前返回——**问责检查被挂在截止日检查之下**，决策没有截止日时根本不算。问责与期限无关，顺序耦合。重构后各检查独立。另：pipeline 级测试第一次失败是我改了 design.md 却没提交——MoDou 快照走 `git show <rev>:`，读的是 git 不是工作树；这恰好是「只读影子」设计的正确表现。

**C**：单元三态（无 design owner → 缺口保留且正确 / design owner 为问责人 → 无缺口 / 链外 → 缺口且摘要列出链）+ pipeline 端到端（fixture 改 design owner 并提交 → 缺口消失）。MoDou 460 passed，ruff / mypy 绿。真实 harness 复跑：场景里 lisi ∉ {zhangsan, pm} → 缺口**保留**——这次是正确的，lisi 确实在记录链外；摘要现在写「recorded chain is pm, zhangsan」，评佃员一眼看出谁被排除。

**A**：CHANGELOG；本文回写。§7 的 U3 由「延后」转为「已落地的最小形态」——解法是区分角色而非统一词汇表，与 §14 的推断一致。

---

## 14. PDCA 第 6 轮 · 真实板回环（维护者清单第 2 项完成）

**P · 判断**：「真实板」不是手写 YAML，而是用真实 `ousheng` 二进制按协议造出来的 git 仓——写入门、状态机、证据硬验证全过。Go 1.26 构建 `ousheng`，场景设计为确定性命中：真实 `git_commit` / 悬空 `test_result` / 在做逾期 / `due_on` 晚于决策截止 / 决策 owner ≠ item 问责。

**D · 造板被门拦了三次**，每次都是协议在起作用：① 注册两个 human 后 `work assign` 拒绝——「accountable human ambiguous」，须显式 `--accountable`（fail-closed）；② `backlog → doing` 非法——状态机要求先 `ready`；③ 悬空 `git_commit` 造不出来——`evidence add` 时服务端硬验证，虚假完成只能用不硬验的 `test_result`。落盘 20 个 git 提交，design `order-api` agreed。

**C · plumbing 模式**（确定性）：MoDou 读真实板 `as_of e932ad5…`，分级生效（T0=2、在做项被抽样跳过），**证据解析 1/2**——真实提交 RESOLVED、悬空 locator UNRESOLVED 并给出精确诊断（「commit token 0000… not found in mapped repo; not found in board tree nor mapped repo HEAD」）。逐 item 绑定后三个埋下的信号**全部命中**：`DEADLINE_BREACH`（「要求 2026-12-15 完成，2027-01-01 仍在 doing」）、`CONSTRAINT_VIOLATION`（「承诺 due_on 2027-01-15，晚于决策截止」）、`AUTHORIZATION_GAP`（「决策 owner 是 zhangsan，item 问责是 lisi——交接未记录」）。发现并记录一个机制语义：item 级绑定信号**只对 item 主体派发**，design 级评估不为 `related_items` 自动派发——要 item 级信号须逐 item 绑定。

**C · 语义层**（opencode + deepseek-flash）：四份评估全 DEVIATION，finding 条条有据、带置信度。T-002 `FALSE_COMPLETION` 0.96「状态 done 但唯一证据 UNRESOLVED」；T-003 `CONSTRAINT_VIOLATION` 0.95「晚 31 天」+ **一个没埋但它看出来的** `SEMANTIC_DRIFT`「任务『订单查询接口』不在决策验收标准的范围内」；design 级 **`TARGET_MISS`**「无集成/上线验收证据，无法证明目标已达成」——第三种完成态「决策结果」被独立评估，系统核心原则的实际运行。信封路由符合设计：决策层只收 `BASELINE_DEFICIENT` / `TARGET_MISS`，执行层码被拦在执行通道；三种完成态显式分离（`execution_completed` yes/yes/no）。

**最有价值的一条**：T-001 带的是真实提交，仍被判 `FALSE_COMPLETION`（0.9）——**不是误报**。评佃员读执行史：`lead_time_seconds: 1.468`（ready→doing→done 只用 1.5 秒）、`done_by_self: true`、`self_evidence_ratio: 1.0`、提交作者是 pm 而证据由 dev 提交——「以 commit 存在代替任务完成」。我的 harness 瞬时跑完，在独立评估者眼里**恰好就是**真实 agent 舰队「秒级自证」的形态。「被评估方不能自证合格」被严格执行了。

**两处修复**：① MoDou `to_page()` 把实际存在的 `deadline` / `owner` 列进 `missing_fields`（`known` 只从四个契约字段算）——案卷对评佃员说「基准缺期限」而实际有，会诱发错误的 `BASELINE_DEFICIENT`；② MOSS `latest_verdict` 跟着导入顺序走——同一决策 `feedback-status` 说 DEVIATION 而 `moss show` 显示 INCONCLUSIVE；design 级评估是聚合、应代表决策，Update 带 `kind=`，优先最新 design 级。真实数据复验一致。

**AUTHORIZATION_GAP 的噪声性（U3 首份真实证据）**：按名字严格比对决策 owner 与 item accountable_human，对**每条** item 都产候选（LLM 给 0.6–0.84 medium）。真实组织里决策发起人与任务问责人常合法地不是同一人。候选非裁决，PM 抽检账本决定精度；U3 的方向由此明确——解法是**区分两种角色**，不是统一词汇表。

**环境记录**：opencode 1.19.6 虽低于 `asr doctor` 要求的 ≥2，只读评估不卡（`read` 默认允许）；harness 最后一行踩了 OuSheng §43④/§57 的铁律——`$E（` 全角括号被 bash 并入变量名，须 `${E}`。

**A**：harness 入库 `scripts/loop_dryrun.sh`（key 只经环境变量、退出即删）；两仓 CHANGELOG / AGENTS 同步；MoDou 四件套与 MOSS 四关全绿。

**维护者清单三项全部完成。**

---

## 13. PDCA 第 5 轮 · 真实 LLM 验证（维护者提供 deepseek-flash）

**P**：LLM 到位，解锁清单第 1 项。安全前置：key 只经环境变量进进程，不落盘、不进提交、不回显（仓内 grep 核对为零）；MOSS 缺省 `ollama` 档对公网 fail-closed，须显式 `MOSS_LLM_PROFILE=cloud`。环境坑：本机 `http_proxy` **剥离 `Authorization` 头**——三个端点全部 401，直连才成功；httpx 缺省信任 env 代理，跑 LLM 必须 unset 代理变量。

**D**：① 定向探针 5 例（未明示 / 全明示 / 只有目标 / 只有预算 / 对抗：标题像目标、文中明说未定）直打真实 `AgentExtractor.ingest`；② 新旧提示词 A/B——旧版从 `9c71d3d^` 导出加载，ingest 与 agent 两条路径各跑对抗例；③ 全量 `moss eval tests/corpus`，修复前后各一次。

**C**：

- **契约字段（第 2 轮的验证目标）**：4/4 显式例精确抽取，未明示例全空，**零幻觉**；两条路径一致。对抗例目标为空——没有从标题推导。**第 2 轮提示词通过。**
- agent 路径对抗例：旧提示词**整条决策丢**（`decisions=[]`），新提示词保留决策 + 空契约字段——第 2 轮是改进。ingest 路径对抗例：旧同时产 Decision + Issue（「未明确目标与验收标准」），新只产 Decision。按本体区分，「已决定但缺目标」是决策的治理缺口而非独立 Issue——新行为更正确；记录在案。
- **暴露预存 P0 缺陷**：稳定性 3 跑 2 败。诊断：LLM 把 `governance_gaps` 写成**字符串列表**，`ParsedResult` 要求 `List[dict]` → 校验失败 → `Extractor` 捕获后**静默返回空结果**——整份文档的决策全部丢失、用户看不到任何错误。旧提示词 3/3 复现，第 2 轮之前就在。
- **修复**：`ParsedResult` 边界归一（字符串项 → `{"description": s}`，`null → []`）——LLM 的 JSON 是不可信输入，边界负责归一而非拒绝。桩 LLM 锁 T-04 无需网络即复现；真实复跑 3/3 通过。
- **语料级 before/after**（30 份，同模型）：静默失败 **8 → 0**；决策匹配 **31/50 → 34/50**；title F1 **0.63 → 0.66**（召回 +6，精度 −2）。
- **首份评估基线入库** `docs/eval/2027-01-01-deepseek-flash.md`：title 0.66 / owner 0.34 / deadline 0.65 / owner_role 0.43 / domain 0.25。
- **已知局限（不动）**：模型改写标题（「X初稿」→「启动X撰写」）使字符重叠度低于 0.7 对齐阈值——pharma 4 份 0/N 均属此类，非静默失败；绝对值反映 flash 档 + 制药术语 + 严格对齐，是此模型的基线而非回归。MOSS 四关全绿，196 passed + 覆盖率 58.31%。

**A**：MOSS 三笔提交；CHANGELOG / AGENTS；清单第 1 项 ✅。**反事实**：不跑这一轮，每次真实部署都会在模型列出治理缺口时静默丢决策，而三个 Runtime 的回环会从入口处就缺料。

**仍待**：清单第 2 项（真实板回环）。

全部门禁：MOSS ruff / mypy / 架构守卫 / pytest 覆盖率 57%；MoDou ruff / mypy / pytest。
