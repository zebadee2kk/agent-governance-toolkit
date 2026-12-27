# Agent Governance Toolkit — v1.0 delivery roadmap

A first portable 1.0.0rc1 source candidate is being prepared. **No stable implementation is released yet.** Version targets below are delivery gates, not a promise of published intermediate releases or a release date.

## Product objective

Portable agent-native inventory, configuration validation, policy and audit tooling with explicit human oversight.

### Proposed v1.0 scope

CLI or library, versioned agent/tool registry, schema/policy validation, auditable read-only configuration reconciliation, least-privilege examples and safe reporting.

### Explicit non-goals

Universal runtime, unconstrained remediation, central secret storage, remote administrative execution or unapproved deployments.

## Release candidate scope and remaining acceptance

Schema v1 manifest references, advisory policy evaluation, bound read-only drift plans and aggregate coverage. Live runtime enforcement, legacy migrations, directory/identity integrations and evidence-backed ownership/risk reporting are not implemented; issues #3, #4 and #6 retain the broader criteria. The original work packages remain open where broader acceptance has not been fulfilled. This candidate does not silently replace those requirements.

## Portable integration refinement (proposed candidate change)

Combine explicit inventory fragments into a validated manifest with strict duplicate and cross-reference checks, aggregate default and explicit local detailed output. No automatic runtime discovery, live attestation, approval enforcement or deployment. Independent qualification and broader work package acceptance remain open.

## Programme and work packages

The programme is tracked in [issue #1](https://github.com/zebadee2kk/agent-governance-toolkit/issues/1). Work package IDs are stable; the version prefixes identify delivery stages. All packages begin open; completion requires the acceptance criteria in the issue.

| Work package | Target | Issue | Required outcome |
| --- | --- | --- | --- |
| GOV-01 | v0.1 | [#2](https://github.com/zebadee2kk/agent-governance-toolkit/issues/2) | Scope, provenance, architecture and engineering baseline |
| GOV-02 | v0.2 | [#3](https://github.com/zebadee2kk/agent-governance-toolkit/issues/3) | Registry schema and configuration contracts |
| GOV-03 | v0.3 | [#4](https://github.com/zebadee2kk/agent-governance-toolkit/issues/4) | Policy enforcement and capability governance |
| GOV-04 | v0.3 | [#5](https://github.com/zebadee2kk/agent-governance-toolkit/issues/5) | Configuration drift and reconciliation plans |
| GOV-05 | v0.4 | [#6](https://github.com/zebadee2kk/agent-governance-toolkit/issues/6) | Audit and human oversight reports |
| GOV-06 | v0.9 | [#7](https://github.com/zebadee2kk/agent-governance-toolkit/issues/7) | Package, CI, documentation and reproducible beta |
| GOV-07 | v0.9 | [#8](https://github.com/zebadee2kk/agent-governance-toolkit/issues/8) | Independent release-candidate qualification |
| GOV-08 | v1.0 | [#9](https://github.com/zebadee2kk/agent-governance-toolkit/issues/9) | Stable v1.0 release, announcement and maintenance handover |

## Release gates

- **v0.1 — scope and architecture:** scope, ownership and licensing cleared for intended public code; threat model, interface boundaries, runtime support and validation baseline documented. No implementation publication before review and approval.
- **v0.2 — core alpha:** versioned contracts and core functionality validated using deterministic synthetic fixtures.
- **v0.3 — functional alpha:** domain capability and integration work packages satisfy behavioural and failure acceptance tests. An independent install does not need access to private systems.
- **v0.4 — operational hardening:** bounded failures, secure defaults, negative tests, privacy and telemetry boundaries established.
- **v0.9 — beta and release candidate:** package, install, documentation and CI validated; independently reviewed exact candidate. No automatic promotion from beta.
- **v1.0 — stable:** [release checklist](docs/RELEASE-CHECKLIST.md) fully satisfied, maintainer approval recorded and exact candidate published. Subsequent maintenance and support boundaries documented.

## Execution and governance

- Work in small, reviewable changes tied to the relevant work package. Dependencies must be satisfied before dependent acceptance gates close.
- The maintainer owns scope, publication/licence decisions and stable release approval. Implementers provide test evidence; an independent reviewer qualifies the candidate.
- Treat GitHub issues, branches, artifacts, logs and draft PRs as public. All private-origin material must be staged and reviewed outside this repository until its precise public scope is authorised. Do not copy internal history or configuration. Only synthetic fixtures and cleared examples are permitted.
- No live account, infrastructure or credentials required for the default test path. Optional external integrations must be explicit and bounded.
- Block, rather than waive, a failed release gate. Record only public-safe defect and validation information in public issues; sensitive evidence belongs outside this repository.
- Do not select a licence, claim production readiness, promise dates or tag a release until the relevant decision and evidence exist.

See [agent contributor guidance](AGENTS.md) and the [release readiness checklist](docs/RELEASE-CHECKLIST.md).
