"""GR-09 install-before-remove transition management."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable

from .audit import AuditLogger


Operation = Callable[[], bool]


@dataclass(slots=True)
class TransitionResult:
    mode: str
    success: bool
    duration_seconds: float
    steps: list[str] = field(default_factory=list)
    exposure_possible: bool = False

    def to_dict(self) -> dict[str, object]:
        return {
            "mode": self.mode,
            "success": self.success,
            "duration_seconds": round(self.duration_seconds, 6),
            "steps": self.steps,
            "exposure_possible": self.exposure_possible,
        }


class TransitionManager:
    """Apply policy replacements and preserve coverage in safe mode."""

    def __init__(self, audit: AuditLogger | None = None) -> None:
        self.audit = audit

    def apply_safe(
        self,
        install_new: Operation,
        verify_new: Operation,
        remove_old: Operation,
    ) -> TransitionResult:
        started = time.monotonic()
        steps: list[str] = []
        installed = install_new()
        steps.append("INSTALL_NEW")
        verified = installed and verify_new()
        steps.append("VERIFY_NEW")
        removed = verified and remove_old()
        if verified:
            steps.append("REMOVE_OLD")
        result = TransitionResult(
            mode="SAFE",
            success=bool(installed and verified and removed),
            duration_seconds=time.monotonic() - started,
            steps=steps,
            exposure_possible=False,
        )
        self._record(result)
        return result

    def apply_unsafe(self, remove_old: Operation, install_new: Operation) -> TransitionResult:
        """Experimental baseline that demonstrates the risky operation order."""

        started = time.monotonic()
        removed = remove_old()
        installed = removed and install_new()
        result = TransitionResult(
            mode="UNSAFE",
            success=bool(removed and installed),
            duration_seconds=time.monotonic() - started,
            steps=["REMOVE_OLD", "INSTALL_NEW"],
            exposure_possible=True,
        )
        self._record(result)
        return result

    def _record(self, result: TransitionResult) -> None:
        if self.audit:
            self.audit.append("POLICY_TRANSITION", result.to_dict())

