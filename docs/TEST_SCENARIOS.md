# Test Scenarios

## Chapter Four validation matrix

| ID | Submitted intent | Active-policy precondition | Rule | Expected |
|---|---|---|---|---|
| TC-01 | Guest -> Finance, TCP 80, ALLOW | None | GR-02 | REJECTED |
| TC-02 | IT -> Cloud, TCP 8080, ALLOW | Identical ALLOW exists | GR-06 | REJECTED |
| TC-03 | IT -> Cloud, TCP 8080, DENY | Same tuple ALLOW exists | GR-05 | REJECTED |
| TC-04 | IT -> Cloud, TCP 8080, ALLOW | None | All | ACCEPTED |
| TC-05 | IT -> Finance, all services, ALLOW | None | GR-03 | REJECTED |
| TC-06 | Guest -> Cloud, TCP 443, ALLOW | None | GR-04 | REJECTED |
| TC-07 | IT -> Cloud, TCP 443, ALLOW | Broader IT -> Cloud/all exists | GR-07 | FLAGGED_SHADOWED |
| TC-08 | Guest -> IT, TCP 80, temporary ALLOW | No expiry provided | GR-10 | ACCEPTED with 24-hour expiry |

Run the matrix:

```bash
make demo
```

Each case defines its own `active_policies` list in `scenarios/scenarios.json`. This prevents one test from changing the preconditions of another and resolves the otherwise ambiguous use of IT-to-Cloud port 8080 as both a duplicate and a new policy.

## Additional automated cases

The test suite also verifies:

- Missing service fails closed under GR-01.
- An invalid action is rejected.
- GR-02 protected destinations can be changed in JSON.
- GR-08 marks accepted intents for auditing.
- GR-10 creates a timezone-aware expiry approximately 24 hours ahead.
- Shadowed policies are not automatically deployed.
- Invalid active-policy JSON fails closed.
- Invalid TCP ports cannot be translated to OpenFlow.
- Rejected intents cannot reach the installer.
- SAFE transition verification failure keeps the old policy in place.
- Assurance reports count accepted and rejected decisions.

Run all cases:

```bash
make test
```

## Transition Window cases

| Mode | Sequence | Expected service state during transition |
|---|---|---|
| SAFE | Install DENY -> verify DENY -> remove ALLOW | Blocked |
| UNSAFE | Remove ALLOW -> install DENY | Temporarily reachable |

Run three isolated HTTP trials per mode:

```bash
sudo .venv/bin/python experiments/mininet_http_transition.py --trials 3
```

Results are written to `logs/http_transition_results.csv`.

