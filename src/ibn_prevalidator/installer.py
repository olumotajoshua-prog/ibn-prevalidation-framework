"""Dry-run and Open vSwitch activation adapters."""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from typing import Protocol

from .audit import AuditLogger
from .models import Intent, ValidationDecision
from .repository import PolicyRepository


SEGMENT_SUBNETS = {
    "finance": "10.0.1.0/24",
    "it": "10.0.2.0/24",
    "guest": "10.0.3.0/24",
    "cloud": "10.0.4.0/24",
}


@dataclass(slots=True)
class InstallResult:
    installed: bool
    mode: str
    message: str
    flow: str

    def to_dict(self) -> dict[str, object]:
        return {
            "installed": self.installed,
            "mode": self.mode,
            "message": self.message,
            "flow": self.flow,
        }


class Installer(Protocol):
    def install(self, decision: ValidationDecision) -> InstallResult: ...


def intent_to_flow(intent: Intent) -> str:
    """Translate a validated intent to an OpenFlow 1.3 flow expression."""

    source = SEGMENT_SUBNETS.get(intent.source.casefold())
    destination = SEGMENT_SUBNETS.get(intent.destination.casefold())
    fields = [f"priority={intent.priority}"]
    specific_port = intent.service not in {"all", "*", "any"}
    if specific_port:
        if not intent.service.isdigit() or not 1 <= int(intent.service) <= 65535:
            raise ValueError("service must be all/*/any or a TCP port from 1 to 65535")
        fields.append("tcp")
    elif source or destination:
        fields.append("ip")
    if source:
        fields.append(f"nw_src={source}")
    if destination:
        fields.append(f"nw_dst={destination}")
    if specific_port:
        fields.append(f"tp_dst={intent.service}")
    action = "NORMAL" if intent.action == "ALLOW" else "drop"
    return ",".join(fields) + f",actions={action}"


class DryRunInstaller:
    def __init__(self, policies: PolicyRepository, audit: AuditLogger) -> None:
        self.policies = policies
        self.audit = audit

    def install(self, decision: ValidationDecision) -> InstallResult:
        if not decision.deployable:
            return InstallResult(False, "dry-run", "Decision is not deployable", "")
        flow = intent_to_flow(decision.intent)
        self.policies.add(decision.intent)
        result = InstallResult(True, "dry-run", "Validated policy recorded; no switch changed", flow)
        self.audit.append("FLOW_INSTALLED", result.to_dict() | {"intent_id": decision.intent.intent_id})
        return result


class OVSInstaller(DryRunInstaller):
    """Install a validated flow with ovs-ofctl without using a shell."""

    def __init__(
        self,
        policies: PolicyRepository,
        audit: AuditLogger,
        switch: str = "s1",
    ) -> None:
        super().__init__(policies, audit)
        self.switch = switch

    def install(self, decision: ValidationDecision) -> InstallResult:
        if not decision.deployable:
            return InstallResult(False, "ovs", "Decision is not deployable", "")
        executable = shutil.which("ovs-ofctl")
        if not executable:
            raise RuntimeError("ovs-ofctl is not installed; use dry-run mode or install Open vSwitch")
        flow = intent_to_flow(decision.intent)
        subprocess.run(
            [executable, "-O", "OpenFlow13", "add-flow", self.switch, flow],
            check=True,
            text=True,
            capture_output=True,
        )
        self.policies.add(decision.intent)
        result = InstallResult(True, "ovs", f"Flow installed on {self.switch}", flow)
        self.audit.append("FLOW_INSTALLED", result.to_dict() | {"intent_id": decision.intent.intent_id})
        return result
