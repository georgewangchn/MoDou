"""P7 decision-binding tests: MOSS export adapter, binding registry,
deterministic decision signals, per-subject binding, envelope v1.1.

The unified scheme's T18/T19 (decision version changes under tasks) cannot
wait for a Decision Runtime that has no versioning — the binding registry
records the version at binding time and any drift against the export
becomes a deterministic, citable fact.
"""
import asyncio
import json
from pathlib import Path
from unittest.mock import patch

import pytest

from asr.adapters.moss import EXPORT_SCHEMA, ExportError, load_export
from asr.assurance.binding import (
    BindingError,
    binding_signals,
    load_bindings,
    render_decision_page,
    resolve_binding,
)
from asr.assurance.board_model import WorkItem
from tests.board_fixture import build_board


# ── moss-export@1 adapter ───────────────────────────────────────────────────
def _write_export(path: Path, decisions: list[dict]) -> Path:
    path.write_text(json.dumps(
        {"schema_version": EXPORT_SCHEMA, "decisions": decisions},
        ensure_ascii=False, indent=2))
    return path


def test_moss_export_derives_version_from_commitment_fields(tmp_path):
    exp = _write_export(tmp_path / "export.json", [{
        "id": "260601", "title": "V2.0 周五交付", "owner": "pm",
        "deadline": "2026-11-27", "raw_statement": "周五完成 V2.0 版本交付",
        "status": "RUNNING", "goal": "V2.0",
    }])
    ds = load_export(exp)
    d = ds["260601"]
    assert d.version.startswith("d:") and d.version_source == "derived"
    v1 = d.version
    # execution-state churn must NOT look like a new version
    _write_export(exp, [{
        "id": "260601", "title": "V2.0 周五交付", "owner": "pm",
        "deadline": "2026-11-27", "raw_statement": "周五完成 V2.0 版本交付",
        "status": "DONE", "goal": "V2.0",
    }])
    assert load_export(exp)["260601"].version == v1
    # …but a commitment change must
    _write_export(exp, [{
        "id": "260601", "title": "V2.0 周五交付", "owner": "pm",
        "deadline": "2026-12-04", "raw_statement": "周五完成 V2.0 版本交付",
        "status": "DONE", "goal": "V2.0",
    }])
    assert load_export(exp)["260601"].version != v1


def test_moss_export_authoritative_version_passthrough(tmp_path):
    exp = _write_export(tmp_path / "e.json", [{
        "id": "D-1", "title": "t", "version": "MOSS-DEC-1@v3"}])
    d = load_export(exp)["D-1"]
    assert d.version == "MOSS-DEC-1@v3" and d.version_source == "authoritative"


def test_moss_export_fails_loud(tmp_path):
    with pytest.raises(ExportError, match="not found"):
        load_export(tmp_path / "nope.json")
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"schema_version": "moss-export@9",
                               "decisions": []}))
    with pytest.raises(ExportError, match="unsupported export"):
        load_export(bad)
    no_id = _write_export(tmp_path / "noid.json", [{"title": "x"}])
    with pytest.raises(ExportError, match="without id"):
        load_export(no_id)


# ── binding registry + deterministic signals ─────────────────────────────────
def _registry(base, entries: dict, name: str = "decisions.yaml") -> Path:
    p = Path(base) / name
    p.write_text(json.dumps(entries, ensure_ascii=False, indent=2))
    return p


def test_binding_registry_validation(tmp_path):
    good = _registry(tmp_path, {"T-101": {"decision_id": "D-1", "version": "d:abc",
                                          "bound_by": "pm"}})
    assert "T-101" in load_bindings(good)
    bad = _registry(tmp_path, {"T-101": {"decision_id": "D-1"}}, name="bad.yaml")
    with pytest.raises(BindingError, match="version"):
        load_bindings(bad)
    with pytest.raises(BindingError, match="not found"):
        load_bindings(tmp_path / "missing.yaml")


