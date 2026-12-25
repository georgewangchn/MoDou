"""Organization-runtime-neutral board data model (anti-corruption core).

These dataclasses describe what the assurance core needs to know about a
task board — work items, designs, evidence, cross-system seams — with zero
vocabulary from any specific organization runtime. Adapters own the parsing
and schema validation of their concrete formats and produce these neutral
models;
the core (grading / dossier / pipeline) imports from here, never from an
adapter. A second organization runtime integrates by shipping its own
adapter that emits this model — the core stays untouched.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

# Design statuses that count as "decided" (an assurance-relevant baseline
# state; the concrete vocabulary happens to be shared by decision runtimes).
DESIGN_DECIDED_STATUSES = {"agreed", "decided"}


@dataclass
class EvidenceEntry:
    type: str = ""
    source: str = ""
    locator: str = ""
    result: str = ""
    observed_at: str = ""
    note: str = ""


@dataclass
class ActivityEvent:
    """One execution-history event from the organization runtime's log.

    The pinned snapshot is *state*; the activity log is *history* — who
    created an item, who moved it to done, who authored each evidence entry.
    These are exactly the facts an assurance runtime needs for the
    independence discipline (self-declared completion vs independent
    verification) and they must stay deterministic, never LLM-guessed.
    """
    ts: str = ""
    actor: str = ""
    action: str = ""
    subject: str = ""       # work item id or design topic
    detail: str = ""


@dataclass
class WorkItem:
    id: str
    path: str
    schema_version: int = 0
    type: str = ""
    title: str = ""
    system: str = ""
    target_version: str = ""
    priority: str = ""
    due_on: str = ""
    status: str = ""
    revision: int = 0
    assignee: str = ""
    acting_role: str = ""
    accountable_human: str = ""
    detected_by: str = ""
    description: str = ""
    depends_on: list[str] = field(default_factory=list)
    related_to: list[str] = field(default_factory=list)
    contract: dict = field(default_factory=dict)
    human_ack: dict | None = None
    evidence: list[EvidenceEntry] = field(default_factory=list)


@dataclass
class DesignRecord:
    topic: str
    path: str
    status: str = ""
    owner: str = ""
    systems: list[str] = field(default_factory=list)
    related_items: list[str] = field(default_factory=list)
    decided_by: str = ""
    decided_at: str = ""
    body: str = ""
    frontmatter_raw: dict = field(default_factory=dict)


@dataclass
class BoardSnapshot:
    board_dir: Path
    rev: str
    project: dict = field(default_factory=dict)
    systems: dict = field(default_factory=dict)
    roles: dict = field(default_factory=dict)
    work_items: dict[str, WorkItem] = field(default_factory=dict)
    designs: dict[str, DesignRecord] = field(default_factory=dict)
    # Execution history (activity log at the pinned rev; tolerant — a board
    # without an activity dir simply has no history) plus the system→code-repo
    # map the evidence resolver uses for git_commit locators. The map is a
    # working-tree convention (machine-local, typically git-ignored): its
    # source path is recorded for honesty, never assumed authoritative.
    activity: list[ActivityEvent] = field(default_factory=list)
    activity_skipped: int = 0
    repo_map: dict[str, str] = field(default_factory=dict)
    repo_map_source: str = ""

    @property
    def decided_designs(self) -> dict[str, DesignRecord]:
        return {
            t: d for t, d in self.designs.items()
            if d.status in DESIGN_DECIDED_STATUSES
        }

    def t0_closure(self) -> set[str]:
        """Item ids covered by decided designs' structured related_items."""
        ids: set[str] = set()
        for d in self.decided_designs.values():
            ids.update(d.related_items)
        return {i for i in ids if i in self.work_items}


# ── Content digests (fingerprint versions, design baseline §6.2(4)) ──────────
#
# Fingerprints must be content-addressed: baseline version = what the subject
# *declares* (its claim, including completion state), evidence version = what
# *backs* the claim. Pinning either to the whole-board commit sha breaks the
# idempotency gate: any unrelated board commit rotates every fingerprint, so
# watch cycles re-flag persistent findings as "new" and writeback duplicates
# open corrections. Digests are computed from the neutral model, never from
# adapter formats.
#
# Claim vs bookkeeping: the declaration digest covers WHAT is promised —
# title/description/status/target_version/due_on/contract/human_ack and the
# dependency graph. It deliberately excludes the CAS revision token (bumped
# by every update, including report_progress/assign — including it would
# rotate fingerprints on unrelated edits) and responsibility/coordination
# fields (assignee/priority/acting_role/accountable_human/detected_by):
# reassigning an item does not change the deviation fact about its claim.

def content_digest(payload: object) -> str:
    h = hashlib.sha256()
    h.update(json.dumps(payload, ensure_ascii=False, sort_keys=True).encode())
    return h.hexdigest()[:16]


def item_declaration_digest(item: WorkItem) -> str:
    """Content digest of an item's declaration — the baseline-of-claim version."""
    return content_digest({
        "id": item.id, "type": item.type, "title": item.title,
        "description": item.description, "system": item.system,
        "target_version": item.target_version, "status": item.status,
        "due_on": item.due_on,
        "depends_on": item.depends_on, "related_to": item.related_to,
        "contract": item.contract, "human_ack": item.human_ack,
    })


def item_evidence_digest(item: WorkItem) -> str:
    """Content digest of an item's evidence list — the backing-facts version."""
    return content_digest([{
        "type": e.type, "source": e.source, "locator": e.locator,
        "result": e.result, "observed_at": e.observed_at, "note": e.note,
    } for e in item.evidence])


def design_digest(design: DesignRecord) -> str:
    """Content digest of a design's frontmatter + body — its baseline version."""
    return content_digest({
        "topic": design.topic, "status": design.status,
        "frontmatter": design.frontmatter_raw, "body": design.body,
    })
