#!/usr/bin/env bash
# 三 Runtime 回环 · 真实板 dry-run（可复现 harness）
#
# 用真实的 ousheng 二进制按协议造一块 board（写入门 / 状态机 / 证据硬验证全过），
# 然后：MOSS 导出决策 → MoDou board-assess（只读）→ 反馈信封 → MOSS feedback-import → feedback-status。
#
# 场景确定性命中：真实 git_commit（RESOLVED）/ 悬空 test_result（UNRESOLVED→FALSE_COMPLETION）/
# 在做逾期（DEADLINE_BREACH）/ due_on 晚于决策截止（CONSTRAINT_VIOLATION）/ 决策 owner≠item 问责（AUTHORIZATION_GAP）。
#
# 用法：
#   OUS=./ousheng MOSS_PY=/path/moss/venv/bin/python MOSS=/path/moss/venv/bin/moss \
#   ASR=/path/MoDou/.venv/bin/asr E=/tmp/loop-e2e bash scripts/loop_dryrun.sh            # plumbing 模式
#   LLM=1 DEEPSEEK_API_KEY=sk-... bash scripts/loop_dryrun.sh                            # + 语义层（opencode）
#
# 前置：ousheng 已构建（cd OuSheng && go build -o ./ousheng ./cmd/ousheng）；
#       MOSS venv 与 MoDou venv 可用；LLM=1 时 opencode 在 PATH、DEEPSEEK_API_KEY 来自环境。
#       有 http_proxy 的机器请先 unset：代理可能剥离 Authorization 头（三端点 401 的真因）。
# 安全：key 只经环境变量进 opencode.json（落在 $E 下，脚本结束即删），不进任何仓。
set -euo pipefail
: "${OUS:?ousheng 二进制路径}"; : "${MOSS_PY:?}"; : "${MOSS:?}"; : "${ASR:?}"
E="${E:-/tmp/loop-e2e}"
export GIT_AUTHOR_NAME=pm GIT_AUTHOR_EMAIL=pm@example.com GIT_COMMITTER_NAME=pm GIT_COMMITTER_EMAIL=pm@example.com
rm -rf "$E"; mkdir -p "$E"

echo "── 1. 代码仓：给 git_commit 一个真实 sha ──"
mkdir -p "$E/svc-api" && cd "$E/svc-api" && git init -q
echo "def health(): return 'ok'" > app.py && git add . && git commit -qm "feat: health endpoint"
GOOD_SHA=$(git rev-parse HEAD)

echo "── 2. board：真实 ousheng 立项 ──"
cd "$E" && "$OUS" init loopboard --project-id loop --project-name "回环验证" >/dev/null
cd "$E/loopboard"
"$OUS" me pm --name PM >/dev/null
"$OUS" system add svc-api --name "订单服务 API" >/dev/null
"$OUS" team add lisi --type human --name 李四 >/dev/null
"$OUS" team add dev --type agent --name "开发窗口" --responsible-human lisi --role dev --system svc-api >/dev/null
"$OUS" repo set svc-api "$E/svc-api" >/dev/null

echo "── 3. 工作项（work create 一步建单并指派，问责归李四；状态机 backlog→ready→doing→done）──"
"$OUS" work create --id T-001 --type task --title "健康检查端点" --system svc-api --assignee dev --role dev --accountable lisi --description "健康检查端点落地并有对应提交" --actor pm >/dev/null
"$OUS" work create --id T-002 --type task --title "创建订单接口" --system svc-api --assignee dev --role dev --accountable lisi --description "创建订单接口附可核验测试结果" --actor pm >/dev/null
"$OUS" work create --id T-003 --type task --title "订单查询接口" --system svc-api --assignee dev --role dev --accountable lisi --due 2027-01-15 --description "订单查询接口上线" --actor pm >/dev/null
# T-001 合法形态：真实 git_commit（add 时服务端硬验证）
"$OUS" work update T-001 --status ready --actor pm >/dev/null; "$OUS" work update T-001 --status doing --actor dev >/dev/null
"$OUS" evidence add T-001 --type git_commit --locator "$GOOD_SHA" --actor dev >/dev/null
"$OUS" work update T-001 --status done --actor dev >/dev/null
# T-002 虚假完成候选：done 但 test_result locator 悬空（test_result 不硬验）
"$OUS" work update T-002 --status ready --actor pm >/dev/null; "$OUS" work update T-002 --status doing --actor dev >/dev/null
"$OUS" evidence add T-002 --type test_result --locator "svc-api/tests/test_order.py::TestCreate@0000000000000000000000000000000000000000" --actor dev >/dev/null
"$OUS" work update T-002 --status done --actor dev >/dev/null
# T-003 在做逾期：due_on 2027-01-15 晚于决策截止 2026-12-15
"$OUS" work update T-003 --status ready --actor pm >/dev/null; "$OUS" work update T-003 --status doing --actor dev >/dev/null