def test_version_drift_is_a_deterministic_fact(tmp_path):
    """T18/T19 interim: the bound decision moved since binding — the task
    may execute against a superseded acceptance basis."""
    exp = _write_export(tmp_path / "e.json", [{
        "id": "D-1", "title": "t", "owner": "pm", "deadline": "2026-12-04",
        "raw_statement": "s2"}])
    decisions = load_export(exp)
    reg = _registry(tmp_path, {"T-101": {"decision_id": "D-1",
                                         "version": "d:old"}})
    b = resolve_binding(load_bindings(reg)["T-101"], "T-101", reg, decisions)
    sigs = binding_signals(b)
    assert [s.code for s in sigs] == ["BASELINE_DEFICIENT"]
    assert "acceptance basis moved under the task" in sigs[0].summary


def test_deadline_owner_and_due_conflict_signals(tmp_path):
    exp = _write_export(tmp_path / "e.json", [{
        "id": "D-1", "title": "t", "owner": "george", "deadline": "2026-11-27",
        "raw_statement": "s"}])
    decisions = load_export(exp)
    reg = _registry(tmp_path, {"T-101": {"decision_id": "D-1",
                                         "version": decisions["D-1"].version}})
    entry = load_bindings(reg)["T-101"]
    b = resolve_binding(entry, "T-101", reg, decisions)
    assert binding_signals(b) == []       # bound version current → no drift

    item = WorkItem(id="T-101", path="work/T-101.yaml", status="doing",
                    due_on="2026-12-31", accountable_human="pm")
    sigs = binding_signals(b, item=item, today="2026-12-25")
    codes = {s.code for s in sigs}
    assert codes == {"DEADLINE_BREACH", "CONSTRAINT_VIOLATION", "AUTHORIZATION_GAP"}
    assert any("later than decision" in s.summary for s in sigs)
    assert any("handoff unrecorded" in s.summary for s in sigs)

    done = WorkItem(id="T-101", path="work/T-101.yaml", status="done",
                    due_on="2026-11-20", accountable_human="george")
    assert binding_signals(b, item=done, today="2026-12-25") == []


def test_unresolvable_binding_is_honest_not_silent(tmp_path):
    reg = _registry(tmp_path, {"T-101": {"decision_id": "GONE",
                                         "version": "d:x"}})
    b = resolve_binding(load_bindings(reg)["T-101"], "T-101", reg, {})
    assert b.decision is None
    assert "not present in the provided export" in b.resolution_note
    page = render_decision_page(b, binding_signals(b))
    assert "resolution_note" in page and "GONE" in page


# ── pipeline integration ─────────────────────────────────────────────────────
async def _fake(dossier, workdir):
    from asr.assurance.assessor import parse_assessor_output
    text = ("VERDICT:\nall_clear: yes\ninsufficient: no\nbaseline: ok\n"
            "obligations: 4\ncovered: 4\nseam: proven\noutcome: proven\n")
    return parse_assessor_output(text, dossier.kind)


def test_pipeline_injects_decision_page_and_baseline(tmp_path):
    from asr.assurance.pipeline import run_board_assessment
    from asr.assurance.store import AssessmentStore

    board = build_board(tmp_path / "b")
    exp = _write_export(tmp_path / "e.json", [{
        "id": "D-1", "title": "分层开发决策", "owner": "data",
        "deadline": "2026-12-31", "raw_statement": "决定分层开发",
        "goal": "分层交付",
        "acceptance_criteria": ["三系统端到端联合测试通过"]}])
    decisions = load_export(exp)
    reg = _registry(tmp_path, {"layered": {
        "decision_id": "D-1", "version": decisions["D-1"].version,
        "bound_by": "pm", "bound_at": "2026-12-25T00:00:00+08:00"}})

    store = AssessmentStore(tmp_path / "s")
    with patch("asr.assurance.pipeline.assess_dossier", side_effect=_fake):
        report = asyncio.run(run_board_assessment(
            board_dir=board, no_llm=False, store=store,
            bindings_file=reg, decision_export=exp))
    a = next(a for a in report.assessments if a.subject == "layered")
    assert "decision/layered" in a.scope["dossier_pages"]
    assert a.scope["decision_binding"]["decision_id"] == "D-1"
    assert a.baseline_refs[0]["type"] == "decision" \
        and a.baseline_refs[0]["layer"] == "decision"
    # drift-free binding → no signals on the page
    data = json.loads((tmp_path / "s" / f"{a.assessment_id}.json").read_text())
    assert "signal" not in json.dumps(data["scope"]["dossier_pages"])


