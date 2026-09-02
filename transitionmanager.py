#!/usr/bin/env python3
"""Run the GR-09 safe transition-order demonstration."""

from ibn_prevalidator.cli import main


if __name__ == "__main__":
    raise SystemExit(main(["transition", "--mode", "safe"]))