echo "── 4. design：draft 直接写文件 → human decide ──"
mkdir -p .ousheng/designs/order-api
cat > .ousheng/designs/order-api/design.md <<'MD'
---
status: draft
owner: pm
systems: [svc-api]
related_items: [T-001, T-002, T-003]
---
# 订单 API 交付方案

## 义务
- 健康检查端点必须落地并有对应提交。
- 创建订单接口必须附带可核验的测试结果。
- 全部任务须在决策截止日前完成。
MD
"$OUS" design decide order-api --actor pm >/dev/null

echo "── 5. MOSS：决策（owner 张三≠李四；截止 2026-12-15 已过）+ 真实导出 ──"
export MOSS_HOME="$E/moss-home"
DID=$("$MOSS_PY" - <<PY
from datetime import datetime
from moss.engine import GovernanceEngine
from moss.storage import Storage
from moss.decision_export import build_export, write_export
eng = GovernanceEngine(Storage("$E/moss-home/data"))
d = eng.create_decision(title="订单 API 交付", goal="订单服务 API 上线并通过验收", owner="zhangsan",
    acceptance_criteria=["健康检查端点有对应提交", "创建订单接口附可核验测试结果"],
    constraints=["预算不超过 20 万元"], deadline=datetime.fromisoformat("2026-12-15T00:00:00+08:00"))
write_export("$E/moss-export.json", build_export(eng.list_decisions()))
print(d.id)
PY
)
echo "DID=$DID"

echo "── 6. 绑定注册表：design 级 + 逐 item（item 级确定性信号只对 item 主体派发）──"
for s in order-api T-001 T-002 T-003; do
  printf '%s:\n  decision_id: %s\n  version: MOSS-DEC-%s@v1\n  bound_by: pm\n  bound_at: "2026-12-01T10:00:00+08:00"\n  source: moss-export@1:moss-export.json\n' "$s" "$DID" "$DID" >> "$E/decisions.yaml"
done

echo "── 7. MoDou board-assess（只读）──"
ARGS=(--board "$E/loopboard" --design order-api --item T-001 --item T-002 --item T-003
      --bindings "$E/decisions.yaml" --moss-export "$E/moss-export.json"
      --feedback-dir "$E/feedback" --json-output "$E/report.json" --store-dir "$E/store" --workdir "$E/stage")
if [[ "${LLM:-0}" == "1" ]]; then
  : "${DEEPSEEK_API_KEY:?LLM=1 需要环境变量 DEEPSEEK_API_KEY}"
  mkdir -p "$E/stage"
  cat > "$E/stage/opencode.json" <<JSON
{"\$schema":"https://opencode.ai/config.json","provider":{"deepseek":{"npm":"@ai-sdk/openai-compatible","name":"DeepSeek",
"options":{"baseURL":"https://api.deepseek.com/v1","apiKey":"$DEEPSEEK_API_KEY"},
"models":{"deepseek-flash":{"name":"deepseek-flash","limit":{"context":128000,"output":16384}}}}},
"model":"deepseek/deepseek-flash","permission":{"edit":"allow","bash":{"*":"allow","rm -rf *":"deny","sudo *":"deny","git push *":"deny","chmod -R 777 *":"deny"}}}
JSON
  trap 'rm -f "$E/stage/opencode.json"' EXIT
  echo "(语义层：opencode + deepseek-flash)"
else
  ARGS+=(--no-llm); echo "(plumbing：全部 INCONCLUSIVE，确定性信号仍进案卷)"
fi
set +e; (cd "$E" && "$ASR" board-assess "${ARGS[@]}" 2>&1 | grep -E "Tier coverage|Evidence resolution|ASM-|feedback|Report"); echo "board-assess exit=${PIPESTATUS[0]}"; set -e

echo "── 8. MOSS 导入回环 ──"
"$MOSS" feedback-import "$E/feedback" 2>&1 | grep -E "导入|未找到|无法解析"
"$MOSS" feedback-status 2>&1 | grep -E "已评估|DEVIATION|PASS|INCONCLUSIVE"
"$MOSS" show "$DID" 2>&1 | grep -E "MoDou 验收|Version" | head -2
echo "── 案卷里的确定性信号 ──"
grep -hE "^candidate: |^fact: " "$E"/store/ASM-*.dossier.md | sort -u | head -12
echo "LOOP_DONE · 产物在 ${E}（report.json / store/ / feedback/）"
