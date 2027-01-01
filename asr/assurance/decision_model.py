"""Neutral decision model (anti-corruption core, decision-runtime side).

Mirror of :mod:`asr.assurance.board_model` for the Decision Runtime: the
assurance core speaks only these neutral types; a decision adapter owns the
concrete format. Today that is MOSS's exported-file projection — MoDou never
reads MOSS's internal database (unified scheme §3.1: no shared internal
stores; exchange via file contracts and adapters).

Version honesty is the central rule here: MOSS today has no decision
versioning (decisions are overwritten in place). A derived version is a
content digest of the *commitment fields only* (title/owner/deadline/
raw_statement) — status/progress/last_update_at churn must NOT look like a
new decision version — and it is always marked ``version_source: derived``
so consumers can apply the conservative adoption policy (human review) the
feedback channel prescribes.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import yaml

from asr.assurance.board_model import content_digest

# The commitment fields a derived version hashes. Deliberately excludes
# volatile execution state (status/progress/last_update_at): a decision that
# merely moved OPEN→RUNNING is not a new version, and pretending otherwise
# would false-trigger decision-change findings (unified scheme T18/T19).
COMMITMENT_FIELDS = ("title", "owner", "deadline", "raw_statement")


@dataclass
class DecisionRecord:
    """One decision as MoDou consumes it (neutral, provenance-carrying)."""

    decision_id: str
    version: str = ""                  # authoritative value, or "d:<digest>"
    version_source: str = "derived"    # authoritative | derived
    title: str = ""
    goal: str = ""
    owner: str = ""
    deadline: str = ""                 # ISO date (YYYY-MM-DD) or empty
    status: str = ""
    acceptance_criteria: list[str] = field(default_factory=list)
    evidence_requirements: list[str] = field(default_factory=list)
    constraints: list[str] = field(default_factory=list)
    raw_statement: str = ""
    source_refs: list[str] = field(default_factory=list)
    available_fields: list[str] = field(default_factory=list)
    field_warnings: list[str] = field(default_factory=list)   # malformed input, honestly noted
    provenance: str = ""               # e.g. "moss-export@1:<path>"

    def commitment_digest(self) -> str:
        payload = {k: getattr(self, k) for k in COMMITMENT_FIELDS}
        return content_digest({"decision_id": self.decision_id, **payload})

    def derived_version(self) -> str:
        return f"d:{self.commitment_digest()}"

    def to_page(self) -> str:
        """Render as a dossier page: every field MoDou actually has, and
        every field it does NOT have — honesty over completeness."""
        known = [f for f in (
            "goal", "acceptance_criteria", "evidence_requirements",
            "constraints", "deadline", "owner") if getattr(self, f)]
        return yaml.safe_dump({
            "decision_id": self.decision_id,
            "version": self.version,
            "version_source": self.version_source,
            "title": self.title or None,
            "goal": self.goal or None,
            "owner": self.owner or None,
            "deadline": self.deadline or None,
            "status": self.status or None,
            "acceptance_criteria": self.acceptance_criteria or None,
            "evidence_requirements": self.evidence_requirements or None,
            "constraints": self.constraints or None,
            "raw_statement": self.raw_statement or None,
            "available_fields": self.available_fields or None,
            "missing_fields": sorted(
                {"goal", "acceptance_criteria", "evidence_requirements",
                 "constraints", "deadline", "owner"} - set(known)) or None,
            "field_warnings": self.field_warnings or None,
            "provenance": self.provenance or None,
            "note": ("decision baseline as exported by the Decision Runtime; "
                      "missing_fields are absent in the source, not omitted "
                      "by MoDou — treat unexported acceptance criteria as "
                      "BASELINE_DEFICIENT candidates, not as PASS"),
        }, allow_unicode=True, sort_keys=False)
