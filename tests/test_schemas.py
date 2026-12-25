"""Contract tests: emitted artifacts validate against the published schemas.

`schemas/modou/*.schema.json` are the machine-readable contract for MoDou's
consumers (store, PM spot-check, writeback planner, decision-feedback
exporter, and eventually MOSS/OuSheng adapters). The validator below is a
deliberately tiny structural walker (no new runtime dependency — the schemas
stay simple enough to check with `type/required/properties/items/enum/
const/pattern/minimum/maximum/additionalProperties`); if a schema ever needs
more, that is the signal to move to a real validator library.
"""
import json
import re
from pathlib import Path
from unittest.mock import patch

import pytest

SCHEMAS = Path(__file__).parents[1] / "schemas" / "modou"


# ── minimal structural validator (subset of draft-07) ───────────────────────
def _type_ok(value, t):
    if t == "object":
        return isinstance(value, dict)
    if t == "array":
        return isinstance(value, list)
    if t == "string":
        return isinstance(value, str)
    if t == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if t == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if t == "boolean":
        return isinstance(value, bool)
    if t == "null":
        return value is None
    raise AssertionError(f"validator does not know type {t!r}")


def validate(instance, schema, path="$") -> list[str]:
    errs: list[str] = []
    t = schema.get("type")
    if t is not None:
        types = t if isinstance(t, list) else [t]
        if not any(_type_ok(instance, x) for x in types):
            return [f"{path}: expected type {t}, got {type(instance).__name__}"]
    if "const" in schema and instance != schema["const"]:
        errs.append(f"{path}: expected const {schema['const']!r}")
    if "enum" in schema and instance not in schema["enum"]:
        errs.append(f"{path}: {instance!r} not in enum {schema['enum']}")
    if "pattern" in schema and isinstance(instance, str) \
            and not re.search(schema["pattern"], instance):
        errs.append(f"{path}: {instance!r} does not match {schema['pattern']}")
    if "minimum" in schema and isinstance(instance, (int, float)) \
            and instance < schema["minimum"]:
        errs.append(f"{path}: {instance} < minimum {schema['minimum']}")
    if "maximum" in schema and isinstance(instance, (int, float)) \
            and instance > schema["maximum"]:
        errs.append(f"{path}: {instance} > maximum {schema['maximum']}")
    if isinstance(instance, dict):
        for key in schema.get("required", []):
            if key not in instance:
                errs.append(f"{path}: missing required {key!r}")
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for key in instance:
                if key not in props:
                    errs.append(f"{path}: unexpected property {key!r}")
        for key, sub in props.items():
            if key in instance:
                errs += validate(instance[key], sub, f"{path}.{key}")
    if isinstance(instance, list) and "items" in schema:
        for i, el in enumerate(instance):
            errs += validate(el, schema["items"], f"{path}[{i}]")
    return errs


def _load(name: str) -> dict:
    return json.loads((SCHEMAS / name).read_text())


def test_schema_files_parse_and_identify():
    for name in ("assessment-c-1.0.schema.json", "assessment-a-1.0.schema.json",
                 "feedback-1.1.schema.json"):
        s = _load(name)
        assert s["$id"].startswith("modou/")
        assert s["type"] == "object" and s.get("additionalProperties") is False


