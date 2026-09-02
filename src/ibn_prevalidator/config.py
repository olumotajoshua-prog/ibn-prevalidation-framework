"""Configuration loading with fail-closed error handling."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class ConfigurationError(RuntimeError):
    """Raised when security configuration cannot be trusted."""


def load_json(path: str | Path) -> Any:
    target = Path(path)
    try:
        with target.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise ConfigurationError(f"could not load {target}: {exc}") from exc


def save_json(path: str | Path, value: Any) -> None:
    """Atomically save JSON so a partial write never becomes active state."""

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(target.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, sort_keys=False)
        handle.write("\n")
    temporary.replace(target)


def load_rules(path: str | Path) -> dict[str, dict[str, Any]]:
    value = load_json(path)
    if not isinstance(value, dict):
        raise ConfigurationError("Golden Rules must be a JSON object")
    for rule_id in [f"GR-{number:02d}" for number in range(1, 11)]:
        if rule_id not in value or not isinstance(value[rule_id], dict):
            raise ConfigurationError(f"missing or invalid rule definition: {rule_id}")
    return value


def rule_enabled(rules: dict[str, dict[str, Any]], rule_id: str) -> bool:
    return bool(rules.get(rule_id, {}).get("enabled", False))

