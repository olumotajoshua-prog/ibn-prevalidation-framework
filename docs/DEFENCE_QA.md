# Likely Demonstration Questions and Short Answers

## What is the main contribution?

The framework checks an intent before it reaches the controller. It rejects unsafe or conflicting intents, records every decision, and uses install-before-remove for safe policy replacement.

## Why did you use rules instead of AI?

Rules are transparent, deterministic, easy to audit, and suitable for a small open-source prototype. An administrator can see exactly why an intent was rejected. AI-based validation remains future work.

## What makes it low-code?

Intents and Golden Rules are external JSON files. An administrator can submit or adjust policy conditions without rewriting the main Python engine.

## How do you prevent an invalid intent from reaching the switch?

The installer accepts a `ValidationDecision`, not raw intent data. It installs only when `deployable` is true, which occurs only for an `ACCEPTED` decision.

## What does fail closed mean here?

If required fields, Golden Rules, or active-policy data are missing or malformed, the process exits with a failure and performs no activation. The error never becomes permission to deploy.

## How do you detect contradiction?

The engine compares source, destination, and service with each active policy. If the tuple is the same but the action changes from ALLOW to DENY or vice versa, GR-05 rejects it.

## What is the difference between duplicate and shadowed?

A duplicate is exactly the same tuple and action as an active policy. A shadowed policy is narrower than an already active broader rule, such as TCP 443 when an `all`-services rule already covers the same path.

## Why is a shadowed intent flagged rather than accepted?

It may be unnecessary or misleading. The framework requires administrator review so it does not silently add policy clutter or hide a priority problem.

## What is the Transition Window?

It is the interval after an old rule is removed but before its replacement is active. During that gap, traffic may receive unintended access.

## How does GR-09 close the Transition Window?

It installs the replacement, verifies it, and removes the old policy only after verification succeeds. If verification fails, the old policy stays in place.

## What did the HTTP experiment prove?

With the same hosts, service, and switch, SAFE ordering produced no observed exposure in three trials, while the controlled UNSAFE ordering produced temporary HTTP access in all three trials. The deliberate difference was operation order.

## Why are TC-02 and TC-04 both IT-to-Cloud port 8080 but different?

TC-02 includes an identical active policy, so it is a duplicate. TC-04 starts without that active policy, so it is a new compliant intent. Each scenario stores its precondition explicitly.

## Why can the demonstrated Guest-to-IT temporary intent pass?

The Chapter Four test profile configures Finance as the protected GR-02 destination, matching the observed TC-08 result. The rule is configurable; adding IT to `protected_destinations` makes the stricter isolation profile reject it.

## Is this production ready?

No. It is a working academic prototype validated in an isolated virtual SDN environment. Production use would require authentication, distributed state, stronger policy semantics, scale testing, and controller-specific deployment verification.

