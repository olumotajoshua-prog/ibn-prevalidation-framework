"""Domain models used by the validation and assurance pipeline."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Mapping
from uuid import uuid4


class ValidationStatus(str, Enum):
    """Possible outcomes from pre-validation."""

    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    FLAGGED_SHADOWED = "FLAGGED_SHADOWED"


def utc_now_iso() -> str:
    """Return a timezone-aware ISO-8601 timestamp."""

    return datetime.now(timezone.utc).isoformat()


def normalize_segment(value: Any) -> str:
    """Normalize known segment labels without changing the IT acronym."""

    cleaned = str(value or "").strip()
    known = {"it": "IT", "guest": "Guest", "finance": "Finance", "cloud": "Cloud"}
    return known.get(cleaned.casefold(), cleaned.title())


@dataclass(slots=True)
class Intent:
    """A normalized high-level network intent."""

    source: str = ""
    destination: str = ""
    service: str = ""
    action: str = ""
    intent_id: str = field(default_factory=lambda: str(uuid4()))
    priority: int = 100
    temporary: bool = False
    expiry: str | None = None
    audit_required: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "Intent":
        """Build an intent while safely accepting optional JSON fields."""

        known = {
            "source",
            "destination",
            "service",
            "action",
            "intent_id",
            "priority",
            "temporary",
            "expiry",
            "audit_required",
            "metadata",
        }
        metadata = dict(value.get("metadata") or {})
        metadata.update({key: val for key, val in value.items() if key not in known})
        raw_priority = value.get("priority", 100)
        try:
            priority = int(raw_priority)
        except (TypeError, ValueError):
            priority = 100
        return cls(
            source=normalize_segment(value.get("source")),
            destination=normalize_segment(value.get("destination")),
            service=str(value.get("service") or "").strip().lower(),
            action=str(value.get("action") or "").strip().upper(),
            intent_id=str(value.get("intent_id") or uuid4()),
            priority=priority,
            temporary=bool(value.get("temporary", False)),
            expiry=str(value["expiry"]).strip() if value.get("expiry") else None,
            audit_required=bool(value.get("audit_required", False)),
            metadata=metadata,
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @property
    def tuple_key(self) -> tuple[str, str, str]:
        return (self.source.casefold(), self.destination.casefold(), self.service.casefold())


@dataclass(slots=True)
class Policy(Intent):
    """An active policy has the same fields as an intent."""

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "Policy":
        intent = Intent.from_mapping(value)
        return cls(**intent.to_dict())


@dataclass(slots=True)
class ValidationDecision:
    """Complete, auditable outcome of one validation request."""

    status: ValidationStatus
    reason: str
    intent: Intent
    triggered_rules: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    timestamp: str = field(default_factory=utc_now_iso)

    @property
    def deployable(self) -> bool:
        return self.status is ValidationStatus.ACCEPTED

    def to_dict(self) -> dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "status": self.status.value,
            "reason": self.reason,
            "triggered_rules": list(self.triggered_rules),
            "warnings": list(self.warnings),
            "deployable": self.deployable,
            "intent": self.intent.to_dict(),
        }
