from __future__ import annotations

import json
import unittest
from datetime import datetime, timezone
from pathlib import Path

from ibn_prevalidator.config import load_rules
from ibn_prevalidator.models import ValidationStatus
from ibn_prevalidator.scenarios import run_scenarios
from ibn_prevalidator.validator import ValidationEngine


ROOT = Path(__file__).resolve().parents[1]


class ValidationEngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules = load_rules(ROOT / "config/golden_rules.json")
        cls.engine = ValidationEngine(cls.rules)

    def test_all_eight_thesis_scenarios(self):
        results = run_scenarios(self.engine, ROOT / "scenarios/scenarios.json")
        self.assertEqual(8, len(results))
        self.assertTrue(all(result.passed for result in results))

    def test_gr01_missing_field_fails_closed(self):
        result = self.engine.validate(
            {"source": "IT", "destination": "Cloud", "action": "ALLOW"}
        )
        self.assertEqual(ValidationStatus.REJECTED, result.status)
        self.assertEqual(["GR-01"], result.triggered_rules)

    def test_gr01_invalid_action_is_rejected(self):
        result = self.engine.validate(
            {"source": "IT", "destination": "Cloud", "service": "443", "action": "MAYBE"}
        )
        self.assertEqual(ValidationStatus.REJECTED, result.status)

    def test_gr01_invalid_service_port_is_rejected(self):
        result = self.engine.validate(
            {"source": "IT", "destination": "Cloud", "service": "70000", "action": "ALLOW"}
        )
        self.assertEqual(ValidationStatus.REJECTED, result.status)
        self.assertEqual(["GR-01"], result.triggered_rules)

    def test_gr02_protected_destinations_are_configurable(self):
        rules = json.loads(json.dumps(self.rules))
        rules["GR-02"]["protected_destinations"] = ["Finance", "IT"]
        result = ValidationEngine(rules).validate(
            {"source": "Guest", "destination": "IT", "service": "80", "action": "ALLOW"}
        )
        self.assertEqual(ValidationStatus.REJECTED, result.status)
        self.assertEqual(["GR-02"], result.triggered_rules)

    def test_gr05_contradiction_precedes_duplicate(self):
        active = [{"source": "IT", "destination": "Cloud", "service": "443", "action": "ALLOW"}]
        result = self.engine.validate(
            {"source": "IT", "destination": "Cloud", "service": "443", "action": "DENY"},
            active,
        )
        self.assertEqual(["GR-05"], result.triggered_rules)

    def test_gr08_marks_accepted_intent_for_audit(self):
        result = self.engine.validate(
            {"source": "IT", "destination": "Cloud", "service": "443", "action": "ALLOW"}
        )
        self.assertTrue(result.intent.audit_required)
        self.assertIn("GR-08", result.triggered_rules)

    def test_gr10_adds_timezone_aware_24_hour_expiry(self):
        before = datetime.now(timezone.utc)
        result = self.engine.validate(
            {
                "source": "Guest",
                "destination": "IT",
                "service": "80",
                "action": "ALLOW",
                "temporary": True,
            }
        )
        expiry = datetime.fromisoformat(result.intent.expiry or "")
        hours = (expiry - before).total_seconds() / 3600
        self.assertEqual(ValidationStatus.ACCEPTED, result.status)
        self.assertGreater(hours, 23.99)
        self.assertLessEqual(hours, 24.01)

    def test_gr07_shadowed_intent_is_not_deployable(self):
        active = [{"source": "IT", "destination": "Cloud", "service": "all", "action": "ALLOW"}]
        result = self.engine.validate(
            {"source": "IT", "destination": "Cloud", "service": "443", "action": "ALLOW"},
            active,
        )
        self.assertEqual(ValidationStatus.FLAGGED_SHADOWED, result.status)
        self.assertFalse(result.deployable)


if __name__ == "__main__":
    unittest.main()
