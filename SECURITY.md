# Security Policy

This repository is an academic prototype for an isolated Mininet/Open vSwitch laboratory.

- Core execution defaults to dry-run activation.
- `--apply` must be used only on a switch the operator is authorized to manage.
- Do not commit passwords, tokens, virtual-machine images, or packet captures with private traffic.
- Review `config/golden_rules.json` and generated OpenFlow expressions before any non-laboratory use.
- Report a suspected source-code vulnerability privately to the repository owner rather than including sensitive exploitation details in a public issue.

