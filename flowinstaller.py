#!/usr/bin/env python3
"""Validate the saved intent and install it on switch s1."""

from ibn_prevalidator.cli import main


if __name__ == "__main__":
    raise SystemExit(main(["run", "--intent", "data/intents.json", "--apply", "--switch", "s1"]))

