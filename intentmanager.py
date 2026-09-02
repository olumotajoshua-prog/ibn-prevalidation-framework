#!/usr/bin/env python3
"""Legacy-compatible interactive intent submission module."""

from pathlib import Path

from ibn_prevalidator.config import save_json
from ibn_prevalidator.models import Intent


def main() -> int:
    print("=== Intent Submission ===")
    intent = Intent.from_mapping(
        {
            "source": input("Source (Guest/IT/Finance): "),
            "destination": input("Destination (Finance/IT/Cloud): "),
            "service": input("Service port: "),
            "action": input("Action (ALLOW/DENY): "),
            "temporary": input("Temporary access? (y/N): ").strip().lower() == "y",
        }
    )
    target = Path("data/intents.json")
    save_json(target, intent.to_dict())
    print(f"Intent saved successfully to {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