def test_mode_c_assessments_conform(tmp_path):
    """Every assessment the pipeline emits validates against assessment-c@1.0."""
    import asyncio

    from asr.assurance.pipeline import run_board_assessment
    from tests.board_fixture import build_board

    ITEM_OUT = ("[EVIDENCE_GAP][HIGH][0.9] subject: BUG-201 | expected: e | actual: a "
                "| evidence: tasks/BUG-201 | recommendation: r\n"
                "VERDICT:\nall_clear: no\ninsufficient: no\nbaseline: ok\n"
                "obligations: 0\ncovered: 0\nseam: na\noutcome: na\n")

    async def fake(dossier, workdir):
        from asr.assurance.assessor import parse_assessor_output
        text = ("VERDICT:\nall_clear: yes\ninsufficient: no\nbaseline: ok\n"
                "obligations: 4\ncovered: 4\nseam: proven\noutcome: proven\n" \
                if dossier.kind == "design" else ITEM_OUT)
        return parse_assessor_output(text, dossier.kind)

    schema = _load("assessment-c-1.0.schema.json")
    board = build_board(tmp_path / "b")
    with patch("asr.assurance.pipeline.assess_dossier", side_effect=fake):
        report = asyncio.run(run_board_assessment(
            board_dir=board, sample_rate=1.0, store=None))
    assert report.assessments
    for a in report.assessments:
        errs = validate(a.to_dict(), schema)
        assert errs == [], errs


def test_mode_a_assessment_conforms(tmp_path):
    """The mode-A Assessment JSON validates against assessment-a@1.0."""
    import asyncio

    import asr

    spec = tmp_path / "spec.yaml"
    spec.write_text(
        "goal: demo\nacceptance_criteria:\n  - add works\n"
        "decision_ref: MOSS-DEC-42@v7\n")
    (tmp_path / "DESIGN.md").write_text("# D\n")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_add.py").write_text(
        "def test_add():\n    assert 1\n")
    stdout = "tests/test_add.py::test_add PASSED [100%]\n1 passed\n"

    class FakeProc:
        returncode, stderr = 0, ""

        @property
        def stdout(self):
            return stdout

    with patch("asr.assurance.project.subprocess.run", return_value=FakeProc()):
        result = asyncio.run(asr.assess(tmp_path, spec, use_analyzer=False))
    schema = _load("assessment-a-1.0.schema.json")
    errs = validate(result.to_dict(), schema)
    assert errs == [], errs


def test_validator_catches_drift(tmp_path):
    """Sanity: the walker actually rejects unknown keys / wrong types —
    otherwise the conformance tests above would be theatre."""
    schema = _load("assessment-c-1.0.schema.json")
    bad = {"schema_version": "modou/assessment@1.0", "assessment_id": "ASM-1",
           "kind": "design", "subject": "x", "scope": {"board": "b"},
           "baseline_refs": [], "assurance": {}, "status": "WOKE",
           "findings": [], "dropped_findings": [], "reassessment_of": None,
           "created_at": "t", "surprise": True}
    errs = validate(bad, schema)
    assert any("unexpected property" in e for e in errs)
    assert any("not in enum" in e for e in errs)
    with pytest.raises(AssertionError):
        validate(None, {"type": "weird"})


def test_feedback_envelope_conforms():
    """modou/feedback@1.1 — the pull-based decision channel contract."""
    import tempfile

    from asr.assurance.decision_feedback import feedback_from_assessment_dict

    led = Path(tempfile.mkdtemp()) / "none.jsonl"   # absent → honest nulls
    with tempfile.TemporaryDirectory() as td:
        ledger = Path(td) / "led.jsonl"
        ledger.write_text("")   # empty file → n=0, precision None
        env = feedback_from_assessment_dict({
            "assessment_id": "ASM-9", "subject": "layered", "kind": "design",
            "status": "DEVIATION", "assurance": {"outcome": "DEVIATION"},
            "scope": {"tier": "T0", "decision_binding": {
                "subject": "layered", "decision_id": "D-1",
                "bound_version": "d:old", "bound_by": "pm", "bound_at": "t",
                "registry_path": "decisions.yaml",
                "resolved_version": "d:new", "version_source": "derived",
                "resolution_note": None}},
            "findings": [{"code": "TARGET_MISS", "severity": "high",
                          "message": "no e2e evidence",
                          "fingerprint": "sha256:0123456789abcdef"}],
        }, decision_ref="MOSS-DEC-1@v1", ledger_path=ledger)
        schema = _load("feedback-1.1.schema.json")
        errs = validate(env.to_dict(), schema)
        assert errs == [], errs
