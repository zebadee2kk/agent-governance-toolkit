# Candidate threat model

## Trust boundary
This standalone library/CLI trusts its local operator and explicitly supplied configuration. Input contents and external outputs are untrusted data. No credentials, private infrastructure or account data are included.

## Threats
Malformed registry types; default grants or conflicting policy; false approval evidence; stale or tampered observation; identifiers leaked in reports; unsafe apply operations.

## Implemented controls
Typed strict validation with safe issue codes; default-deny advisory decisions, deny precedence and review outcome for approval-required tools; explicit observed snapshot with freshness and digest-bound change plan; default aggregate reports/fixed audit event; no apply or network access.

## Residual limitations
No actual authentication/authorization enforcement, approval verification, runtime observation or trusted evidence attestation. Digests are integrity references, not signatures. Caller-supplied detailed plans may contain identifiers; maintain private local review. Simulated time is for tests only.

Prior to stable release, review controls against the exact candidate, dependency provenance, operating environment and remaining findings. No security certification is claimed.

## Portable integration refinement

Combine explicit inventory fragments into a validated manifest with strict duplicate and cross-reference checks, aggregate default and explicit local detailed output. No automatic runtime discovery, live attestation, approval enforcement or deployment. Only explicit operator-controlled inputs are accepted; fixtures are synthetic. This change does not expand the trust boundary or qualify a live deployment.