def test_pipeline_rejects_global_decision_ref_across_subjects(tmp_path):
    from asr.assurance.pipeline import run_board_assessment

    board = build_board(tmp_path / "b")
    with pytest.raises(ValueError, match="exactly one subject"):
        asyncio.run(run_board_assessment(
            board_dir=board, no_llm=True,
            decision_ref="MOSS-DEC-1@v1",
            items=["BUG-201"], sample_rate=1.0))   # design + item = 2 subjects


def test_pipeline_blocks_on_bad_export(tmp_path):
    from asr.assurance.pipeline import run_board_assessment

    board = build_board(tmp_path / "b")
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"schema_version": "moss-export@9",
                               "decisions": []}))
    reg = _registry(tmp_path, {"layered": {"decision_id": "D-1",
                                           "version": "d:x"}})
    with pytest.raises(ValueError, match="decision export"):
        asyncio.run(run_board_assessment(
            board_dir=board, no_llm=True, store=None,
            bindings_file=reg, decision_export=bad))


# ── envelope v1.1 ────────────────────────────────────────────────────────────
def test_envelope_v1_1_carries_completion_states_and_binding(tmp_path):
    from asr.assurance.decision_feedback import (
        FEEDBACK_SCHEMA,
        build_feedback,
        feedback_from_assessment_dict,
        write_feedback,
    )

    assert FEEDBACK_SCHEMA == "modou/feedback@1.1"
    binding_scope = {
        "subject": "layered", "decision_id": "D-1",
        "bound_version": "d:old", "bound_by": "pm", "bound_at": "t",
        "registry_path": "decisions.yaml",
        "resolved_version": "d:new", "version_source": "derived",
        "resolution_note": None,
    }
    env = build_feedback(
        assessment_id="ASM-1", subject="layered", status="DEVIATION",
        findings=[], kind="design",
        execution_completed="no", decision_outcome="UNASSESSED",
        decision_binding=binding_scope,
        scope_limits={"tier": "T0", "sample_rate": None,
                      "evidence_resolution": {"resolved": 3, "total": 9,
                                             "via_repo": 1}})
    d = env.to_dict()
    assert d["correlation_id"] == "ASM-1" and d["causation_id"] is None
    assert d["execution_completed"] == "no"
    assert d["decision_outcome"] == "UNASSESSED"
    assert d["decision"]["resolved_version"] == "d:new"
    assert d["scope_limits"]["tier"] == "T0"
    p = write_feedback(env, tmp_path / "fb")
    assert json.loads(p.read_text())["schema_version"] == FEEDBACK_SCHEMA

    # archived assessment → derived where the archive carries it, else honest null
    env2 = feedback_from_assessment_dict({
        "assessment_id": "ASM-9", "subject": "layered", "kind": "design",
        "status": "DEVIATION", "assurance": {"outcome": "DEVIATION"},
        "scope": {"tier": "T0", "decision_binding": binding_scope},
        "findings": [{"code": "TARGET_MISS", "severity": "high",
                      "message": "no e2e evidence", "fingerprint": "sha256:x"}],
    })
    d2 = env2.to_dict()
    assert d2["decision_outcome"] == "DEVIATION"
    assert d2["execution_completed"] is None          # unknown ≠ guessed
    assert d2["decision"]["id"] == "D-1"
    assert [f["code"] for f in d2["decision_findings"]] == ["TARGET_MISS"]


