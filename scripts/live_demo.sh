#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_DIR"

PYTHON_BIN="${PYTHON_BIN:-python3}"
export PYTHONPATH="$PROJECT_DIR/src"
DEMO_WORKSPACE="$(mktemp -d /tmp/ibn-live-demo-XXXXXX)"
trap 'rm -rf -- "$DEMO_WORKSPACE"' EXIT
DEMO_AUDIT="$DEMO_WORKSPACE/audit.jsonl"
DEMO_POLICIES="$DEMO_WORKSPACE/active_policies.json"
DEMO_STATE="$DEMO_WORKSPACE/state"

echo "STEP 1/5 - Automated test suite"
"$PYTHON_BIN" -m unittest discover -s tests -v

echo
echo "STEP 2/5 - Eight thesis validation scenarios"
"$PYTHON_BIN" -m ibn_prevalidator.cli scenarios --file scenarios/scenarios.json

echo
echo "STEP 3/5 - Rejected Guest-to-Finance intent"
set +e
"$PYTHON_BIN" -m ibn_prevalidator.cli \
  --audit "$DEMO_AUDIT" \
  validate --intent examples/rejected_guest_finance.json \
  --policies data/active_policies.json --state-dir "$DEMO_STATE/rejected"
REJECT_STATUS=$?
set -e
if [[ "$REJECT_STATUS" -ne 2 ]]; then
  echo "Expected validation exit code 2; received $REJECT_STATUS" >&2
  exit 1
fi

echo
echo "STEP 4/5 - Accepted intent and dry-run activation"
"$PYTHON_BIN" -m ibn_prevalidator.cli \
  --audit "$DEMO_AUDIT" \
  run --intent examples/compliant_it_cloud.json \
  --policies "$DEMO_POLICIES" --state-dir "$DEMO_STATE/accepted"

echo
echo "STEP 5/5 - GR-09 safe transition and assurance report"
"$PYTHON_BIN" -m ibn_prevalidator.cli \
  --audit "$DEMO_AUDIT" transition --mode safe
"$PYTHON_BIN" -m ibn_prevalidator.cli \
  --audit "$DEMO_AUDIT" report --output reports/demo_assurance_report.json

echo
echo "Demo complete. Open reports/demo_assurance_report.json for the final evidence."
