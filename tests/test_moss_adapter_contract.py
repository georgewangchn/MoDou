"""跨仓契约锁：MoDou adapter 消费 MOSS `moss export-decisions` 的真实产出。

fixture 由 MOSS dev@0262b6a 的真实写路径产出：GovernanceEngine.create_decision →
update_decision 经审计钩子把承诺版本推到 v2 → decision_export.build_export。仅 generated_at
钉为固定值以便 diff。MOSS 侧改动导出形状而未经此测试，即视为契约破坏。
"""
from pathlib import Path

from asr.adapters.moss import EXPORT_SCHEMA, load_export

FIXTURE = Path(__file__).parent / "fixtures" / "moss-export@1.json"


def test_real_moss_export_loads_with_authoritative_version():
    records = load_export(FIXTURE)

    assert set(records) == {"270001", "270002"}
    full = records["270001"]
    assert full.version == "MOSS-DEC-270001@v2"
    assert full.version_source == "authoritative"       # 不再是 derived
    assert full.provenance.startswith(f"{EXPORT_SCHEMA}:")
    assert full.deadline == "2026-11-27"               # YYYY-MM-DD 原样透传
    assert full.goal == "完成 V2.0 版本交付"
    assert full.owner == "pm"
    assert full.acceptance_criteria == ["三类性能指标均附原始数据来源", "完整测试报告"]
    assert full.evidence_requirements == ["性能指标附原始数据来源"]
    assert full.constraints == ["预算不超过 5 万元", "不改动对外接口"]


def test_bare_entry_reports_missing_fields_honestly():
    bare = load_export(FIXTURE)["270002"]

    assert bare.version == "MOSS-DEC-270002@v1"
    assert bare.version_source == "authoritative"
    assert bare.goal == "" and bare.deadline == "" and bare.owner == ""
    assert bare.acceptance_criteria == [] and bare.constraints == []
    assert bare.available_fields == ["status", "title"]
    assert bare.field_warnings == []


def test_toplevel_metadata_is_tolerated():
    # generated_at / generator 是 MOSS 侧顶层元数据，adapter 只读 schema_version 与 decisions
    data = load_export(FIXTURE)
    assert len(data) == 2


def test_list_field_given_scalar_or_dict_is_coerced_not_crashed(tmp_path):
    """万次模糊暴露：列表字段给成 float/bool/int → TypeError not iterable；给成 dict → 静默迭代键。
    边界归一：非列表一律包成单元素 [str(v)]，与 MOSS 的 as_str_list 对称；永不崩、永不静默造键。"""
    import json
    p = tmp_path / "x.json"
    p.write_text(json.dumps({"schema_version": "moss-export@1", "decisions": [
        {"id": "a", "constraints": 3.14}, {"id": "b", "acceptance_criteria": {"k": "v"}},
        {"id": "c", "evidence_requirements": False}]}), encoding="utf-8")

    recs = load_export(p)

    assert recs["a"].constraints == ["3.14"]
    assert recs["b"].acceptance_criteria == ["{'k': 'v'}"]
    assert recs["c"].evidence_requirements == []   # 假值 → []，同 MOSS as_str_list
