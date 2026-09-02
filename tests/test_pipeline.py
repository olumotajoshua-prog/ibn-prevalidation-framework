from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ibn_prevalidator.assurance import build_assurance_report
from ibn_prevalidator.audit import AuditLogger
from ibn_prevalidator.config import ConfigurationError, load_rules
from ibn_prevalidator.installer import DryRunInstaller, intent_to_flow
from ibn_prevalidator.repository import PolicyRepository
from ibn_prevalidator.transition import TransitionManager
from ibn_prevalidator.validator import ValidationEngine


ROOT = Path(__file__).resolve().parents[1]


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.directory = Path(self.tempdir.name)
        self.audit = AuditLogger(self.directory / "audit.jsonl")
        self.policies = PolicyRepository(self.directory / "policies.json")
        self.engine = ValidationEngine(load_rules(ROOT / "config/golden_rules.json"))

    def tearDown(self):
        self.tempdir.cleanup()

    def test_dry_run_installs_only_an_accepted_intent(self):
        decision = self.engine.validate(
            {"source": "IT", "destination": "Cloud", "service": "8080", "action": "ALLOW"}
        )
        result = DryRunInstaller(self.policies, self.audit).install(decision)
        self.assertTrue(result.installed)
        self.assertEqual(1, len(self.policies.list()))
        self.assertIn("nw_src=10.0.2.0/24", result.flow)
        self.assertIn("tp_dst=8080", result.flow)
        self.assertIn("priority=100,tcp,", result.flow)
        self.assertNotIn(",ip,", result.flow)

    def test_rejected_intent_is_not_installed(self):
        decision = self.engine.validate(
            {"source": "Guest", "destination": "Finance", "service": "80", "action": "ALLOW"}
        )
        result = DryRunInstaller(self.policies, self.audit).install(decision)
        self.assertFalse(result.installed)
        self.assertEqual([], self.policies.list())

    def test_openflow_translation_rejects_invalid_port(self):
        from ibn_prevalidator.models import Intent

        intent = Intent.from_mapping(
            {"source": "IT", "destination": "Cloud", "service": "70000", "action": "ALLOW"}
        )
        with self.assertRaises(ValueError):
            intent_to_flow(intent)

    def test_assurance_report_counts_decisions(self):
        accepted = self.engine.validate(
            {"source": "IT", "destination": "Cloud", "service": "443", "action": "ALLOW"}
        )
        rejected = self.engine.validate(
            {"source": "Guest", "destination": "Finance", "service": "80", "action": "ALLOW"}
        )
        self.audit.decision(accepted)
        self.audit.decision(rejected)
        report = build_assurance_report(self.audit)
        self.assertEqual(2, report["decisions_total"])
        self.assertEqual(1, report["validation_summary"]["ACCEPTED"])
        self.assertEqual(1, report["validation_summary"]["REJECTED"])

    def test_invalid_policy_file_fails_closed(self):
        self.policies.path.write_text("not-json", encoding="utf-8")
        with self.assertRaises(ConfigurationError):
            self.policies.list()


class TransitionTests(unittest.TestCase):
    def test_safe_transition_has_required_order(self):
        calls: list[str] = []

        def action(name: str):
            def execute():
                calls.append(name)
                return True
            return execute

        result = TransitionManager().apply_safe(
            action("install"), action("verify"), action("remove")
        )
        self.assertTrue(result.success)
        self.assertEqual(["install", "verify", "remove"], calls)
        self.assertFalse(result.exposure_possible)

    def test_safe_transition_keeps_old_rule_when_verification_fails(self):
        calls: list[str] = []

        def execute(name: str, outcome: bool):
            def operation():
                calls.append(name)
                return outcome
            return operation

        result = TransitionManager().apply_safe(
            execute("install", True), execute("verify", False), execute("remove", True)
        )
        self.assertFalse(result.success)
        self.assertEqual(["install", "verify"], calls)

    def test_unsafe_transition_is_explicitly_marked(self):
        result = TransitionManager().apply_unsafe(lambda: True, lambda: True)
        self.assertTrue(result.exposure_possible)
        self.assertEqual(["REMOVE_OLD", "INSTALL_NEW"], result.steps)


if __name__ == "__main__":
    unittest.main()
