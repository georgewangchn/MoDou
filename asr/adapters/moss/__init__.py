"""MOSS decision adapter — exported-file projection (moss-export@1).

MOSS is the Decision Runtime, but its code today has no Decision Contract
fields, no versioning and no export path wired (audited 2026-12: decisions
are overwritten in place, storage is an internal SQLite DB MoDou must not
touch — unified scheme §3.1). This adapter therefore consumes the file
contract MoDou proposes in docs/MODOU_最小决策契约_v1.md:

    {"schema_version": "moss-export@1",
     "decisions": [{"id"|"decision_id": "…", "title": "…", "owner": "…",
                    "deadline": "YYYY-MM-DD", "status": "…",
                    "goal": "…", "acceptance_criteria": ["…"],
                    "evidence_requirements": ["…"], "constraints": ["…"],
                    "raw_statement"|"description": "…",
                    "version"|"decision_version": "…" (optional)}]}

Versioning honesty: an explicit ``version`` is authoritative (passthrough);
without one the adapter derives ``d:<commitment-digest>`` over title/owner/
deadline/raw_statement only — status/progress churn never masquerades as a
new version — and marks ``version_source: derived``. Consumers apply the
conservative adoption policy for derived versions (human review, see the
feedback channel's D3 rule). Unknown fields are tolerated (forward
compat); a missing ``id`` fails loud.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

from asr.adapters.base import AdapterError, register_decision_adapter
from asr.assurance.decision_model import DecisionRecord

EXPORT_SCHEMA = "moss-export@1"

_STR_LIST_FIELDS = ("acceptance_criteria", "evidence_requirements",
                    "constraints", "source_refs")


class ExportError(AdapterError):
    """Raised when the decision export cannot be loaded fail-loud."""


def _as_str_list(value) -> list[str]:
    """列表字段归一（与 MOSS models.as_str_list 同规则）：假值 → []；非列表真值 → [str(v)]。
    此前非字串标量 → TypeError、dict → 静默迭代键（万次模糊暴露）。永不崩、永不静默造键。"""
    if not value:
        return []
    if isinstance(value, list):
        return [str(x) for x in value]
    return [str(value)]


def _entry(d: dict, source: Path) -> DecisionRecord:
    did = str(d.get("id") or d.get("decision_id") or "").strip()
    if not did:
        raise ExportError(f"{source}: decision entry without id/decision_id")
    rec = DecisionRecord(decision_id=did, provenance=f"{EXPORT_SCHEMA}:{source}")
    rec.available_fields = []       # filled below; declared for clarity
    rec.title = str(d.get("title") or "")
    rec.goal = str(d.get("goal") or "")
    rec.owner = str(d.get("owner") or "")
    deadline = str(d.get("deadline") or "").strip()
    if deadline and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", deadline):
        # Never compare garbage dates silently: blank it for the deadline
        # axis and say so (the raw value stays visible in field_warnings).
        rec.field_warnings.append(
            f"deadline {deadline!r} is not YYYY-MM-DD — deadline axis off")
        deadline = ""
    rec.deadline = deadline
    rec.status = str(d.get("status") or "")
    rec.raw_statement = str(d.get("raw_statement") or d.get("description") or "")
    for f in _STR_LIST_FIELDS:
        setattr(rec, f, _as_str_list(d.get(f)))
    rec.available_fields = sorted(
        k for k in ("title", "goal", "owner", "deadline", "status",
                    "raw_statement", *_STR_LIST_FIELDS)
        if d.get(k) not in (None, "", [], {}))
    version = str(d.get("version") or d.get("decision_version") or "").strip()
    if version:
        rec.version, rec.version_source = version, "authoritative"
    else:
        rec.version, rec.version_source = rec.derived_version(), "derived"
    return rec


def load_export(source: Path | str) -> dict[str, DecisionRecord]:
    """Load a moss-export@1 file (JSON or YAML) → {decision_id: record}."""
    src = Path(source)
    if not src.exists():
        raise ExportError(f"decision export not found: {src}")
    text = src.read_text()
    try:
        data = json.loads(text) if src.suffix == ".json" else yaml.safe_load(text)
    except (json.JSONDecodeError, yaml.YAMLError) as e:
        raise ExportError(f"{src}: parse error: {e}") from e
    if not isinstance(data, dict):
        raise ExportError(f"{src}: expected a mapping, got {type(data).__name__}")
    declared = str(data.get("schema_version") or "")
    if declared and declared != EXPORT_SCHEMA:
        raise ExportError(
            f"{src}: unsupported export schema_version={declared!r} "
            f"(supported: {EXPORT_SCHEMA})")
    decisions = data.get("decisions")
    if not isinstance(decisions, list):
        raise ExportError(f"{src}: missing 'decisions' list")
    out: dict[str, DecisionRecord] = {}
    for d in decisions:
        if not isinstance(d, dict):
            raise ExportError(f"{src}: decision entries must be mappings")
        rec = _entry(d, src)
        out[rec.decision_id] = rec
    return out


class MossDecisionAdapter:
    """Read-side adapter over MOSS's exported decision file."""

    name = "moss"

    def load_decisions(self, source: Path) -> dict[str, DecisionRecord]:
        return load_export(source)


def ensure_registered() -> MossDecisionAdapter:
    adapter = MossDecisionAdapter()
    register_decision_adapter(adapter)
    return adapter


__all__ = [
    "EXPORT_SCHEMA", "ExportError", "MossDecisionAdapter",
    "ensure_registered", "load_export",
]