# ── P7b: board-watch carries bindings every cycle ───────────────────────────
def test_watch_cycle_carries_bindings(tmp_path):
    from asr.assurance.store import AssessmentStore
    from asr.assurance.watch import run_cycle

    board = build_board(tmp_path / "b")
    exp = _write_export(tmp_path / "e.json", [{
        "id": "D-1", "title": "分层开发决策", "owner": "data",
        "deadline": "2026-12-31", "raw_statement": "决定分层开发"}])
    decisions = load_export(exp)
    reg = _registry(tmp_path, {"layered": {
        "decision_id": "D-1", "version": decisions["D-1"].version,
        "bound_by": "pm"}})
    store = AssessmentStore(tmp_path / "s")
    with patch("asr.assurance.pipeline.assess_dossier", side_effect=_fake):
        s = asyncio.run(run_cycle(
            1, board, store, fetch=False, bindings_file=reg,
            decision_export=exp, feedback_dir=tmp_path / "fb"))
    assert not s.errors
    entries = store.entries()
    a = store.load(next(e for e in entries if e["subject"] == "layered")["assessment_id"])
    assert a["scope"]["decision_binding"]["decision_id"] == "D-1"
    env = json.loads(next((tmp_path / "fb").glob("FB-*.json")).read_text())
    assert env["decision"]["id"] == "D-1"


# ── review fixes ─────────────────────────────────────────────────────────────
def test_bound_assessment_conforms_to_schema(tmp_path):
    """Review F2: baseline_refs[].type 'decision' must be in the published
    contract — the binding path was never schema-tested before."""
    import sys
    sys.path.insert(0, str(Path(__file__).parent))
    from test_schemas import _load, validate  # noqa: E402

    from asr.assurance.pipeline import run_board_assessment

    board = build_board(tmp_path / "b")
    exp = _write_export(tmp_path / "e.json", [{
        "id": "D-1", "title": "t", "owner": "data", "deadline": "2026-12-31",
        "raw_statement": "s"}])
    reg = _registry(tmp_path, {"layered": {"decision_id": "D-1",
                                           "version": load_export(exp)["D-1"].version}})
    with patch("asr.assurance.pipeline.assess_dossier", side_effect=_fake):
        report = asyncio.run(run_board_assessment(
            board_dir=board, bindings_file=reg, decision_export=exp))
    errs = [e for a in report.assessments
            for e in validate(a.to_dict(), _load("assessment-c-1.0.schema.json"))]
    assert errs == [], errs


def test_cancelled_item_never_breaches_deadline(tmp_path):
    from asr.assurance.board_model import WorkItem

    exp = _write_export(tmp_path / "e.json", [{
        "id": "D-1", "title": "t", "owner": "pm", "deadline": "2020-01-01",
        "raw_statement": "s"}])
    decisions = load_export(exp)
    reg = _registry(tmp_path, {"T-X": {"decision_id": "D-1",
                                       "version": decisions["D-1"].version}})
    b = resolve_binding(load_bindings(reg)["T-X"], "T-X", reg, decisions)
    cancelled = WorkItem(id="T-X", path="p", status="cancelled")
    assert binding_signals(b, item=cancelled, today="2026-12-26") == []
    doing = WorkItem(id="T-X", path="p", status="doing")
    assert [s.code for s in binding_signals(b, item=doing, today="2026-12-26")] \
        == ["DEADLINE_BREACH"]


def test_malformed_deadline_is_blanket_with_warning(tmp_path):
    """Review F8: a non-ISO deadline never silently disables the axis — the
    raw value is called out in field_warnings and the axis is switched off."""
    exp = _write_export(tmp_path / "e.json", [{
        "id": "D-1", "title": "t", "deadline": "25/12/2026"}])
    d = load_export(exp)["D-1"]
    assert d.deadline == ""
    assert any("25/12/2026" in w and "not YYYY-MM-DD" in w for w in d.field_warnings)
    assert "field_warnings" in d.to_page()


def test_decision_page_reports_only_truly_missing_fields():
    """真实板 dry-run 暴露：deadline/owner 存在却被 to_page 列进 missing_fields——
    known 只从四个契约字段算，而 missing 的全集含 deadline/owner。案卷对评佃员说
    「基准缺期限」而实际有，会诱发错误的 BASELINE_DEFICIENT。"""
    import yaml

    from asr.assurance.decision_model import DecisionRecord

    page = yaml.safe_load(
        DecisionRecord(decision_id="270001", goal="目标", owner="pm",
                       deadline="2026-12-15").to_page())

    assert page["deadline"] == "2026-12-15" and page["owner"] == "pm"
    assert page["missing_fields"] == ["acceptance_criteria", "constraints", "evidence_requirements"]
    bare = yaml.safe_load(DecisionRecord(decision_id="270002").to_page())
    assert bare["missing_fields"] == sorted(
        {"goal", "acceptance_criteria", "evidence_requirements", "constraints", "deadline", "owner"})


