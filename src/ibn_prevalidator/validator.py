"""Implementation of GR-01 through GR-08 and GR-10."""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timedelta, timezone
from typing import Any, Mapping, Sequence

from .config import rule_enabled
from .models import Intent, Policy, ValidationDecision, ValidationStatus


class ValidationEngine:
    """Evaluate a proposed intent against externalized Golden Rules."""

    def __init__(self, rules: dict[str, dict[str, Any]]) -> None:
        self.rules = deepcopy(rules)

    def validate(
        self,
        raw_intent: Intent | Mapping[str, Any],
        active_policies: Sequence[Policy | Mapping[str, Any]] = (),
    ) -> ValidationDecision:
        intent = raw_intent if isinstance(raw_intent, Intent) else Intent.from_mapping(raw_intent)
        policies = [
            policy if isinstance(policy, Policy) else Policy.from_mapping(policy)
            for policy in active_policies
        ]

        rejected = self._structural_checks(intent)
        if rejected:
            return rejected

        rejected = self._segmentation_checks(intent)
        if rejected:
            return rejected

        rejected = self._temporary_access_checks(intent)
        if rejected:
            return rejected

        conflict = self._conflict_checks(intent, policies)
        if conflict:
            return conflict

        triggered: list[str] = []
        reasons: list[str] = []
        if rule_enabled(self.rules, "GR-08"):
            intent.audit_required = True
            triggered.append("GR-08")

        if rule_enabled(self.rules, "GR-10") and (
            intent.source.casefold() == "guest" or intent.temporary
        ):
            if not intent.expiry:
                hours = int(self.rules["GR-10"].get("default_expiry_hours", 24))
                intent.expiry = (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat()
                triggered.append("GR-10")
                reasons.append(f"default {hours}-hour expiry applied")

        reason = "Intent passed all enabled Golden Rules"
        if reasons:
            reason += "; " + "; ".join(reasons)
        return ValidationDecision(
            status=ValidationStatus.ACCEPTED,
            reason=reason,
            intent=intent,
            triggered_rules=triggered,
        )

    def _structural_checks(self, intent: Intent) -> ValidationDecision | None:
        if not rule_enabled(self.rules, "GR-01"):
            return None
        required = {
            "source": intent.source,
            "destination": intent.destination,
            "service": intent.service,
            "action": intent.action,
        }
        missing = [name for name, value in required.items() if not value]
        if missing:
            return self._reject(intent, "GR-01", "Missing required field(s): " + ", ".join(missing))
        if intent.action not in {"ALLOW", "DENY"}:
            return self._reject(intent, "GR-01", "Action must be ALLOW or DENY")
        broad_services = {"all", "*", "any"}
        if intent.service not in broad_services and (
            not intent.service.isdigit() or not 1 <= int(intent.service) <= 65535
        ):
            return self._reject(
                intent,
                "GR-01",
                "Service must be all/*/any or a TCP port from 1 to 65535",
            )
        return None

    def _segmentation_checks(self, intent: Intent) -> ValidationDecision | None:
        if rule_enabled(self.rules, "GR-02") and intent.action == "ALLOW":
            destinations = {
                item.casefold()
                for item in self.rules["GR-02"].get("protected_destinations", ["Finance", "IT"])
            }
            if intent.source.casefold() == "guest" and intent.destination.casefold() in destinations:
                return self._reject(intent, "GR-02", f"Guest cannot access {intent.destination}")

        if rule_enabled(self.rules, "GR-03") and intent.action == "ALLOW":
            if intent.destination.casefold() == "finance" and intent.service in {"", "all", "*", "any"}:
                return self._reject(intent, "GR-03", "Blanket access to Finance is not permitted")

        if rule_enabled(self.rules, "GR-04") and intent.action == "ALLOW":
            cloud_sources = {
                item.casefold() for item in self.rules["GR-04"].get("allowed_sources", ["IT", "Finance"])
            }
            if intent.destination.casefold() == "cloud" and intent.source.casefold() not in cloud_sources:
                return self._reject(intent, "GR-04", "Only IT or Finance may access Cloud")
        return None

    def _temporary_access_checks(self, intent: Intent) -> ValidationDecision | None:
        if not rule_enabled(self.rules, "GR-10"):
            return None
        if not (intent.source.casefold() == "guest" or intent.temporary):
            return None
        if intent.expiry:
            try:
                expiry = datetime.fromisoformat(intent.expiry.replace("Z", "+00:00"))
                if expiry.tzinfo is None:
                    return self._reject(intent, "GR-10", "Expiry must include a timezone")
                if expiry <= datetime.now(timezone.utc):
                    return self._reject(intent, "GR-10", "Temporary access expiry must be in the future")
            except ValueError:
                return self._reject(intent, "GR-10", "Expiry must be a valid ISO-8601 timestamp")
        return None

    def _conflict_checks(
        self, intent: Intent, policies: Sequence[Policy]
    ) -> ValidationDecision | None:
        for policy in policies:
            if policy.tuple_key != intent.tuple_key:
                continue
            if rule_enabled(self.rules, "GR-05") and policy.action != intent.action:
                return self._reject(intent, "GR-05", "Contradictory policy detected")
            if rule_enabled(self.rules, "GR-06") and policy.action == intent.action:
                return self._reject(intent, "GR-06", "Duplicate policy detected")

        if rule_enabled(self.rules, "GR-07"):
            broad_services = {"all", "*", "any"}
            for policy in policies:
                same_path = (
                    policy.source.casefold() == intent.source.casefold()
                    and policy.destination.casefold() == intent.destination.casefold()
                )
                if same_path and policy.service.casefold() in broad_services and intent.service not in broad_services:
                    return ValidationDecision(
                        status=ValidationStatus.FLAGGED_SHADOWED,
                        reason=f"Shadowed by broader active policy {policy.intent_id}",
                        intent=intent,
                        triggered_rules=["GR-07"],
                        warnings=["Administrator review is required before deployment"],
                    )
        return None

    @staticmethod
    def _reject(intent: Intent, rule_id: str, reason: str) -> ValidationDecision:
        return ValidationDecision(
            status=ValidationStatus.REJECTED,
            reason=reason,
            intent=intent,
            triggered_rules=[rule_id],
        )
