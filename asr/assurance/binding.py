"""Decision binding — who says which decision governs which subject.

Three sources, one precedence: a MoDou-local binding registry (operator
claim, explicit and auditable) > a CLI ``--decision-ref`` (opaque passthrough,
single subject only) > none. The registry is deliberately NOT authoritative
over the Decision Runtime: it records what an operator bound, when, and the
source export it came from; when an export is available the binding is
re-resolved against it and any drift becomes a deterministic signal
(decision changed under the task — unified scheme T18/T19's interim form).

Registry shape (``.modou/decisions.yaml``, YAML):

    <subject>:                       # design topic or work-item id
      decision_id: DEC-1
      version: d:abc123…             # version AT BINDING TIME
      bound_by: pm
      bound_at: "2026-12-25T00:00:00+08:00"
      source: moss-export@1:…        # optional provenance note
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import yaml

from asr.assurance.decision_model import DecisionRecord


class BindingError(Exception):
    """Raised when the binding registry is malformed (fail-loud)."""


@dataclass
class DecisionBinding:
    subject: str
    decision_id: str
    version: str                       # version at binding time
    bound_by: str = ""
    bound_at: str = ""
    source: str = ""
    registry_path: str = ""
    decision: DecisionRecord | None = None   # resolved via adapter export
    resolution_note: str = ""                # why `decision` is None

    def to_scope(self) -> dict:
        """Scope-honesty block for the assessment (registry claim + what the
        export actually resolved to, or why it did not)."""
        d = self.decision
        return {
            "subject": self.subject,
            "decision_id": self.decision_id,
            "bound_version": self.version,
            "bound_by": self.bound_by or None,
            "bound_at": self.bound_at or None,
            "registry_path": self.registry_path or None,
            "resolved_version": d.version if d else None,
            "version_source": d.version_source if d else None,
            "resolution_note": self.resolution_note or None,
        }

    def to_envelope(self) -> dict:
        """Decision block of the feedback envelope (schema feedback@1.1)."""
        d = self.decision
        return {
            "id": self.decision_id,
            "bound_version": self.version or None,
            "resolved_version": d.version if d else None,
            "version_source": d.version_source if d else None,
            "registry_path": self.registry_path or None,
        }


def load_bindings(path: Path | str) -> dict[str, dict]:
    """Load and validate the binding registry (fail-loud on bad structure)."""
    p = Path(path)
    if not p.exists():
        raise BindingError(f"binding registry not found: {p}")
    try:
        data = yaml.safe_load(p.read_text()) or {}
    except yaml.YAMLError as e:
        raise BindingError(f"{p}: parse error: {e}") from e
    if not isinstance(data, dict):
        raise BindingError(f"{p}: expected a mapping of subject → binding")
    for subject, entry in data.items():
        if not isinstance(entry, dict) or not entry.get("decision_id"):
            raise BindingError(
                f"{p}: binding for {subject!r} must be a mapping with a "
                f"decision_id")
        if not entry.get("version"):
            raise BindingError(
                f"{p}: binding for {subject!r} must record the version at "
                f"binding time (without it drift detection is impossible)")
    return {str(k): dict(v) for k, v in data.items()}


def resolve_binding(entry: dict, subject: str, registry_path: Path,
                     decisions: dict[str, DecisionRecord]) -> DecisionBinding:
    """Build a binding; resolve the decision against the export when given."""
    b = DecisionBinding(
        subject=subject,
        decision_id=str(entry["decision_id"]),
        version=str(entry.get("version") or ""),
        bound_by=str(entry.get("bound_by") or ""),
        bound_at=str(entry.get("bound_at") or ""),
        source=str(entry.get("source") or ""),
        registry_path=str(registry_path))
    if decisions is None:
        return b
    d = decisions.get(b.decision_id)
    if d is None:
        b.resolution_note = (
            f"decision {b.decision_id} not present in the provided export — "
            f"registry claim stands unverified")
    else:
        b.decision = d
    return b


def binding_signals(binding: DecisionBinding, item=None,
                    design_status: str = "",
                    today: str | None = None,
                    design_owners: set[str] | frozenset[str] = frozenset()) -> list:
    """Deterministic decision-layer facts (candidates, never verdicts).

    ① version drift: the bound decision moved since binding — the task may be
       executing against a superseded acceptance basis (T18/T19 interim).
    ② deadline breach: the governing decision's deadline has passed while the
       subject is not done.
    ③ deadline conflict: the item promises a later due date than the
       decision's deadline allows.
    ④ accountability mismatch: the item's accountable human is outside the
       decision's *recorded chain* — {decision owner} ∪ {owners of the designs
       bound to this decision}. The design owner is the decision's recorded
       delegate; the common delegation shape (executive decides, design owner
       leads delivery) is NOT a gap. Only an accountable human recorded
       nowhere in the chain is. Independent of deadline presence.
    """
    from asr.assurance.checks import CheckSignal

    sig: list[CheckSignal] = []
    d = binding.decision
    refs = [f"decision/{binding.subject}"]
    if d is not None and binding.version and d.version and \
            binding.version != d.version:
        sig.append(CheckSignal(
            code="BASELINE_DEFICIENT",
            summary=(f"subject {binding.subject} is bound to "
                     f"{binding.decision_id}@{binding.version} but the "
                     f"current export says {d.version} ({d.version_source}) — "
                     f"the acceptance basis moved under the task; re-bind or "
                     f"re-verify against the new version"),
            evidence_refs=refs))
    if d is None:
        return sig
    if item is not None:
        chain = {x for x in (d.owner, *design_owners) if x}
        if item.accountable_human and chain and item.accountable_human not in chain:
            sig.append(CheckSignal(
                code="AUTHORIZATION_GAP",
                summary=(f"decision {d.decision_id} recorded chain is "
                         f"{', '.join(sorted(chain))} but {item.id} "
                         f"accountable_human is {item.accountable_human} "
                         f"— handoff unrecorded"),
                evidence_refs=refs))
        if not d.deadline:
            return sig
        if item.status not in ("done", "cancelled"):   # cancelled ≠ late
            t = today or datetime.now(UTC).date().isoformat()
            if t > d.deadline:
                sig.append(CheckSignal(
                    code="DEADLINE_BREACH",
                    summary=(f"governing decision {d.decision_id} requires "
                             f"completion by {d.deadline} but {item.id} is "
                             f"{item.status} as of {t}"),
                    evidence_refs=refs))
        if item.due_on and item.due_on > d.deadline:
            sig.append(CheckSignal(
                code="CONSTRAINT_VIOLATION",
                summary=(f"{item.id} promises due_on {item.due_on}, later "
                         f"than decision {d.decision_id} deadline "
                         f"{d.deadline}"),
                evidence_refs=refs))
    elif design_status and d.deadline and design_status not in ("agreed", "decided") \
            and (today or datetime.now(UTC).date().isoformat()) > d.deadline:
        sig.append(CheckSignal(
            code="DEADLINE_BREACH",
            summary=(f"governing decision {d.decision_id} requires "
                     f"{d.deadline} but design {binding.subject} is still "
                     f"{design_status}"),
            evidence_refs=refs))
    return sig


def render_decision_page(binding: DecisionBinding, signals: list) -> str:
    """Dossier page: registry claim + resolved decision + deterministic
    signals. Facts only — the assessor judges and cites."""
    from asr.assurance.checks import render_signals_page

    lines = ["# decision binding (registry claim; resolved against export "
             "when available)"]
    scope = binding.to_scope()
    for k, v in scope.items():
        lines.append(f"{k}: {v if v is not None else ''}")
    if binding.decision is not None:
        lines.append("")
        lines.append(binding.decision.to_page().rstrip("\n"))
    page = "\n".join(lines) + "\n"
    sig = render_signals_page(signals)
    if sig:
        page += "\n" + sig
    return page


def new_binding_template(subject: str, decision_id: str, version: str) -> dict:
    """Fresh registry entry with today's date — for operators adding bindings."""
    return {"decision_id": decision_id, "version": version,
            "bound_by": "", "bound_at": datetime.now(UTC).isoformat(),
            "source": ""}
