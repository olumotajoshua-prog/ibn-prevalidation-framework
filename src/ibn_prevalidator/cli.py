"""Command-line interface and unified framework runner."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .assurance import write_assurance_report
from .audit import AuditLogger
from .config import ConfigurationError, load_json, load_rules
from .installer import DryRunInstaller, OVSInstaller
from .models import Intent
from .repository import PolicyRepository, StateRepository
from .scenarios import run_scenarios
from .transition import TransitionManager
from .validator import ValidationEngine


DEFAULT_RULES = Path("config/golden_rules.json")
DEFAULT_POLICIES = Path("data/active_policies.runtime.json")
DEFAULT_AUDIT = Path("logs/audit.jsonl")


def _print_json(value: Any) -> None:
    print(json.dumps(value, indent=2, sort_keys=False))


def _build_engine(path: Path) -> ValidationEngine:
    return ValidationEngine(load_rules(path))


def _load_intent(path: Path) -> dict[str, Any]:
    value = load_json(path)
    if not isinstance(value, dict):
        raise ConfigurationError("intent file must be a JSON object")
    return value


def command_validate(args: argparse.Namespace) -> int:
    engine = _build_engine(args.rules)
    policies = load_json(args.policies) if args.policies.exists() else []
    decision = engine.validate(_load_intent(args.intent), policies)
    AuditLogger(args.audit).decision(decision)
    StateRepository(args.state_dir).save_decision(decision)
    _print_json(decision.to_dict())
    return 0 if decision.deployable else 2


def command_run(args: argparse.Namespace) -> int:
    engine = _build_engine(args.rules)
    policy_store = PolicyRepository(args.policies)
    audit = AuditLogger(args.audit)
    intent = _load_intent(args.intent)
    decision = engine.validate(intent, policy_store.list())
    audit.decision(decision)
    state = StateRepository(args.state_dir)
    state.save_intent(decision.intent)
    state.save_decision(decision)
    result: dict[str, Any] = {"decision": decision.to_dict(), "installation": None}
    if decision.deployable:
        installer = OVSInstaller(policy_store, audit, args.switch) if args.apply else DryRunInstaller(policy_store, audit)
        result["installation"] = installer.install(decision).to_dict()
    _print_json(result)
    return 0 if decision.deployable else 2


def command_scenarios(args: argparse.Namespace) -> int:
    engine = _build_engine(args.rules)
    results = run_scenarios(engine, args.file)
    print("\nGolden Rules Validation Scenarios")
    print("=" * 78)
    for result in results:
        marker = "PASS" if result.passed else "FAIL"
        print(f"{result.scenario_id:<6} {marker:<4} {result.observed:<18} {result.title}")
        print(f"       {result.reason}")
    passed = sum(result.passed for result in results)
    print("-" * 78)
    print(f"Result: {passed}/{len(results)} scenarios passed")
    return 0 if passed == len(results) else 1


def command_report(args: argparse.Namespace) -> int:
    report = write_assurance_report(AuditLogger(args.audit), args.output)
    _print_json(report)
    return 0


def command_transition(args: argparse.Namespace) -> int:
    audit = AuditLogger(args.audit)
    manager = TransitionManager(audit)

    def operation(name: str):
        def execute() -> bool:
            print(f"  {name}")
            return True
        return execute

    if args.mode == "safe":
        result = manager.apply_safe(
            operation("Install new policy"),
            operation("Verify new policy"),
            operation("Remove old policy"),
        )
    else:
        result = manager.apply_unsafe(
            operation("Remove old policy"),
            operation("Install new policy"),
        )
    _print_json(result.to_dict())
    return 0 if result.success else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ibn-framework",
        description="Pre-validate network intents before SDN activation.",
    )
    parser.add_argument("--rules", type=Path, default=DEFAULT_RULES)
    parser.add_argument("--audit", type=Path, default=DEFAULT_AUDIT)
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate = subparsers.add_parser("validate", help="validate one JSON intent")
    validate.add_argument("--intent", type=Path, required=True)
    validate.add_argument("--policies", type=Path, default=DEFAULT_POLICIES)
    validate.add_argument("--state-dir", type=Path, default=Path("data"))
    validate.set_defaults(handler=command_validate)

    run = subparsers.add_parser("run", help="validate and activate one intent")
    run.add_argument("--intent", type=Path, required=True)
    run.add_argument("--policies", type=Path, default=DEFAULT_POLICIES)
    run.add_argument("--state-dir", type=Path, default=Path("data"))
    run.add_argument("--apply", action="store_true", help="apply to Open vSwitch; default is dry-run")
    run.add_argument("--switch", default="s1")
    run.set_defaults(handler=command_run)

    scenarios = subparsers.add_parser("scenarios", help="run reproducible validation scenarios")
    scenarios.add_argument("--file", type=Path, default=Path("scenarios/scenarios.json"))
    scenarios.set_defaults(handler=command_scenarios)

    report = subparsers.add_parser("report", help="generate an assurance report")
    report.add_argument("--output", type=Path, default=Path("reports/assurance_report.json"))
    report.set_defaults(handler=command_report)

    transition = subparsers.add_parser("transition", help="show safe or unsafe update ordering")
    transition.add_argument("--mode", choices=("safe", "unsafe"), default="safe")
    transition.set_defaults(handler=command_transition)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.handler(args))
    except (ConfigurationError, ValueError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
