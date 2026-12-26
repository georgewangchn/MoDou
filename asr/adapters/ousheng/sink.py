"""OuSheng correction sink — the official MCP write channel, nothing else.

Implements :class:`asr.adapters.base.CorrectionSink` over
:class:`asr.adapters.ousheng.mcp_client.OuShengMCPClient`. Tool names and
parameter shapes (verified against ``wth/cmd/mcp/v03.go``) live here and
nowhere else in the codebase:

- ``create_work_item(path, id, type, title, system, detected_by, actor)`` —
  no description parameter exists on the OuSheng side, so the finding detail
  travels as an assessment-pointer evidence entry (T10: pointers only);
- ``add_evidence(path, work_id, type, locator, source, note, expect, actor)``
  with ``locator = modou-assessment://<assessment>#<fingerprint>`` —
  OuSheng accepts the scheme verbatim (no locator validation), which is what
  makes board-authoritative dedup possible (feedback.corrections_from_snapshot);
- ``get_work_item`` / ``get_evidence`` — recovery probes after an ambiguous
  create; ``get_evidence`` is what proves an existing item is *this*
  correction (fingerprint match) rather than an id collision.
"""
from __future__ import annotations

from asr.adapters.ousheng.mcp_client import OuShengMCPClient

POINTER_SCHEME = "modou-assessment://"


def pointer_locator(assessment_id: str, fingerprint: str) -> str:
    return f"{POINTER_SCHEME}{assessment_id}#{fingerprint}"


class OuShengCorrectionSink:
    """CorrectionSink over OuSheng's official MCP server."""

    def __init__(self, client: OuShengMCPClient, actor: str = "modou"):
        self.client = client
        self.actor = actor

    def create_correction(self, new_id: str, item_type: str, title: str,
                          system: str, detected_by: str) -> None:
        self.client.call_tool("create_work_item", {
            "path": self.client.board_dir, "id": new_id, "type": item_type,
            "title": title, "system": system,
            "detected_by": detected_by, "actor": self.actor,
        })

    def attach_pointer(self, new_id: str, assessment_id: str, fingerprint: str,
                       note: str) -> None:
        self.client.call_tool("add_evidence", {
            "path": self.client.board_dir, "work_id": new_id,
            "type": "document",
            "locator": pointer_locator(assessment_id, fingerprint),
            "source": "modou", "actor": self.actor, "note": note,
            "expect": 1,  # fresh item: OuSheng creates at revision 1
        })

    def item_exists(self, item_id: str) -> bool:
        try:
            self.client.call_tool("get_work_item",
                                  {"path": self.client.board_dir, "id": item_id})
            return True
        except Exception:
            return False

    def item_matches_fingerprint(self, item_id: str, fingerprint: str) -> bool:
        """Conservative: only an explicit evidence read containing the
        fingerprint counts — unknown is False (collision, not recovery)."""
        if not fingerprint:
            return False
        try:
            res = self.client.call_tool(
                "get_evidence", {"path": self.client.board_dir, "id": item_id})
        except Exception:
            return False
        texts = [c.get("text", "") for c in res.get("content", [])
                 if c.get("type") == "text"]
        return fingerprint in " ".join(texts)


__all__ = ["POINTER_SCHEME", "OuShengCorrectionSink", "pointer_locator"]
