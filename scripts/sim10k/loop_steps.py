"""时间轴模拟 · 三 Runtime 回环 10000 步（MOSS 引擎进程内 + 导出 / 反馈 / 合并）。

大胆假设：回环跑一万步不崩且不变量不破。每步随机操作后校六条不变量：
I1 version 单调，且恰在承诺字段变化时 +1（影子元组比对）
I2 导出锚点 == MOSS-DEC-<id>@v<version>，deadline 为 YYYY-MM-DD 或 None，正则匹配
I3 latest_verdict == 最新 design 级反馈的结论，否则最新任意（独立重算）
I4 反馈导入幂等：同一目录再导一次 imports==0
I5 feedback-status 的计数 == 从图独立重算
I6 永不抛异常
固定种子。用法：.venv/bin/python scripts/sim10k/loop_steps.py [N]
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from moss import review  # noqa: E402
from moss.decision_export import build_export, decision_ref  # noqa: E402
from moss.engine import GovernanceEngine  # noqa: E402
from moss.feedback_import import acceptance_summary, import_feedback, latest_verdict  # noqa: E402
from moss.models import COMMITMENT_FIELDS, ParsedResult  # noqa: E402
from moss.storage import Storage  # noqa: E402

VERDICTS = ["PASS", "DEVIATION", "INCONCLUSIVE", "BLOCKED"]
GOALS = ["上线", "通过验收", "完成迁移", "恢复服务", "目标 A", "目标 B"]
STATUSES = ["OPEN", "BLOCKED", "RUNNING", "DONE"]
REF_RE = re.compile(r"^MOSS-DEC-[0-9A-Za-z_-]+@v[1-9][0-9]*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def commitment(d) -> tuple:
    return (d.title, d.goal, tuple(d.acceptance_criteria), tuple(d.evidence_requirements),
            tuple(d.constraints), d.owner, d.deadline)


def recompute_latest(eng, did) -> str | None:
    ups = sorted((u for u in eng.graph.updates if u.decision_id == did and u.source == "modou"),
                 key=lambda u: u.created_at, reverse=True)
    any_v = None
    for u in ups:
        m = re.search(r"\bdeliverable=(\S+)", u.content)
        k = re.search(r"\bkind=(\S+)", u.content)
        if not m:
            continue
        if k and k.group(1) == "design":
            return m.group(1)
        any_v = any_v or m.group(1)
    return any_v


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("n", nargs="?", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=20270102)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    violations: dict[str, int] = {}
    with tempfile.TemporaryDirectory(prefix="loop-steps-") as t:
        root = Path(t)
        eng = GovernanceEngine(Storage(str(root / "data")))
        ids = [eng.create_decision(title=f"决策 {i}", goal=GOALS[i % len(GOALS)]).id for i in range(6)]
        fb_ids = [f"FB-{i:05d}" for i in range(40)]
        for step in range(a.n):
            op = rng.random()
            try:
                did = rng.choice(ids)
                d = eng.get_decision(did)
                before = commitment(d)
                v_before = d.version   # d 就地变更，版本号须先快照
                if op < 0.20:      # 承诺字段更新
                    field = rng.choice(list(COMMITMENT_FIELDS[1:5]) + ["title", "owner", "deadline"])
                    value = {"deadline": datetime.fromisoformat(rng.choice(["2026-12-15", "2027-06-01"]) + "T00:00:00+08:00"),
                             "acceptance_criteria": [rng.choice(GOALS)], "evidence_requirements": [rng.choice(GOALS)],
                             "constraints": [rng.choice(GOALS)]}.get(field, rng.choice(GOALS))
                    eng.update_decision(did, **{field: value})
                elif op < 0.40:    # 执行态更新（不得推版本）
                    if rng.random() < 0.5:
                        s = rng.choice(STATUSES)
                        try:
                            eng.transition_status(did, s)
                        except ValueError:
                            pass
                    else:
                        eng.update_decision(did, progress=rng.choice([0.0, 0.3, 0.6]), risk_level=rng.choice(["LOW", "MEDIUM", "HIGH"]))
                elif op < 0.45:
                    eng.add_update(did, "进展说明", source="cli")
                elif op < 0.60:    # 导出 + 锚点校验
                    doc = build_export(eng.list_decisions())
                    for e in doc["decisions"]:
                        x = eng.get_decision(e["id"])
                        if e["version"] != decision_ref(x) or not REF_RE.match(e["version"]) or \
                                (e["deadline"] is not None and not DATE_RE.match(e["deadline"])):
                            violations["I2_export_anchor"] = violations.get("I2_export_anchor", 0) + 1
                elif op < 0.90:    # 反馈：乱序 / 重复 / 重评 / design 与 item 混合
                    fb = root / "fb"
                    fb.mkdir(exist_ok=True)
                    for f in fb.glob("*.json"):
                        f.unlink()
                    for _ in range(rng.randint(1, 3)):
                        env = {"schema_version": "modou/feedback@1.1", "feedback_id": rng.choice(fb_ids),
                               "kind": rng.choice(["design", "item", "item"]), "deliverable_accepted": rng.choice(VERDICTS),
                               "decision": {"id": rng.choice(ids)}, "correlation_id": "ASM-x", "decision_findings": []}
                        (fb / f"{env['feedback_id']}.json").write_text(json.dumps(env), encoding="utf-8")
                    import_feedback(eng, fb)
                    if rng.random() < 0.3:   # 幂等：同目录再导
                        rep = import_feedback(eng, fb)
                        if rep.imported != 0:
                            violations["I4_idempotent"] = violations.get("I4_idempotent", 0) + 1
                elif op < 0.95:    # 合并（确认环）
                    pe, _ = review.submit_pending(eng.storage, f"周报 {step}", ParsedResult(
                        decisions=[{"title": f"重提 {step}", "goal": rng.choice(GOALS)}]), source="cli")
                    review.approve_pending(eng, eng.storage, pe, {}, actor="pm", merges={f"重提 {step}": did})
                else:              # 批量重导历史目录（全重复）
                    fb = root / "fb"
                    if fb.exists():
                        import_feedback(eng, fb)
                # ── 不变量 ──
                after = commitment(eng.get_decision(did))
                v_after = eng.get_decision(did).version
                if (before != after) != (v_after > v_before):
                    violations["I1_version_tracks_commitment"] = violations.get("I1_version_tracks_commitment", 0) + 1
                if v_after < v_before:
                    violations["I1_version_monotonic"] = violations.get("I1_version_monotonic", 0) + 1
                for x in ids:
                    if latest_verdict(eng, x) != recompute_latest(eng, x):
                        violations["I3_latest_verdict"] = violations.get("I3_latest_verdict", 0) + 1
                s = acceptance_summary(eng)
                modou_by_decision = {u.decision_id for u in eng.graph.updates if u.source == "modou"}
                if s.assessed != len(modou_by_decision) or s.unassessed != len(ids) - len(modou_by_decision):
                    violations["I5_summary_counts"] = violations.get("I5_summary_counts", 0) + 1
            except Exception as e:
                violations["I6_exception"] = violations.get("I6_exception", 0) + 1
                if violations["I6_exception"] <= 3:
                    print(f"  !! step {step} op={op:.2f}: {type(e).__name__}: {str(e)[:120]}")
    final = {d.id: (d.version, latest_verdict(eng, d.id)) for d in eng.list_decisions()}
    print(f"steps={a.n}  decisions={len(eng.graph.decisions)}  updates={len(eng.graph.updates)}")
    print(f"  final (version, latest_verdict): {json.dumps(final, ensure_ascii=False)}")
    print("  violations:", json.dumps(violations) if violations else "NONE")
    return 0 if not violations else 1


if __name__ == "__main__":
    raise SystemExit(main())