def test_design_owner_counts_as_recorded_accountability_chain(tmp_path):
    """U3（真实板 dry-run 首份证据）：决策 owner 与 item 问责人在真实组织里常合法地不是同一人——
    高管决策、design owner 领任务。design owner 是决策的登记受托人，计入记录链。"""
    exp = _write_export(tmp_path / "e.json", [{
        "id": "D-1", "title": "t", "owner": "george", "raw_statement": "s"}])
    decisions = load_export(exp)
    reg = _registry(tmp_path, {"T-1": {"decision_id": "D-1", "version": decisions["D-1"].version}})
    b = resolve_binding(load_bindings(reg)["T-1"], "T-1", reg, decisions)
    item = WorkItem(id="T-1", path="work/T-1.yaml", status="doing", accountable_human="pm")

    # 无 design owner：记录链只有 george → 缺口（旧行为，且正确）
    assert any(s.code == "AUTHORIZATION_GAP" for s in binding_signals(b, item=item))
    # design owner pm 是登记受托人 → 记录链 {george, pm} 覆盖 pm → 无缺口
    assert binding_signals(b, item=item, design_owners={"pm"}) == []
    # 问责人连 design owner 都不是 → 缺口保留，摘要列出记录链让评佃员看出谁被排除
    outsider = WorkItem(id="T-1", path="work/T-1.yaml", status="doing", accountable_human="lisi")
    (gap,) = binding_signals(b, item=outsider, design_owners={"pm"})
    assert gap.code == "AUTHORIZATION_GAP" and "handoff unrecorded" in gap.summary
    assert "george" in gap.summary and "pm" in gap.summary


def test_pipeline_item_signal_honours_design_owner(tmp_path):
    from asr.assurance.pipeline import run_board_assessment
    from asr.assurance.store import AssessmentStore

    board = build_board(tmp_path / "b")
    exp = _write_export(tmp_path / "e.json", [{
        "id": "D-1", "title": "t", "owner": "george", "raw_statement": "s"}])
    decisions = load_export(exp)
    reg = _registry(tmp_path, {"T-101": {"decision_id": "D-1",
                                         "version": decisions["D-1"].version}})

    def decision_page(store_dir):
        store = AssessmentStore(store_dir)
        with patch("asr.assurance.pipeline.assess_dossier", side_effect=_fake):
            report = asyncio.run(run_board_assessment(
                board_dir=board, no_llm=False, store=store,
                bindings_file=reg, decision_export=exp, items=["T-101"]))
        a = next(a for a in report.assessments if a.subject == "T-101")
        text = (store_dir / f"{a.assessment_id}.dossier.md").read_text()
        return text.split("===== PAGE decision/T-101 =====")[1]

    # fixture：design owner=data，T-101 问责=pm，决策 owner=george → pm ∉ {george, data} → 缺口
    assert "AUTHORIZATION_GAP" in decision_page(tmp_path / "s1")
    # design owner 改为 pm（登记受托人）→ 记录链覆盖 → 无缺口
    dmd = board / ".ousheng/designs/layered/design.md"
    dmd.write_text(dmd.read_text().replace("owner: data", "owner: pm", 1))
    # 快照走 git show <rev>:，读的是 git 不是工作树——改动必须提交才进快照
    import os
    import subprocess
    env = {**os.environ, "GIT_AUTHOR_NAME": "pm", "GIT_AUTHOR_EMAIL": "pm@x",
           "GIT_COMMITTER_NAME": "pm", "GIT_COMMITTER_EMAIL": "pm@x"}
    subprocess.run(["git", "-C", str(board), "commit", "-qam", "design owner → pm"],
                   check=True, env=env)
    assert "AUTHORIZATION_GAP" not in decision_page(tmp_path / "s2")
