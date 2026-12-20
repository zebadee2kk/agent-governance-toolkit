# Agent Governance Toolkit

Manifest validation, advisory policy, and snapshot-based read-only reconciliation.

**Release candidate 1.0.0rc1; not a stable v1.0 release.** This is a minimal portable implementation; existing private infrastructure, data, accounts and configurations are not bundled.

## Tested environments

The [public RC CI](https://github.com/zebadee2kk/agent-governance-toolkit/actions/runs/50516197362) passed Ubuntu Python 3.11/3.12/3.13, macOS Python 3.12 and Windows Python 3.12. Other runtime/OS combinations are not qualified.

## Quickstart
Python 3.11+ (local verification on Python 3.12 and 3.13 Linux).
```bash
python -m pip install .
agent-governance-toolkit demo
agent-governance-toolkit validate examples/declared.json
agent-governance-toolkit evaluate examples/declared.json --agent sample-agent --tool sample-tool
agent-governance-toolkit plan examples/declared.json examples/observed.json --observed-at 2026-01-01T11:00:00Z --now 2026-01-01T12:00:00Z
```
The explicit `--now` is for deterministic synthetic simulation only. For real review omit it so the local clock checks observation freshness.

## Manifest contract
Schema version 1 is a strict object with arrays:
- agents: id, owner, role, runtime (safe labels), enabled (boolean);
- tools: id, capability, approval_required (boolean);
- rules: agent_id, tool_id, effect (allow/deny), approval_required (boolean).

Unknown/missing fields, wrong types, duplicate identities/rules and unknown references are invalid. No secrets or runtime payload fields. IDs are explicitly supplied operator data; use synthetic values for demos.

## Function and limitations
- Deterministic advisory decisions: invalid/unknown/disabled/default deny, explicit deny overrides allow, approval-required tools/rules return review (never automatically approved). Returns a decision, not an enforcement engine; callers must enforce it and validate real authority separately. The CLI emits a fixed-schema advisory audit observation (no identifiers).
- Read-only plan compares valid explicit declared and observed snapshots. Freshness checked against wall clock by default; canonical hashes bind exact semantic manifests, observed timestamp and planned changes. Recompute via `verify_plan` after any revision. A digest is not authentication or proof of evidence.
- Default aggregate coverage report omits identifiers and record values, and distinguishes missing/stale/invalid evidence from matching snapshots. Plan CLI can opt in to local identifiers with `--include-identifiers`; never place that output into shared logs.
- No runtime discovery, administrative credentials, secret integration, deployment or apply operation. Snapshot-match results are **not** live runtime verification. Human authorization and deployment are out of scope for this release.

- The freshness limit is carried in the plan and bound into its digest. Plan verification reuses that limit and rejects a mismatched explicit expected policy. CLI inputs must be regular files; exit code 0 for advisory operations means a report was produced, not authorization or successful runtime reconciliation.

### Assemble inventory fragments from multiple sources

Compose explicitly supplied version-1 inventory fragments into one manifest. For example:

```sh
agent-governance-toolkit assemble --input examples/fragment-agents.json --input examples/fragment-policy.json
```

Each fragment contains schema_version, agents, tools and rules arrays (which may be empty). The combined manifest is strictly validated, allowing references supplied by another fragment. Duplicate IDs or duplicate rules, conflicting records, malformed or unknown fields and unresolved references are refused rather than merged by precedence. Up to 16 explicitly supplied regular files; each at most 4 MB; combined limits match the existing manifest schema. Default output is aggregate coverage only. Use `--include-identifiers` explicitly if you need the full combined manifest locally; output can contain operator-supplied identities. Protect any redirected file and do not upload it. The assembled result can be used by the existing validate/evaluate/plan commands. Assembly does not discover a runtime, authenticate provenance, prove freshness, approve a capability or apply a change.

## Development and release

Run the standard-library test suite: `PYTHONPATH=src python -m unittest discover -s tests -v` on POSIX shells, or install the package then run `python -m unittest discover -s tests -v`. See [architecture](docs/ARCHITECTURE.md), [threat model](docs/THREAT-MODEL.md), [validation](docs/VALIDATION.md), [roadmap](ROADMAP.md), [security](SECURITY.md), [contributing](CONTRIBUTING.md) and [release checklist](docs/RELEASE-CHECKLIST.md). Stable release, supported environments and publication of package artifacts require final qualification.

## Licence

[MIT](LICENSE), copyright Richard Ham.
