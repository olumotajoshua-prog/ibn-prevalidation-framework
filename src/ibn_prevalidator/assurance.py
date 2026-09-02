"""Human- and machine-readable assurance reports."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

from .audit import AuditLogger
from .config import save_json
from .models import utc_now_iso


def build_assurance_report(audit: AuditLogger) -> dict[str, Any]:
    records = audit.recent(limit=10000)
    decisions = [record for record in records if record.get("event") == "VALIDATION_DECISION"]
    transitions = [record for record in records if record.get("event") == "POLICY_TRANSITION"]
    counts = Counter(record.get("status", "UNKNOWN") for record in decisions)
    return {
        "generated_at": utc_now_iso(),
        "framework_status": "OPERATIONAL",
        "validation_summary": dict(sorted(counts.items())),
        "decisions_total": len(decisions),
        "transitions_total": len(transitions),
        "latest_decision": decisions[-1] if decisions else None,
        "latest_transition": transitions[-1] if transitions else None,
        "audit_path": str(audit.path),
    }


def write_assurance_report(
    audit: AuditLogger, path: str | Path = "reports/assurance_report.json"
) -> dict[str, Any]:
    report = build_assurance_report(audit)
    save_json(path, report)
    return report

