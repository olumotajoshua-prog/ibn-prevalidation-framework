# Thesis-to-Code Traceability

| Study objective / component | Source implementation | Reproducible evidence |
|---|---|---|
| Codify ten Golden Rules | `config/golden_rules.json`, `src/ibn_prevalidator/validator.py` | `tests/test_validator.py`, `make demo` |
| Detect unsafe/conflicting intents before deployment | `validator.py`, `models.py` | TC-01 through TC-08 |
| Low-code JSON intent submission | `intentmanager.py`, `examples/`, `config/` | `python intentmanager.py` |
| Fail-closed configuration handling | `config.py`, `repository.py` | invalid/missing field and invalid JSON tests |
| Translation to OpenFlow | `installer.py` | dry-run generated flow and installer tests |
| SDN controller / observation | `controller/ryu_app.py` | Ryu switch connection log |
| Virtualized four-segment test bed | `topology/mininet_topology.py` | `--pingall`, Mininet `nodes` and `net` |
| Mandatory audit logging | `audit.py` | `logs/audit.jsonl`, assurance report tests |
| Assurance reporting | `assurance.py`, `assurancereport.py` | `ibn-framework report` |
| GR-09 install-before-remove | `transition.py` | transition tests and `transition --mode safe` |
| Direct Transition Window evaluation | `experiments/mininet_http_transition.py` | three SAFE and three UNSAFE HTTP trials |
| Unified framework execution | `cli.py`, `runframework.py` | `bash scripts/live_demo.sh` |

## Important implementation profile

Chapter Four's observed TC-08 accepts a Guest-to-IT temporary intent, while the broader design wording can be read as isolating Guest from both Finance and IT. To reproduce the observed experiment, the default GR-02 profile protects Finance. A stricter deployment can add `"IT"` to `GR-02.protected_destinations` in `config/golden_rules.json`; an automated test verifies this behavior.

The duplicate TC-02 and compliant TC-04 both use IT-to-Cloud port 8080. Their different outcomes depend on different active-policy preconditions. The scenario file records those preconditions explicitly so the evaluation is deterministic.

