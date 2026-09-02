#!/usr/bin/env python3
"""Unified Translation -> Validation -> Activation -> Assurance runner."""

import sys

from ibn_prevalidator.cli import main


if __name__ == "__main__":
    arguments = sys.argv[1:] or ["run", "--intent", "examples/compliant_it_cloud.json"]
    raise SystemExit(main(arguments))

