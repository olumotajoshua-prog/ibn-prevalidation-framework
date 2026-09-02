#!/usr/bin/env python3
"""Legacy-compatible entry point for the Golden Rules engine."""

from ibn_prevalidator.cli import main


if __name__ == "__main__":
    raise SystemExit(main(["validate", "--intent", "data/intents.json"]))

