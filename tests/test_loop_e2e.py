"""跨仓 E2E：三 Runtime 回环在一个进程里跑通（MOSS ⇄ MoDou 真实代码）。

承接 docs/三Runtime统一体系_第一性原理评估.md 的回环：MOSS 导出 → MoDou 消费 →
MoDou 产反馈 → MOSS 导入。此前三处交接各有单元测试，但没有任何测试让 MOSS 的真实产出被
MoDou 的真实代码消费再回到 MOSS——零 E2E 覆盖的回环等于未闭合。

前置：MOSS 与 asr-runtime 装在同一个 venv（`pip install -e ../MOSS`）；缺 MOSS 则跳过而非失败。
"""
from __future__ import annotations

from datetime import datetime

import pytest

from asr.adapters.moss import load_export
from asr.assurance.decision_feedback import build_feedback, write_feedback


def test_loop_moss_export_to_modou_feedback_to_moss_import(tmp_path):
    pytest.importorskip("moss", reason="MOSS 未装进本 venv（pip install -e ../MOSS）")
    from moss.decision_export import build_export, write_export
    from moss.engine import GovernanceEngine
    from moss.feedback_import import SOURCE, import_feedback
    from moss.storage import Storage

    # ① MOSS：决策带契约字段，经真实审计钩子推到 v2，真实导出
    eng = GovernanceEngine(Storage(str(tmp_path / "moss")))
    d = eng.create_decision(
        title="V2.0 周五交付",
        goal="完成 V2.0 版本交付",
        owner="pm",
        deadline=datetime.fromisoformat("2026-11-27T00:00:00+08:00"),
        acceptance_criteria=["三类性能指标均附原始数据来源"],
    )
    eng.update_decision(d.id, constraints=["预算不超过 5 万元"])
    export_path = write_export(
        tmp_path / "out" / "moss-export@1.json", build_export(eng.list_decisions())
    )

    # ② MoDou：adapter 消费真实导出，拿到权威版本锚点
    rec = load_export(export_path)[d.id]
    anchor = rec.version
    assert anchor == f"MOSS-DEC-{d.id}@v2"
    assert rec.version_source == "authoritative"
    assert rec.constraints == ["预算不超过 5 万元"]

    # ③ MoDou：用真实 build_feedback / write_feedback 产一封 DEVIATION 反馈
    fb_dir = tmp_path / "feedback"
    env = build_feedback(
        assessment_id="ASM-E2E-0001",
        subject="T-042",
        status="DEVIATION",
        findings=[{"code": "BASELINE_DEFICIENT", "severity": "HIGH", "message": "验收标准过泛"}],
        decision_ref=anchor,
        decision_binding={
            "id": d.id, "bound_version": anchor, "resolved_version": anchor,
            "version_source": "authoritative", "registry_path": ".modou/decisions.yaml",
        },
        execution_completed="yes",
        decision_outcome="TARGET_MISS",
    )
    write_feedback(env, fb_dir)

    # ④ MOSS：导入，反馈落在同一条决策上；决策本身不动（信息不是裁决）
    before = eng.get_decision(d.id)
    report = import_feedback(eng, fb_dir)
    after = eng.get_decision(d.id)

    assert (report.imported, report.unmatched, report.invalid) == (1, (), ())
    (u,) = eng.get_updates(d.id)
    assert u.source == SOURCE
    assert f"fb={env.feedback_id}" in u.content
    assert "deliverable=DEVIATION" in u.content
    assert "findings=BASELINE_DEFICIENT" in u.content
    assert (after.version, after.status, after.progress, after.risk_level) == (
        before.version, before.status, before.progress, before.risk_level
    )
