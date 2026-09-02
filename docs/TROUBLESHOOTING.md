# Troubleshooting

## `ImportError: cannot import name ALREADY_HANDLED from eventlet.wsgi`

Start Ryu with the supplied launcher:

```bash
source .venv/bin/activate
python controller/run_ryu.py
```

Do not start this project with `ryu-manager controller/ryu_app.py`. The launcher defines the compatibility sentinel before Ryu imports its WSGI module. This specifically addresses the Ryu 4.34/Eventlet 0.33.3 issue on Python 3.10.

## Ryu installation fails while building

Ryu 4.34 expects an older Setuptools interface. Reinstall in this order:

```bash
source .venv/bin/activate
python -m pip install --upgrade pip wheel "setuptools<66"
python -m pip install -r requirements-sdn.txt
```

## `ovs-ofctl is not installed`

```bash
sudo apt-get update
sudo apt-get install -y openvswitch-switch
sudo systemctl enable --now openvswitch-switch
```

## Mininet cannot find the custom topology

Use the complete path from the repository root:

```bash
sudo .venv/bin/python topology/mininet_topology.py --pingall
```

Alternative Mininet custom-file syntax:

```bash
sudo mn --custom topology/mininet_topology.py --topo ibntopo \
  --controller remote,ip=127.0.0.1,port=6653 --switch ovsk,protocols=OpenFlow13
```

## `Address already in use` on port 6653

Check for an existing controller:

```bash
sudo ss -ltnp | grep ':6653'
```

Stop the old Ryu terminal with `Ctrl+C`, then launch one controller instance.

## Mininet reports stale interfaces or switches

```bash
sudo mn -c
sudo systemctl restart openvswitch-switch
```

## Accepted intent becomes duplicate on a second run

The `run` command records accepted policies in `data/active_policies.runtime.json`. Remove only that runtime file to start a fresh demonstration:

```bash
rm -f data/active_policies.runtime.json
```

The tracked baseline `data/active_policies.json` remains unchanged.

## The HTTP experiment does not show the expected result

Clean stale Mininet state first, confirm `curl` and Open vSwitch are installed, and run the experiment by itself:

```bash
sudo mn -c
sudo systemctl restart openvswitch-switch
sudo .venv/bin/python experiments/mininet_http_transition.py --trials 3
```

