#!/usr/bin/env python3
"""Start Ryu 4.34 with the Eventlet compatibility shim applied first."""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("EVENTLET_NO_GREENDNS", "yes")

import eventlet.wsgi

if not hasattr(eventlet.wsgi, "ALREADY_HANDLED"):
    eventlet.wsgi.ALREADY_HANDLED = object()

from ryu.cmd import manager


if __name__ == "__main__":
    app = Path(__file__).with_name("ryu_app.py").resolve()
    sys.argv = ["ryu-manager", "--ofp-tcp-listen-port", "6653", str(app), *sys.argv[1:]]
    manager.main()

