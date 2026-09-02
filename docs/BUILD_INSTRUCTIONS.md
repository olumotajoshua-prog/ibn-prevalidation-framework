# Build Instructions

## 1. Supported environment

The core validator runs on Linux, macOS, or Windows with Python 3.10+. The full network demonstration is designed for Ubuntu 22.04 LTS with Mininet, Open vSwitch, and Ryu 4.34.

Recommended Ubuntu resources:

- 2 CPU cores
- 4 GB RAM
- 15 GB free disk space
- Internet access during initial package installation

## 2. Clone and verify the source

```bash
git clone https://github.com/olumotajoshua-prog/ibn-prevalidation-framework.git
cd ibn-prevalidation-framework
git status
```

`git status` should show a clean `main` branch.

## 3. Core installation

Automated method:

```bash
bash scripts/setup_ubuntu.sh
source .venv/bin/activate
```

Manual method:

```bash
sudo apt-get update
sudo apt-get install -y python3 python3-venv python3-pip git curl
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip "setuptools<66" wheel
python -m pip install -e ".[dev]"
```

## 4. Build and core verification

```bash
python -m compileall -q src controller topology experiments *.py
make test
make demo
```

Success criteria:

- Python compilation exits with code 0.
- All automated tests report `OK`.
- Scenario runner reports `8/8 scenarios passed`.

Run the combined repository check:

```bash
bash scripts/check_repository.sh
```

## 5. Full SDN installation

Automated method:

```bash
bash scripts/setup_ubuntu.sh --with-sdn
source .venv/bin/activate
```

Manual method:

```bash
sudo apt-get update
sudo apt-get install -y mininet openvswitch-switch curl
sudo systemctl enable --now openvswitch-switch
source .venv/bin/activate
python -m pip install -r requirements-sdn.txt
```

Verify versions:

```bash
python --version
python -m pip show ryu eventlet
mn --version
ovs-vsctl --version
sudo systemctl is-active openvswitch-switch
```

## 6. Start the complete topology

Terminal 1:

```bash
source .venv/bin/activate
python controller/run_ryu.py
```

Terminal 2:

```bash
sudo .venv/bin/python topology/mininet_topology.py --pingall
```

The topology contains:

| Segment | Hosts | Subnet |
|---|---|---|
| Finance | h1, h2 | 10.0.1.0/24 |
| IT | h3, h4 | 10.0.2.0/24 |
| Guest | h5, h6, kali | 10.0.3.0/24 |
| Cloud | h7 | 10.0.4.0/24 |

The `r0` namespace provides routing between the logical subnets, while `s1` is the OpenFlow 1.3 switch connected to Ryu.

## 7. Stop and clean the laboratory

Exit the Mininet prompt:

```text
exit
```

If Mininet was interrupted unexpectedly:

```bash
sudo mn -c
```

The cleanup command removes stale Mininet namespaces, links, and test switches. It does not delete repository files.
