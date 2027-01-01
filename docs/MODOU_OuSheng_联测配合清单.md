# MODOU × OuSheng 联测配合清单

**版本**：Draft 2（2026-12-25；Draft 1 为 2026-11-21）
**背景**：MoDou 侧已完成 12 场景 × 5-10 轮端到端模拟测试（确定性链路，见《模拟测试报告》），四条硬约束与退出码契约在合成 board + fake MCP 上全部验证通过。Draft 2 依据 OuSheng/MOSS 代码核验（`wth` @528bd464 cli 0.3.7、`opc/src/moss` @3882943）与真实板只读探针（tide-datax 242 项）更新：A2/A4/B3/B4/C1 降级或自解，新增写回发布与预检事项。逐项依据见《MODOU 继承审计与 P5-P9 开发计划》§7。

---

## A. 立即需要（联测阻塞项）

| # | 事项 | 说明 | 验证目标 |
|---|---|---|---|
| A1 | **只读 board 克隆访问** | 提供生产 board 仓库的只读克隆方式（git remote + 只读凭据或匿名 http）。MoDou 巡检（board-watch）需要 `git fetch` 权限，永不 push | S5/S9 快照锚定与巡检在真实 board 上复验 |
| A2 | ~~`ousheng-mcp` 真实服务端~~（**降级为复验项**） | MoDou 写回契约已经 **OuSheng 代码级核验兼容**（`cmd/mcp/v03.go`：`create_work_item` 收 `path/id/type/title/system/target_version/assignee/acting_role/accountable_human/detected_by/depends_on/actor`，无 description 参数；`add_evidence` 收 `type/locator/source/result/note/expect/actor`；MoDou 发送的是其子集）。剩余工作仅为真服务端硬门（identity/CAS/状态机）下复验一次 | S8 写回闭环真机复验 |
| A3 | **注册 `modou` actor 并授权（P3 生产前置）** | 须 `type: agent` + `responsible_human`（OuSheng `validate.go:206-208` 对 agent 强制）；`detected_by` 须为已注册 actor；MoDou 每次调用显式传 `actor=modou`（不依赖 `.ousheng/me` 兜底） | 写回闭环生产启用判定 |
| A4 | ~~system → git repo 映射~~（**自解，关闭**） | 映射约定即板上工作树 `.ousheng/repos.yaml`（machine-local、git-ignored，OuSheng 自身用它校验 `git_commit` 证据）。MoDou 3.4.0 起自动读取 + `--repo-map` 覆盖；真实板实测 `git_commit` 证据解析 **135/135**（此前 0）。仅需巡检机上该文件指向的本地 clone 存在 | 证据 locator 解析率、EVIDENCE_GAP 误报率下降 |

## B. 联测场景约定（建议排期）

