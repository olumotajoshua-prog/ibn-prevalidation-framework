# Pre-Validation Framework for Intent-Based Networking

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.22261982.svg)](https://doi.org/10.5281/zenodo.22261982)

Complete source-code repository for:

> **Design and Implementation of a Pre-Validation Framework for Intent-Based Networking (IBN) to Enhance Automated Compliance**

Author: **Joshua Olatunde Olumota**  
Degree: **B.Sc. Cybersecurity**  
Year: **2026**

The framework places a rule-based security checkpoint between intent submission and SDN activation. It accepts a JSON intent, evaluates it against ten configurable Golden Rules and active policies, records the decision, and installs only an accepted intent. It also demonstrates how install-before-remove policy replacement prevents the Transition Window.

## What is included

- All Python modules named in the thesis: intent manager, validation engine, flow installer, assurance report, transition manager, Ryu application, Mininet topology, and unified runner.
- Externalized `golden_rules.json` configuration for GR-01 through GR-10.
- Eight reproducible Chapter Four validation scenarios.
- Unit and pipeline tests for validation, audit, activation, assurance, and policy transitions.
- Ryu 4.34/OpenFlow 1.3 controller and an Eventlet compatibility launcher.
- Full Finance, IT, Guest, and Cloud Mininet topology.
- A controlled three-trial SAFE/UNSAFE HTTP exposure experiment.
- Ubuntu setup, build, live-demo, GitHub, troubleshooting, and evidence-capture instructions.
- GitHub Actions continuous-integration workflow.

## Framework flow

```mermaid
flowchart TD
    A["Administrator submits JSON intent"] --> B["Golden Rules validation"]
    B --> C{"Decision"}
    C -->|Rejected| D["Block and audit"]
    C -->|Shadowed| E["Flag for review"]
    C -->|Accepted| F["Translate to OpenFlow"]
    F --> G["Dry-run or OVS activation"]
    G --> H["Audit and assurance report"]
```

The default mode is a safe **dry run**, so the full validation pipeline can be demonstrated without Mininet, Ryu, root permission, or network changes. The Open vSwitch mode is enabled only with `--apply`.

## Live web demonstration

An interactive, publicly accessible demonstration is available at:

**[Open the IBN Pre-Validation Live Demo](https://olumotajoshua-prog.github.io/ibn-prevalidation-framework/)**

The web demonstration mirrors the repository's Golden Rules and eight thesis scenarios. It runs as a safe simulation and does not connect to or modify a real network.

## Quick start: core demonstration

Requirements: Git and Python 3.10 or later.

```bash
git clone https://github.com/olumotajoshua-prog/ibn-prevalidation-framework.git
cd ibn-prevalidation-framework
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip "setuptools<66" wheel
python -m pip install -e ".[dev]"
```

Run all checks and all eight thesis scenarios:

```bash
make test
make demo
```

Run the prepared five-step demonstration:

```bash
bash scripts/live_demo.sh
```

Expected scenario summary:

```text
Result: 8/8 scenarios passed
```

## Run one intent

Rejected Guest-to-Finance request:

```bash
ibn-framework validate \
  --intent examples/rejected_guest_finance.json \
  --policies data/active_policies.json
```

Accepted IT-to-Cloud request with dry-run activation:

```bash
ibn-framework run --intent examples/compliant_it_cloud.json
```

The accepted request is converted to an OpenFlow expression, written to runtime policy state, and logged without changing a switch.

Generate an assurance report:

```bash
ibn-framework report
```

## Full Ubuntu 22.04 SDN laboratory

The setup script installs the exact platform family used in the thesis: Mininet, Open vSwitch, Ryu 4.34, Python, and the project.

```bash
bash scripts/setup_ubuntu.sh --with-sdn
source .venv/bin/activate
make test
```

Open two terminals in the repository.

Terminal 1 - start the custom Ryu controller:

```bash
source .venv/bin/activate
python controller/run_ryu.py
```

Terminal 2 - start the Mininet topology and test connectivity:

```bash
sudo .venv/bin/python topology/mininet_topology.py --pingall
```

At the `mininet>` prompt, inspect the nodes and connectivity:

```text
nodes
net
h3 ping -c 2 10.0.4.10
```

In a third terminal, apply an accepted intent to switch `s1`:

```bash
source .venv/bin/activate
ibn-framework run --intent examples/compliant_it_cloud.json --apply --switch s1
sudo ovs-ofctl -O OpenFlow13 dump-flows s1
```

## Direct Transition Window experiment

This isolated Mininet experiment reproduces the Chapter Four HTTP result. It starts a temporary two-host topology and local HTTP service, performs three SAFE and three UNSAFE trials, then cleans up Mininet.

```bash
sudo .venv/bin/python experiments/mininet_http_transition.py --trials 3
```

Expected result:

```text
SAFE exposure: 0/3
UNSAFE exposure: 3/3
```

The SAFE sequence is `install new -> verify new -> remove old`. The UNSAFE sequence is included only as the controlled experimental baseline.

## Golden Rules

| ID | Enforcement |
|---|---|
| GR-01 | Reject missing fields or invalid actions (Default Deny) |
| GR-02 | Isolate Guest from configured sensitive destinations |
| GR-03 | Reject blanket ALLOW access to Finance |
| GR-04 | Allow Cloud access only from IT or Finance |
| GR-05 | Reject a contradictory active policy |
| GR-06 | Reject an identical duplicate policy |
| GR-07 | Flag a policy shadowed by a broader active rule |
| GR-08 | Audit every validation decision and accepted intent |
| GR-09 | Install and verify the new rule before removing the old rule |
| GR-10 | Add a 24-hour expiry to Guest/temporary access when absent |

Rules and parameters are edited in [`config/golden_rules.json`](config/golden_rules.json), without changing Python source code.

## Repository layout

```text
ibn-prevalidation-framework/
├── config/                     Golden Rules configuration
├── controller/                 Ryu 4.34 OpenFlow controller
├── data/                       Baseline and runtime JSON state
├── docs/                       Build, test, demo, and traceability guides
├── examples/                   Ready-to-run intent files
├── experiments/                Direct HTTP Transition Window experiment
├── scenarios/                  Eight Chapter Four scenarios
├── scripts/                    Setup, demo, and repository checks
├── src/ibn_prevalidator/       Reusable framework package
├── tests/                      Automated unit and pipeline tests
├── topology/                   Four-segment Mininet topology
├── intentmanager.py            Interactive thesis-compatible entry point
├── validationengine.py         Validation entry point
├── flowinstaller.py            OVS activation entry point
├── assurancereport.py          Assurance entry point
├── transitionmanager.py        GR-09 entry point
├── ryuapp.py                   Ryu compatibility import
└── runframework.py             Unified framework entry point
```

## Test scenarios

The exact inputs, active-policy preconditions, and expected outcomes are in [`scenarios/scenarios.json`](scenarios/scenarios.json). Each scenario carries its own active-policy state so duplicate, contradiction, compliant, and shadowing results remain reproducible and independent.

See [`docs/TEST_SCENARIOS.md`](docs/TEST_SCENARIOS.md) for the full matrix.

## Upload this repository to GitHub

Create an empty repository named `ibn-prevalidation-framework` on GitHub, without adding a README or license there. Then run:

```bash
git init
git add .
git commit -m "Complete IBN pre-validation framework"
git branch -M main
git remote add origin https://github.com/olumotajoshua-prog/ibn-prevalidation-framework.git
git push -u origin main
```

Confirm the GitHub **Actions** tab shows the test workflow passing. Do not upload virtual machines, `.venv`, packet captures containing private traffic, passwords, or access tokens.

## Documentation

- [`docs/BUILD_INSTRUCTIONS.md`](docs/BUILD_INSTRUCTIONS.md) - clean installation and build verification.
- [`docs/LIVE_DEMO.md`](docs/LIVE_DEMO.md) - exact terminal sequence and presentation script.
- [`docs/TEST_SCENARIOS.md`](docs/TEST_SCENARIOS.md) - expected and observed validation cases.
- [`docs/THESIS_TRACEABILITY.md`](docs/THESIS_TRACEABILITY.md) - objectives mapped to source and evidence.
- [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md) - Ryu, Eventlet, OVS, and Mininet fixes.
- [`docs/GITHUB_UPLOAD.md`](docs/GITHUB_UPLOAD.md) - command-line and web upload steps.
- [`docs/DEFENCE_QA.md`](docs/DEFENCE_QA.md) - short answers to likely examiner questions.

## Citation and permanent archive

Version 1.0.0 is permanently archived on Zenodo:

**DOI:** [10.5281/zenodo.22261982](https://doi.org/10.5281/zenodo.22261982)

Citation metadata is also provided in [`CITATION.cff`](CITATION.cff).

## Safety and scope

This project is an academic prototype for an isolated virtual laboratory. It validates a defined rule set and demonstrates policy-ordering behavior; it is not a production authorization system. Review generated flows before using `--apply` on any switch outside the supplied Mininet environment.

## License

MIT License. See [`LICENSE`](LICENSE).
