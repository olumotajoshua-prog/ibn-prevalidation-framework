# Live Demonstration Guide

This plan gives a clear 7-10 minute demonstration with a shorter fallback if Ryu or Mininet is unavailable.

## Before the presentation

From the repository directory:

```bash
source .venv/bin/activate
bash scripts/check_repository.sh
```

Close unrelated applications, enlarge the terminal font, and keep three terminals open in the project directory.

## Part 1 - Introduce the framework (about 45 seconds)

Say:

> My project adds a security checkpoint before an intent reaches the network. The administrator submits a JSON intent. The Python Validation Engine checks it against ten Golden Rules and currently active policies. A rejected or shadowed intent is stopped and logged. Only an accepted intent reaches the flow installer. GR-09 also uses install-before-remove to prevent a Transition Window during policy updates.

Show `config/golden_rules.json` and the repository folders.

## Part 2 - Prove the code with automated tests (about 1 minute)

Run:

```bash
make test
```

Say:

> These tests cover the rules, fail-closed behavior, conflict detection, activation boundary, audit report, and safe transition ordering. They prove that the result is repeatable rather than only a screenshot.

## Part 3 - Run the eight thesis scenarios (about 1 minute)

Run:

```bash
make demo
```

Point to `8/8 scenarios passed`.

Say:

> Each case has an independent active-policy state. This lets the same IT-to-Cloud request be tested once as a duplicate and once as a new compliant request without one test contaminating the other.

## Part 4 - Show a rejected intent (about 1 minute)

Show the input:

```bash
sed -n '1,80p' examples/rejected_guest_finance.json
```

Run:

```bash
ibn-framework validate \
  --intent examples/rejected_guest_finance.json \
  --policies data/active_policies.json
```

The command returns exit code 2 because the intent is non-deployable. Point to `REJECTED`, `GR-02`, and `Guest cannot access Finance`.

Say:

> This request is blocked before activation, so an unsafe policy never reaches the switch.

## Part 5 - Show an accepted intent and activation output (about 1 minute)

Run:

```bash
ibn-framework run --intent examples/compliant_it_cloud.json
```

Point to `ACCEPTED`, `deployable: true`, and the generated OpenFlow expression.

Say:

> The default mode is a dry run for safety. It still performs translation, policy-state recording, and auditing. On the live Mininet switch, the same command uses `--apply --switch s1`.

## Part 6 - Show GR-09 Transition Atomicity (about 1 minute)

Run:

```bash
ibn-framework transition --mode safe
```

Point to the step order:

```text
INSTALL_NEW
VERIFY_NEW
REMOVE_OLD
```

Say:

> Verification is a gate. If the new rule cannot be verified, the code does not remove the old rule. That preserves policy coverage and closes the Transition Window.

## Part 7 - Full Mininet/Ryu evidence (2-4 minutes)

Terminal 1:

```bash
source .venv/bin/activate
python controller/run_ryu.py
```

Terminal 2:

```bash
sudo .venv/bin/python topology/mininet_topology.py --pingall
```

Point to the Ryu switch-connection message and Mininet connectivity result.

Optional direct policy installation from Terminal 3:

```bash
source .venv/bin/activate
ibn-framework run --intent examples/compliant_it_cloud.json --apply --switch s1
sudo ovs-ofctl -O OpenFlow13 dump-flows s1
```

## Part 8 - Direct HTTP Transition Window experiment

After closing the four-segment Mininet topology, run:

```bash
sudo .venv/bin/python experiments/mininet_http_transition.py --trials 3
```

Say:

> The SAFE order blocks the HTTP service throughout the update, producing zero exposures. The controlled UNSAFE baseline removes the old rule first, producing temporary HTTP access in the three trials. The source, destination, service, and switch are unchanged; only the update order changes.

Expected summary:

```text
SAFE exposure: 0/3
UNSAFE exposure: 3/3
```

## Part 9 - Finish with assurance evidence (about 30 seconds)

Run:

```bash
ibn-framework report
```

Say:

> The assurance stage summarizes actual validation and transition events from the append-only audit trail. This provides traceability and supports continuous compliance.

## One-command core fallback

If the full SDN environment cannot start, run:

```bash
bash scripts/live_demo.sh
```

This still proves the complete core pipeline, eight scenarios, rejected and accepted decisions, safe transition ordering, and assurance reporting. Explain that Mininet/Ryu is an integration layer, while the security decision is made before activation.

## Screenshots to capture

Capture these six pieces of evidence for your appendix or slides:

1. Repository root on GitHub, showing folders and README.
2. GitHub Actions test run with a green check.
3. `8/8 scenarios passed` in the terminal.
4. A GR-02 rejected intent and reason.
5. Ryu switch connection plus Mininet topology/ping result.
6. `SAFE exposure: 0/3` and `UNSAFE exposure: 3/3`.

