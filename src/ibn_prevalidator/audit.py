"""Append-only JSON Lines audit logging."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import ValidationDecision, utc_now_iso


class AuditLogger:
    def __init__(self, path: str | Path = "logs/audit.jsonl") -> None:
        self.path = Path(path)

    def append(self, event: str, payload: dict[str, Any]) -> dict[str, Any]:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        record = {"timestamp": utc_now_iso(), "event": event, **payload}
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, sort_keys=True) + "\n")
            handle.flush()
        return record

    def decision(self, decision: ValidationDecision) -> dict[str, Any]:
        return self.append("VALIDATION_DECISION", decision.to_dict())

    def recent(self, limit: int = 10) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        records: list[dict[str, Any]] = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                records.append({"event": "CORRUPT_AUDIT_ENTRY", "raw": line})
        return records[-max(0, limit) :]

