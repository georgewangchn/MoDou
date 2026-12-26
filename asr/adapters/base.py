"""Organization-runtime adapter protocol (anti-corruption boundary).

The assurance core speaks to organization runtimes (OuSheng today, others
later) exclusively through this protocol. An adapter owns everything
format-specific — directory layout, schema versions, YAML parsing, the
official write channel — and surfaces neutral :mod:`asr.assurance.board_model`
types. Integrating a second organization runtime must not touch the core:
register an adapter here and pass ``org=<name>``.

Hard constraints (design baseline §1): merging must never require either
side to change code for the other; the writeback channel stays the adapter's
own (MCP for OuSheng) and is not part of this protocol.
"""
from __future__ import annotations

from pathlib import Path
from typing import Protocol, runtime_checkable

from asr.assurance.board_model import BoardSnapshot
from asr.assurance.decision_model import DecisionRecord


class AdapterError(RuntimeError):
    """Neutral base for adapter load failures — the core catches this, never a
    runtime-specific exception type (anti-corruption on the error path too)."""


@runtime_checkable
class OrganizationAdapter(Protocol):
    """Read contract every organization adapter must fulfil."""

    name: str

    def resolve_rev(self, board_dir: Path, rev: str) -> str:
        """Pin a symbolic rev (HEAD) to its immutable sha."""
        ...

    def load_snapshot(self, board_dir: Path, rev: str,
                      repo_map_override: Path | None = None) -> BoardSnapshot:
        """Load and validate the board at an immutable revision, fail-loud.

        ``repo_map_override`` (optional) points at a system→code-repo mapping
        file; without it adapters use their own convention (OuSheng: the
        board's working-tree ``.ousheng/repos.yaml``).
        """
        ...


@runtime_checkable
class CorrectionSink(Protocol):
    """Write contract for authorized correction writeback (P3+).

    Before P8 the write path lived in ``asr/assurance/feedback.py`` hard-coding
    OuSheng's MCP tool names — a leak through the anti-corruption layer (audit
    R8). The core now speaks only this protocol; the OuSheng adapter implements
    it over its MCP client. Implementations wrap the organization runtime's
    official write channel and nothing else — never hand-edited files. Every
    method may raise; the core's at-most-once logic decides what a raise means
    (a timed-out create may have succeeded: ``item_exists`` then
    ``item_matches_fingerprint`` settle it before anything is adopted).
    """

    def create_correction(self, new_id: str, item_type: str, title: str,
                          system: str, detected_by: str) -> None:
        """Create a correction work item (starts in the runtime's triage state)."""
        ...

    def attach_pointer(self, new_id: str, assessment_id: str, fingerprint: str,
                      note: str) -> None:
        """Attach an assessment-pointer evidence entry to the correction item."""
        ...

    def item_exists(self, item_id: str) -> bool:
        """Whether a work item with this id already exists on the board."""
        ...

    def item_matches_fingerprint(self, item_id: str, fingerprint: str) -> bool:
        """Whether the existing item carries THIS correction's fingerprint.

        False when unknown — a pre-existing item that cannot be proven to be
        the same correction must never be adopted (id collision ≠ recovery).
        """
        ...


_REGISTRY: dict[str, OrganizationAdapter] = {}


class UnknownOrganization(RuntimeError):
    """Raised when no adapter is registered for the requested org."""


def register_adapter(adapter: OrganizationAdapter) -> None:
    _REGISTRY[adapter.name] = adapter


def get_adapter(name: str = "ousheng") -> OrganizationAdapter:
    if name not in _REGISTRY:
        # lazy import: base must not depend on concrete adapters at load time
        if name == "ousheng":
            from asr.adapters.ousheng import ensure_registered
            ensure_registered()
        else:
            raise UnknownOrganization(
                f"no organization adapter registered for {name!r} "
                f"(known: {sorted(_REGISTRY)})")
    return _REGISTRY[name]


# ── Decision-runtime adapter protocol (P7) ─────────────────────────────────
#
# The decision side of the anti-corruption boundary. Contract discipline
# (unified scheme §3.1): decisions arrive as exported FILES (pull-based,
# like the feedback channel) — MoDou never reads a Decision Runtime's
# internal database. An adapter owns the concrete export format and emits
# neutral DecisionRecords.


@runtime_checkable
class DecisionAdapter(Protocol):
    """Read contract every decision adapter must fulfil."""

    name: str

    def load_decisions(self, source: Path) -> dict[str, DecisionRecord]:
        """Load and validate a decision export, fail-loud on bad structure."""
        ...


_DECISION_REGISTRY: dict[str, DecisionAdapter] = {}


class UnknownDecisionRuntime(RuntimeError):
    """Raised when no decision adapter is registered for the requested runtime."""


def register_decision_adapter(adapter: DecisionAdapter) -> None:
    _DECISION_REGISTRY[adapter.name] = adapter


def get_decision_adapter(name: str = "moss") -> DecisionAdapter:
    if name not in _DECISION_REGISTRY:
        if name == "moss":
            from asr.adapters.moss import ensure_registered as _ensure
            _ensure()
        else:
            raise UnknownDecisionRuntime(
                f"no decision adapter registered for {name!r} "
                f"(known: {sorted(_DECISION_REGISTRY)})")
    return _DECISION_REGISTRY[name]
