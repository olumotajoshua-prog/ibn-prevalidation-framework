#!/usr/bin/env python3
"""Four-segment Mininet topology from the thesis design."""

from __future__ import annotations

import argparse

try:
    from mininet.cli import CLI
    from mininet.log import setLogLevel
    from mininet.net import Mininet
    from mininet.node import OVSSwitch, RemoteController
    from mininet.topo import Topo
except ImportError as exc:  # pragma: no cover - depends on system Mininet
    raise SystemExit("Mininet is not installed. Run scripts/setup_ubuntu.sh --with-sdn") from exc


class IBNTopology(Topo):
    """Finance, IT, Guest, and Cloud networks connected through OVS s1."""

    def build(self):
        switch = self.addSwitch("s1", protocols="OpenFlow13")
        router = self.addHost("r0", ip=None)
        hosts = [
            ("h1", "10.0.1.10/24", "10.0.1.1"),
            ("h2", "10.0.1.11/24", "10.0.1.1"),
            ("h3", "10.0.2.10/24", "10.0.2.1"),
            ("h4", "10.0.2.11/24", "10.0.2.1"),
            ("h5", "10.0.3.10/24", "10.0.3.1"),
            ("h6", "10.0.3.11/24", "10.0.3.1"),
            ("kali", "10.0.3.99/24", "10.0.3.1"),
            ("h7", "10.0.4.10/24", "10.0.4.1"),
        ]
        self.addLink(router, switch)
        for name, address, gateway in hosts:
            host = self.addHost(name, ip=address, defaultRoute=f"via {gateway}")
            self.addLink(host, switch)


def configure_router(network: Mininet) -> None:
    router = network["r0"]
    interface = "r0-eth0"
    for address in ("10.0.1.1/24", "10.0.2.1/24", "10.0.3.1/24", "10.0.4.1/24"):
        router.cmd(f"ip addr add {address} dev {interface}")
    router.cmd("sysctl -w net.ipv4.ip_forward=1")
    router.cmd("sysctl -w net.ipv4.conf.all.send_redirects=0")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--controller-ip", default="127.0.0.1")
    parser.add_argument("--controller-port", type=int, default=6653)
    parser.add_argument("--pingall", action="store_true")
    parser.add_argument("--no-cli", action="store_true")
    args = parser.parse_args()

    setLogLevel("info")
    controller = lambda name: RemoteController(
        name, ip=args.controller_ip, port=args.controller_port
    )
    network = Mininet(
        topo=IBNTopology(),
        controller=controller,
        switch=OVSSwitch,
        autoSetMacs=True,
        waitConnected=True,
    )
    try:
        network.start()
        configure_router(network)
        if args.pingall:
            network.pingAll()
        if not args.no_cli:
            CLI(network)
    finally:
        network.stop()
    return 0


topos = {"ibntopo": IBNTopology}


if __name__ == "__main__":
    raise SystemExit(main())

