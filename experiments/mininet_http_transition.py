#!/usr/bin/env python3
"""Controlled SAFE/UNSAFE HTTP policy-transition experiment.

Run only in the isolated Mininet laboratory. The script creates and removes
flows only on its own temporary switch, s1.
"""

from __future__ import annotations

import argparse
import csv
import subprocess
import time
from pathlib import Path

try:
    from mininet.log import setLogLevel
    from mininet.net import Mininet
    from mininet.node import OVSSwitch
    from mininet.topo import SingleSwitchTopo
except ImportError as exc:  # pragma: no cover - depends on system Mininet
    raise SystemExit("Mininet is not installed. Run scripts/setup_ubuntu.sh --with-sdn") from exc


SWITCH = "s1"
BASE = "priority=0,actions=NORMAL"
ALLOW = (
    "cookie=0x1,priority=200,tcp,nw_src=10.0.0.1,nw_dst=10.0.0.2,"
    "tp_dst=80,actions=NORMAL"
)
DENY = (
    "cookie=0x2,priority=300,tcp,nw_src=10.0.0.1,nw_dst=10.0.0.2,"
    "tp_dst=80,actions=drop"
)


def ofctl(operation: str, flow: str = "") -> None:
    command = ["ovs-ofctl", "-O", "OpenFlow13", operation, SWITCH]
    if flow:
        command.append(flow)
    subprocess.run(command, check=True, capture_output=True, text=True)


def reset_flows() -> None:
    ofctl("del-flows")
    ofctl("add-flow", BASE)
    ofctl("add-flow", ALLOW)


def remove_cookie(cookie: str) -> None:
    ofctl("del-flows", f"cookie={cookie}/-1")


def request_status(client) -> str:
    output = client.cmd(
        "curl --max-time 1 --silent --output /dev/null --write-out '%{http_code}' "
        "http://10.0.0.2:80 || true"
    ).strip()
    return "HTTP 200 OK" if output == "200" else "BLOCKED"


def wait_for_http(client, attempts: int = 20) -> None:
    for _ in range(attempts):
        if request_status(client) == "HTTP 200 OK":
            return
        time.sleep(0.1)
    raise RuntimeError("the temporary HTTP service did not become ready")


def run_trial(client, mode: str) -> dict[str, str]:
    reset_flows()
    before = request_status(client)
    if mode == "SAFE":
        ofctl("add-flow", DENY)
        during = request_status(client)
        remove_cookie("0x1")
    else:
        remove_cookie("0x1")
        during = request_status(client)
        ofctl("add-flow", DENY)
    after = request_status(client)
    return {"mode": mode, "before": before, "during": during, "after": after}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--trials", type=int, default=3)
    parser.add_argument("--output", type=Path, default=Path("logs/http_transition_results.csv"))
    args = parser.parse_args()
    if args.trials < 1:
        raise SystemExit("--trials must be at least 1")

    setLogLevel("warning")
    topology = SingleSwitchTopo(k=2)
    network = Mininet(
        topo=topology,
        controller=None,
        switch=OVSSwitch,
        autoSetMacs=True,
        autoStaticArp=True,
    )
    rows: list[dict[str, str | int]] = []
    try:
        network.start()
        client, server = network["h1"], network["h2"]
        server.cmd("python3 -m http.server 80 >/tmp/ibn-http-server.log 2>&1 &")
        reset_flows()
        wait_for_http(client)
        for mode in ("SAFE", "UNSAFE"):
            for trial in range(1, args.trials + 1):
                result = run_trial(client, mode)
                row = {"trial": trial, **result}
                rows.append(row)
                print(
                    f"{mode} trial {trial}: before={result['before']}, "
                    f"during={result['during']}, after={result['after']}"
                )
    finally:
        network.stop()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["trial", "mode", "before", "during", "after"])
        writer.writeheader()
        writer.writerows(rows)
    safe_exposures = sum(row["mode"] == "SAFE" and row["during"] == "HTTP 200 OK" for row in rows)
    unsafe_exposures = sum(row["mode"] == "UNSAFE" and row["during"] == "HTTP 200 OK" for row in rows)
    print(f"SAFE exposure: {safe_exposures}/{args.trials}")
    print(f"UNSAFE exposure: {unsafe_exposures}/{args.trials}")
    print(f"Results written to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
