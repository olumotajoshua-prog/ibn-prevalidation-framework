#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_DIR"
export PYTHONPATH="$PROJECT_DIR/src"

python3 -m compileall -q src controller topology experiments *.py
python3 -m unittest discover -s tests -v
python3 -m ibn_prevalidator.cli scenarios --file scenarios/scenarios.json

required=(
  README.md LICENSE pyproject.toml Makefile
  config/golden_rules.json scenarios/scenarios.json
  controller/ryu_app.py topology/mininet_topology.py
  experiments/mininet_http_transition.py docs/LIVE_DEMO.md
)
for file in "${required[@]}"; do
  [[ -f "$file" ]] || { echo "Missing required file: $file" >&2; exit 1; }
done

echo "Repository validation passed."