| # | 场景 | OuSheng 侧配合 | MoDou 侧就绪 |
|---|---|---|---|
| B1 | 影子评估全量跑（1 个真实 design + 其全部 items） | 指定一个已 decided 的 design 与目标 rev；提供该 design 的判定基准背景 | ✅ board-assess 就绪（含 activity 执行史页与 design 拍板溯源，3.4.0） |
| B2 | T1 抽样率联调（0.1/0.3/0.5 对照） | 无需配合（读 board）。抽样仍为 `random.sample` 非确定，如需按 id 排序的确定性抽样请反馈 | ✅ 就绪 |
| B3 | ~~与 `converge` 输出的交叉对账~~（**格式确认，关闭疑问**） | converge 首行 `CONVERGED/IN_PROGRESS/BLOCKED` + `- `/`! ` 行 + `cycle:` 行，与 `xcheck.py` 解析兼容（`cycle:` 行被忽略）。仍欢迎提供样例文件做金样对账 | ✅ 代码就绪 |
| B4 | ~~cruise 模式驱动 MoDou~~（**降级**） | `cruise-loop.sh` 对非零退出仅记日志、继续下一轮——cruise 不按 0/1/2 分支重试。MoDou 契约不变，cruise 侧无需专门处理；last-run.json 仍为非阻塞信号 | ✅ 契约已全量验证（S12） |
| B5 | work-item 描述 → spec YAML 投影 | OuSheng WorkItem 无结构化验收字段（验收标准写在 `description` 自由文本，`workitem.go:73-76`）；最小投影 `goal` + `acceptance_criteria[]` 维持 | ✅ 投影器就绪 |
| B6 | PM 抽检节奏（precision 账本） | **注意分代**：3.4.0 起账本只认 `content-v1` 指纹方案的标记，Draft 1 期间的 21 条旧标记已自动失效——需按新指纹重标满 n≥20 才能过 precision 门（≥0.8） | ✅ board-mark 就绪（自动盖方案戳） |
| B7 | 纠偏项生命周期对账 | MoDou 创建的纠偏项一律进 backlog（MD-9xx 编号，`id` 由调用方给定——请确认该编号段不与 Fleet 冲突）。**板上只放指针不放 LLM 自由文本（T10）**：详情用 `asr assessment-show --assessment <ASM>.json> --fingerprint <fp>` 解析；纠偏项状态（OPEN/CLOSED/SUPERSEDED）由 MoDou 从板面派生（`detected_by: modou` + 指针证据），PM 关闭即自动 CLOSED | ✅ 写回幂等/at-most-once/碰撞不认领/板权威对账已验证（S8） |
| B8 | board-watch 常驻部署 | 可常驻主机/容器、fetch 凭据、告警接点不变；建议先 `--once` cron 模式联调 | ✅ cycle 隔离/趋势就绪（S9） |

## C. 已发现的契约层差异（需双方确认）

1. **`asr run` 环境错误分类**（低优先级，cruise 不按退出码分支——见 B4）：LLM endpoint 不可达时收敛插件退出码 1 而非 2。是否加「连续 N 次 opencode 故障升级为环境错误」由双方拍板。
2. **board-calibrate 无 LLM 环境的耗时**：校准跑完整管线，LLM 不可用时每个 dossier 串行等待 opencode 失败。联测环境需稳定 LLM endpoint（OpenAI 兼容，`opencode.json` 配置即可），或先跑 `--no-llm` plumbing 档验收确定性链路。
3. **schema_version 兼容**：当前支持 work schema_version=2（OuSheng 代码同版本，严格解码，未知顶层键拒绝）。v3 计划请提前同步（MoDou fail-loud：未知版本直接 BLOCKED，已验证 S10）。

## C2. 写回发布与预检（Draft 2 新增，MoDou 3.4.0 已实现）

- **push 责任方**：MoDou `board-writeback --push` 以 board 协作凭据直推（`pull --rebase → push`，绝不 force、失败绝不重建）——集成方案 §3.3/§3.4 的既定设计。若 PM 希望代收本地 commit 自行 push，用 `--execute` 不带 `--push` 即可。**请确认默认走 MoDou 直推。**
- **写前预检**（MoDou 侧强制，不满足即 exit 2）：attached branch、tracked 文件干净、`.ousheng/` 下无 untracked（OuSheng 写门单次 `git add .ousheng` 会卷走未提交改动）、`--push` 时本地不得领先 origin。**请 Fleet 各席位注意：可写克隆不要留未提交改动，否则 MoDou 写回会拒绝执行。**
- **MCP 单次 commit 语义**：`create_work_item` 落账即 commit（不 push）；create 强制 `status=backlog`、`revision=1`、已存在即 `ErrExists`——与 MoDou at-most-once 策略吻合。

## D. 联测环境基线（MoDou 侧已固定）

