# MoDou 最小决策契约 v1

**版本：Draft 1（2026-12-25）**
**性质：MoDou 向 Decision Runtime（MOSS）提出的**最小**消费契约——MoDou 需要什么、以什么形式交付、拿到后怎么用。不要求 MOSS 改内部模型；不共享数据库（统一方案 §3.1）；全部经拉取式文件导出，姿态对称于 `modou/feedback@1` 反馈通道。**
**背景：MOSS 代码现状（2026-12 审计）——Decision 无 goal/验收标准/证据要求/约束字段、无版本化（`update_decision` 原地覆盖）、SQLite 内部库、`export_json` 存在但零调用、CLI `sync` 为 stub。本契约即该缺口的渐进补齐路径。**

---

## 1. 交付形态：`moss-export@1` 文件

MOSS 侧（或运维）将决策导出为一个 JSON/YAML 文件，放入 MoDou 可读位置（建议随决策发布节奏刷新，非常驻）：

```json
{
  "schema_version": "moss-export@1",
  "decisions": [
    {
      "id": "260601",
      "title": "V2.0 周五交付",
      "goal": "完成 V2.0 版本交付",
      "owner": "pm",
      "deadline": "2026-11-27",
      "status": "RUNNING",
      "raw_statement": "周五完成 V2.0 版本交付。研发负责核心功能……",
      "acceptance_criteria": ["三类性能指标均附原始数据来源", "完整测试报告"],
      "evidence_requirements": ["性能指标附原始数据来源"],
      "constraints": ["预算不超过 5 万元"],
      "version": "MOSS-DEC-260601@v2"
    }
  ]
}
```

字段别名容忍：`decision_id`≡`id`、`description`≡`raw_statement`、`decision_version`≡`version`；未知字段忽略（前向兼容）；无 `id` 的条目 fail-loud。机器可读校验由 MoDou 侧 adapter（`asr/adapters/moss`）承担。

**最小字段集（按优先级）**：

| 优先级 | 字段 | MoDou 用途 | 缺失时行为 |
|---|---|---|---|
| P0 | `id` | 绑定与引用锚点 | fail-loud，整份导出拒绝 |
| P0 | `title` / `raw_statement` | 决策语义 + 派生版本哈希 | 可缺；派生版本照常（空串参与哈希） |
| P0 | `owner` | 问责对账（决策 owner vs item accountable_human）→ AUTHORIZATION_GAP 候选 | 无对账 |
| P0 | `deadline` | DEADLINE_BREACH / 期限冲突 → 确定性信号 | 无期限轴 |
| P1 | `version` | 版本对账（绑定版本 ≠ 当前版本 → 基准漂移信号，T18/T19 过渡形态） | 见 §2 派生版本 |
| P1 | `acceptance_criteria[]` | 决策层验收标准，优先级高于 design 义务（D3 基准分层） | 标 `missing_fields`，评佃员按 BASELINE_DEFICIENT 候选处理 |
| P2 | `evidence_requirements[]` / `constraints[]` / `goal` | 证据充分性与约束核验上下文 | 同上 |

## 2. 版本规则（诚实分代）

- **提供了 `version`** → 权威版本，MoDou 原样引用（`version_source: authoritative`），透传进 Assessment/信封，不解释。
- **未提供** → MoDou 派生 `d:<commitment-digest>`，**只哈希承诺字段**（`title/owner/deadline/raw_statement`）；`status/progress/last_update_at` 等易变字段绝不参与——状态流转不得伪装成新版本。派生版本恒标 `version_source: derived`。
- 消费侧采纳政策（对称于反馈通道 D3）：`version_source: derived` 的漂移信号一律人工核验后处置，不自动任何写回。

## 3. 绑定方式：MoDou 侧注册表（不要求 OuSheng/MOSS 加字段）

哪个决策治理哪个 design/item，由 MoDou 本地注册表声明（`.modou/decisions.yaml`，operator 显式维护，全部留痕）：

```yaml
layered-data-dev:
  decision_id: 260601
  version: d:9f2a…            # 绑定时点的版本（漂移检测的基准）
  bound_by: pm
  bound_at: "2026-12-25T10:00:00+08:00"
  source: moss-export@1:…
```

MoDou 行为（已实现，3.5.0）：绑定项获得 `decision/<subject>` 案卷页（注册表声明 + 导出实况 + 确定性信号）；assessment 的 `baseline_refs` 首位插入 `{type: decision, layer: decision}`（决策层优先于执行侧基准）；`scope.decision_binding` 全量留痕。未提供导出文件时注册表声明照跑并显式标注「未对账」——绝不静默。

## 4. MoDou 回给 MOSS 什么

`modou/feedback@1.1` 信封（拉取式）新增：

- `decision: {id, bound_version, resolved_version, version_source, registry_path}` —— 绑定实况与漂移一眼可见；
- `execution_completed`（执行方声明，标注为声明非事实）/ `deliverable_accepted` / `decision_outcome` 三完成态显式分离（统一方案 §3.2）；
- `correlation_id` / `causation_id`（= assessment / reassessment 链，DEP §7.3 命名）；
- `scope_limits`（tier、抽样率、证据解析率——采纳政策的诚实分母）。

## 5. 对 MOSS 侧的三条请求（不涉内部改造）

1. **接出**：任一节奏产出 `moss-export@1` 文件（现成 `export_json` 改个形状即可调用；或运维脚本直查 DB 落文件——只要落的是文件就不算共享库）。
2. **版本化路线确认**：中期在 Decision 模型加 `version` 字段并停止原地覆盖（统一方案 §4.5）；在那之前 MoDou 全程用派生版本过渡。
3. **锚点格式确认**：`decision_ref`（如 `MOSS-DEC-…@vN`）格式由 MOSS 定义，MoDou 三处透传不解释（联测清单 E1）。

## 6. 边界（MoDou 永不做）

不读 MOSS 内部数据库；不修改决策；不把派生版本当权威版本；绑定注册表不覆盖任何权威系统的声明（它是 MoDou 侧的**消费声明**，错误绑定只能产生候选信号，由评佃员与 PM 裁决）。

## 7. 一句话

**MoDou 只要一个文件、六个字段、一个诚实的版本——拿到之前用注册表过渡，拿到之后用事实对账。**
