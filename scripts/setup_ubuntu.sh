#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WITH_SDN=false
if [[ "${1:-}" == "--with-sdn" ]]; then
  WITH_SDN=true
elif [[ -n "${1:-}" ]]; then
  echo "Usage: $0 [--with-sdn]" >&2
  exit 2
fi

sudo apt-get update
sudo apt-get install -y python3 python3-venv python3-pip git curl

if [[ "$WITH_SDN" == true ]]; then
  sudo apt-get install -y mininet openvswitch-switch
  sudo systemctl enable --now openvswitch-switch
fi

cd "$PROJECT_DIR"
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip "setuptools<66" wheel
.venv/bin/python -m pip install -e ".[dev]"

if [[ "$WITH_SDN" == true ]]; then
  .venv/bin/python -m pip install -r requirements-sdn.txt
fi

echo "Setup complete. Run: source .venv/bin/activate"
echo "Then run: make test && make demo"

