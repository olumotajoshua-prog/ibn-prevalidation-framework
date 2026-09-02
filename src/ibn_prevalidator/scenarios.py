"""Reproducible execution of the thesis validation scenarios."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .config import load_json
from .models import ValidationStatus
from .validator import ValidationEngine


@dataclass(slots=True)
class ScenarioResult:
    scenario_id: str
    title: str
    expected: str
    observed: str
    passed: bool
    reason: str


def run_scenarios(engine: ValidationEngine, path: str | Path) -> list[ScenarioResult]:
    value = load_json(path)
    if not isinstance(value, list):
        raise ValueError("scenario file must contain a JSON array")
    results: list[ScenarioResult] = []
    valid_statuses = {status.value for status in ValidationStatus}
    for item in value:
        expected = str(item["expected_status"])
        if expected not in valid_statuses:
            raise ValueError(f"invalid expected status in {item.get('id')}: {expected}")
        decision = engine.validate(item["intent"], item.get("active_policies", []))
        results.append(
            ScenarioResult(
                scenario_id=str(item["id"]),
                title=str(item["title"]),
                expected=expected,
                observed=decision.status.value,
                passed=decision.status.value == expected,
                reason=decision.reason,
            )
        )
    return results