- 退出码契约：`assess`/`run`/`board-*` 全部 0/1/2（S12 十项全验）
- 快照锚定：`--as-of HEAD` 自动解析为 sha 落档（S5 发现 #3 已修复）
- 评估只读纪律：全程不写 board；写回仅经 MCP + 校准达标 + PM 授权三前置
- 模拟测试报告见《MODOU_模拟测试报告_12场景84轮.md》；驱动脚本 `/tmp/modou-simlab/run_sim.py` 未及收编即被系统清理——12 场景断言已内化为仓内回归测试（报告正文所列各项发现均有对应测试），验收口径以仓内测试为准

## E. MOSS 集成（3.2.0 起，决策反馈通道）

MoDou → MOSS 为**拉取式文件契约**（`modou/feedback@1` 信封，`--feedback-dir`
落盘，默认 `.modou/feedback/`）。MOSS 侧需要：

| # | 事项 | 说明 |
|---|---|---|
| E1 | ~~`decision_ref` 编码格式~~（**已定稿**，MOSS M6 dev） | `MOSS-DEC-<id>@v<n>`，正则 `^MOSS-DEC-[0-9A-Za-z_-]+@v[1-9][0-9]*$`（`moss.decision_export.DECISION_REF_RE`）；MoDou 全程透传不解释，出现在 spec YAML / Assessment / 信封三处 |
| E2 | 拉取节奏与游标策略 | 建议决策评估触发时拉取（非常驻轮询）；信封文件名 `FB-*.json` 时间戳有序，目录扫描即游标 |
| E3 | 采纳策略 | `INCONCLUSIVE` 与置信度 SHADOW 期的反馈建议一律人工核验（与「证据不足不默认 PASS」对称）；`reassessment_of` 链用于原地更新；**派生版本（`version_source: derived`）的漂移信号同此政策** |
| E4 | 消费粒度 | L0 退出码（0/1/2）→ L1 反馈信封（主消费面，v1.1：三完成态 + correlation/causation + scope_limits）→ L2 Assessment 存档（审计证据链下钻） |
| E5 | 规格质量反馈闭环确认 | 收到 `BASELINE_DEFICIENT`/`SPEC_INCOMPLETE` 后由 MOSS 修订决策/验收标准，经 OuSheng 重走执行 → MoDou 复验（`--reassess-of`） |
| E6 | ~~`moss-export@1` 决策导出~~（**已接出**，MOSS M6 dev） | `moss export-decisions [--out F] [--id ID]… [--status S]`：原子落盘或 stdout，`--id` 不存在退出 1；每条带权威 `version`（MoDou `version_source` 由 derived 翻为 authoritative）、`deadline` 严格 `YYYY-MM-DD`、缺失字段诚实 `null` / `[]`。消费侧契约锁：`tests/test_moss_adapter_contract.py` + `tests/fixtures/moss-export@1.json`（MOSS 真实写路径产出）。本地绑定注册表（`--bindings`）仍是未接出环境的过渡 |
| E7 | **反馈已被 MOSS 消费**（MOSS M7 dev）——回环闭合 | `moss feedback-import <dir>` 扫 `--feedback-dir` 的 `FB-*.json`，按 `decision.id` 匹配，落为决策上 `source=modou` 的 Update——**不改 status/progress/risk**（决策 owner 声明 DONE、MoDou 独立评估，分歧即信号）；`feedback_id` 幂等；未匹配 / 坏文件退出 1。E2「拉取节奏 = 目录扫描即游标」由此落地。推演见《三 Runtime 统一体系 · 第一性原理评估》U1 |

三流分流说明（3.4.0 起为**路由表**）：`BASELINE_DEFICIENT`/`SPEC_INCOMPLETE`
仅进决策通道（不建执行工单）；**`TARGET_MISS` 双路由**——信封 outcome 信号照送
MOSS，同时保持执行写回资格（缺端到端联合证据是执行方可补的缺口）。

---

**联系**：将本清单转给 OuSheng/MOSS 侧后，联测排期建议按 A1/A3（阻塞项）→ B1/B6/B7（核心链路与账本重标）→ B8（生产启用）→ C2 确认（push 责任）→ E（决策反馈）顺序推进。
