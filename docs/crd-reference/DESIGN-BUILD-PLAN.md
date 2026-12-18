# CRD 2.1 reference implementation — design and build plan v0.1

Date: 2026-12-17 | Status: owner-approved direction, gated implementation

## Purpose and scope

Build a bounded, reproducible provider/client reference implementation for HL7 Da Vinci CRD 2.1.0. Demonstrate standards-driven application behavior independently of SHN, DIET or a specific transport architecture. The published IG and its normative dependencies establish requirements; Touchstone evaluates selected behaviors; the implementation demonstrates them. A reference implementation is itself subject to evaluation, not an oracle.

Begin with one existing synthetic clinical scenario and `order-sign`; add `appointment-book` after independent evaluation of the first hook. Track `order-dispatch` and all other applicable CRD 2.1 obligations as deferred or untested, not waived. Do not claim complete IG conformance, certification, regulatory compliance or production readiness. Regulatory requirements, normative conformance, practical priority and observed test coverage are distinct axes.

## Architecture

    Existing MediLacra clinical reality / seeded scenario
        -> existing FHIR projection
        -> CRD client (discovery, context, prefetch, request, response)
        -> direct HTTP or configured Touchstone peer-to-peer path
        -> qualified reference payer
        -> local evidence + external assertion results

Engine owns clinical state, payload construction, pure interpretation and test cases. The thin executable experiment owns endpoint configuration, authentication, discovery/query I/O, execution and evidence. Proposed placement is `apps/crd_reference/` for CLI and execution; retain or extend the existing `src/connectathon/` domain functions as appropriate. Do not force a namespace migration or reorganize the repository. Existing workbench and MVP-0 applications remain unchanged unless a demonstrated dependency requires a narrowly reviewed change. No Streamlit dependency for this experiment.

Use a real existing FHIR server when needed to exercise advertised prefetch queries; do not implement a query engine or fake a passing discovery test using hardcoded data. Static fixtures are useful for isolated tests but not proof of discovery-driven prefetch. Prefer existing FHIR projections and seed data. The source clinical model must not acquire SHN payer-route semantics. Configure payer-specific identity at the boundary. Use fresh hookInstance IDs for distinct invocations; preserve the actual request for inspection.

Reuse DIET LAB-P1's standalone payer deployment approach, but confirm actual CRD 2.1 behavior, not just installed IG package version. DIET's existing pin is CRD 2.2.1 and its peer runtime is deliberately encounter-start-only. Do not change DIET to make this work. Touchstone requires an appropriately reachable test endpoint and correct test setup; a loopback-only container is not reachable from an external proxy. Use a separately approved synthetic-only endpoint if needed; never expose a local clinical server or credentials by default. Direct and proxied paths should use the same clinical scenario with only necessary endpoint/auth differences recorded.

## Implementation passes

### P0 — Harvest and qualify (current assignment)
- Pin Engine baseline, run existing regressions and record actual outcomes.
- Select one existing scenario and inspect its FHIR projection and order-sign builder.
- Recover the prior Touchstone proxy pattern and its tests; examine overlapping execution/evidence code before selecting one mechanism.
- Qualify candidate payer/version and confirm Touchstone setup, endpoint reachability and API operations. Check source ownership and licensing before copying code.
- Deliver file-level reuse inventory, minimal proposed changes and unresolved decisions.

Gate: reviewed inventory, executable starting environment and supported compatibility findings. If external access blocks qualification, record exactly what is missing and distinguish blocked from failed. Do not expand architecture to bypass a gate.

### P1 — Direct order-sign
- Generate a deterministic clinical reality with an existing builder, preserve seed and source revision, project coherent FHIR resources.
- Adapt existing order-sign construction; remove or isolate hardcoded SHN route and prefetch keys.
- Retrieve CDS service discovery; select advertised hook/service ID, resolve applicable templates (including required dependencies), execute local FHIR queries, record missing/unsupported behavior, construct request.
- Execute direct exchange, interpret cards and applicable actions/extensions, preserve evidence.
- Add focused regression tests for request construction, discovery, prefetch and response handling.

Gate: reproducible direct exchange with traceable clinical state, discovery, query results, request and response. HTTP 200 alone is insufficient.

### P2 — Independent evaluation
- Adapt the recovered Touchstone peer-to-peer configuration, preserve authentication boundaries and credential hygiene. Use existing named setup as appropriate; confirm actual API contract before coding.
- Execute selected order-sign through Touchstone; retrieve execution details, archive raw sanitized result and individual assertion outcomes with test identity/version.
- Map observed assertions to relevant requirements; isolate request, response, fixture, environment and test defects. Correct supported client deficiencies and rerun.
- Execute at least one intentional negative test and demonstrate the expected assertion failure. Do not treat an unrelated endpoint error as successful negative testing.

Gate: inspectable independently evaluated order-sign exchange with explicit scoped results, negative behavior detected, and failures retained. If proxy/API unavailable, manual evidence may document investigation but does not satisfy automated evidence retrieval gate without owner approval.

### P3 — Appointment-book and closeout
- Add appointment data to existing clinical scenario and implement required hook-specific context.
- Repeat direct and independent evaluation, preserve results, run both hooks' regressions.
- Document supported, failed, partial, untested, deferred and not-applicable obligations, including order-dispatch.
- Produce a reproducible runbook and scoped evidence package; review claims against actual artifacts.

Gate: bounded CRD 2.1 provider client covering two hooks with reproducible execution and explicit external conformance coverage. Not full CRD 2.1 conformance.

## Requirements and evidence

Preserve the owner-supplied workbook unmodified locally. Use published IG references as normative authority; where workbook interpretation differs, record the discrepancy rather than silently resolve it. Annotate only relevant rows in a companion CSV (template in this directory). Do not publish the workbook, AEGIS proprietary test definitions or participant evidence without authorization. Store requirement identity/source row, actor, applicability, implementation status, test reference/result, evidence path and notes. Where CRD 2.1 lacks published requirement IDs, use stable local identifiers with exact source references.

Reuse a single existing run/evidence mechanism rather than combining frameworks. Logical per-run artifacts: manifest (revision, dependency pins, IG, seed, scenario, environment, test IDs, timing, outcome), clinical reality, observed discovery, prefetch query/results, exact synthetic request/response, transport status, Touchstone execution/assertions, requirements mapping and scoped result. Record redactions and preserve failures; never store credentials, tokens, PHI, or raw sensitive logs. If redacted, label artifacts as redacted rather than claiming byte identity. Distinguish transport success, response semantics, conformance assertions and clinical expectations. Keep request-side and response-side results distinct.

## Definition of done

Reproducible seeded state; observed discovery and prefetch; two hook executions; external test execution/individual assertions; a deliberate detected negative case; requirements traceability; pinned dependencies and runnable instructions; explicit limitations; baseline and targeted regression results with actual exit status.

## Out of scope

New clinical model, database, UI, custom FHIR server, generic CDS Hooks framework, custom conformance engine, DTR/PAS, multi-version support, DIET peer expansion, SHN Gateway integration, production monitoring, automated semantic analysis, repository-wide refactoring. No speculative infrastructure. Add a new component only for a demonstrated gap.

## Review and handoff

Nat owns scope and acceptance; The Nerd implements and records work; Red Star independently reviews changes, evidence and claims; Radiant Control coordinates scope; AEGIS provides external evaluation and clarification. P0 must be reviewed before P1. Each later gate requires evidence and review. Preserve licenses, source pins and independent project boundaries. Do not silently relax requirements or rewrite existing tests to make a result pass.
