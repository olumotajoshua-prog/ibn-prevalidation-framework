"""JSON-backed storage for submitted intents and active policies."""

from __future__ import annotations

from pathlib import Path

from .config import ConfigurationError, load_json, save_json
from .models import Intent, Policy, ValidationDecision


class PolicyRepository:
    def __init__(self, path: str | Path = "data/active_policies.json") -> None:
        self.path = Path(path)

    def list(self) -> list[Policy]:
        if not self.path.exists():
            return []
        value = load_json(self.path)
        if not isinstance(value, list):
            raise ConfigurationError("active policies must be a JSON array")
        return [Policy.from_mapping(item) for item in value]

    def add(self, intent: Intent) -> Policy:
        policies = self.list()
        policy = Policy.from_mapping(intent.to_dict())
        policies.append(policy)
        save_json(self.path, [item.to_dict() for item in policies])
        return policy

    def replace_all(self, policies: list[Policy]) -> None:
        save_json(self.path, [policy.to_dict() for policy in policies])


class StateRepository:
    def __init__(self, directory: str | Path = "data") -> None:
        self.directory = Path(directory)

    def save_intent(self, intent: Intent) -> Path:
        path = self.directory / "intents.json"
        save_json(path, intent.to_dict())
        return path

    def save_decision(self, decision: ValidationDecision) -> Path:
        path = self.directory / "last_decision.json"
        save_json(path, decision.to_dict())
        return path

