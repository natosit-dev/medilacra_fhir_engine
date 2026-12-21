# CRD 2.1 reference implementation — design and build plan v0.2

Revised: 2026-12-21 | Status: scope revision prepared at Nat's request for Red Star review; P1 remains on hold. Original direction approved 2026-12-17. P0 investigation recorded at `6b4db38b55d5128f6fb49bb42ef9ab7b488efa34`.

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

P0 selected lumbar-fusion-auth (seed 43) and the inherited Workbench TransportClient and RunLogger (verify import isolation, auth/safety dependencies and redaction). Preserve Engine builders, scenario registry and FHIR projections. Reuse the historical Touchstone route behavior in P2, not a second client or evidence framework. DIET contributes deployment/qualification methodology, not its peer runtime. See [P0 findings](P0-FINDINGS.md) for the file-level proposal and [baseline](P0-REGRESSION.md) for observed results.

Use a real existing FHIR server when needed to exercise advertised prefetch queries; do not implement a query engine or fake a passing discovery test using hardcoded data. Static fixtures are useful for isolated tests but not proof of discovery-driven prefetch. Prefer existing FHIR projections and seed data. The source clinical model must not acquire SHN payer-route semantics. Configure payer-specific identity at the boundary. Use fresh hookInstance IDs for distinct invocations; preserve the actual request for inspection.

Reuse DIET LAB-P1's standalone payer deployment approach, but confirm actual CRD 2.1 behavior, not just installed IG package version. DIET's existing pin is CRD 2.2.1 and its peer runtime is deliberately encounter-start-only. Do not change DIET to make this work. For P2, Touchstone requires an appropriately reachable test endpoint and correct test setup; a loopback-only container is not reachable from an external proxy. Use a separately approved synthetic-only endpoint if needed; never expose a local clinical server or credentials by default. Direct and proxied paths should use the same clinical scenario with only necessary endpoint/auth differences recorded.

## Implementation passes

### P0 — Harvest and inventory (investigation recorded; review pending)

The Nerd delivered the [P0 findings](P0-FINDINGS.md), [regression report](P0-REGRESSION.md) and decision log. Keep those as historical evidence, not as claims of a qualified environment. Root tests: 17 passed; separate Workbench: 40 passed; MVP-0: 122 passed, 2 failed (external PIQITT checkout and address fixture unavailable); historical proxy: 8 passed with mocked HTTP; repository-wide pytest: 6 collection errors after diagnostic dependencies. The run was not clean-room or a live conformance test.

Revised gate: Red Star reviews the reuse inventory, regression evidence, source/rights boundaries and limitations. Nat accepts or requests corrections and authorizes P0.1. A fully green repository-wide suite and live Touchstone setup are not prerequisites for accepting this investigation. Keep baseline failures visible, use isolated documented commands, investigate new or directly relevant regressions; unrelated maintenance is separate. No P1 authorization implied.

### P0.1 — Qualify an existing CRD 2.1 payer (next assignment, pending review)

- Identify a released/pinned existing payer candidate for CRD 2.1.0 order-sign. Inspect application source/configuration and matching build/image provenance; DIET's cited implementation declares 2.2 and its IG pin is 2.2.1. Do not change a version label or installed package and claim compatibility.
- On an approved Docker host (prefer existing infrastructure), use the smallest standalone deployment following DIET LAB-P1's approach. Record exact source revision, image digest or reproducible local build, effective IG/dependency pins and sanitized configuration. Observe direct reachability, actual metadata where applicable and GET /cds-services; record service ID, hook, advertised version and prefetch templates. Reconcile actual application behavior/version evidence with source and build provenance; do not claim conformance from discovery alone.
- Determine accepted payer Organization identifiers, plan/coverage semantics, expected test rules and supported clinical fixture. Check whether lumbar fusion seed 43 can map to an existing payer rule; if not, propose the smallest justified fixture/configuration adaptation for Nat. Do not silently alter the clinical indication or infer authorization from active coverage alone.
- If a known existing synthetic fixture and upstream probe are available, record an optional bounded control exchange separately from the future Engine client. No new payer, custom FHIR server, or P1 implementation. No production traffic or external exposure.
- Deliver the qualification report, runnable preparation steps, observed evidence and unresolved issues. Supply the workbook and AEGIS notes locally through Nat; reconcile relevant rows when available, leaving private content out of the public repo.

Entry gate: Red Star review of P0 and revised plan, then Nat's authorization. Exit / P1 entry gate: a pinned and defensibly 2.1-capable existing payer, approved and directly reachable synthetic endpoint, observed order-sign discovery and viable fixture/coverage mapping, with explicit remaining uncertainty reviewed by Red Star and accepted by Nat. A package/version declaration alone is insufficient. If Docker, provenance, version, discovery or fixture evidence is unavailable, report blocked; do not bypass the gate by inventing a target. Touchstone reachability, named setup and results API belong to P2, not P0.1/P1 entry.

### P1 — Direct order-sign

- Generate seeded lumbar-fusion-auth clinical reality, preserving seed, generation date, dependency pins and the actual generated source snapshot (age-relative Faker dates are not stable across dates). Project coherent Patient, Coverage, payer Organization, Practitioner/role as required, encounter and draft order. Resolve order requester and userId references, select compatible coverage explicitly and qualify coverage period/status for the test; avoid publishing the active version of the draft as prior history.
- Adapt existing order construction behind the legacy wrapper; isolate hardcoded SHN route/payer identifiers and fabricated prefetch keys. Use fresh hookInstance UUIDs for separate invocations. Keep clinical reality independent of payer-specific routing.
- Retrieve live CDS service discovery; select an advertised compatible hook/service ID, stop on ambiguity, resolve applicable templates (including required dependencies), execute real local FHIR queries, distinguish unsupported templates, missing input, query failure and empty results, and construct request. Implement only the required template behavior; do not build a generic query engine.
- Execute direct exchange, interpret cards and applicable actions/extensions (including order/coverage-targeted coverage-information actions), preserve evidence and resulting synthetic state. Do not collapse repeated actions into lossy summary fields.
- Reuse Workbench transport/logging with origin restrictions, no credential-bearing redirects, sensitive header/URL/body/error redaction and sanitized artifacts. Verify the imports can be used without coupling to Streamlit. If a shared change is needed, propose it narrowly for review.
- Add focused tests for reference coherence, fresh IDs, service selection, dependency ordering, coverage selection, action targeting, secret exclusion and error handling. Record isolated baseline/targeted outcomes and any new failures; no blanket skip or rewriting tests to pass. Map the selected applicable obligations to CRD 2.1 IG and workbook annotations when privately supplied; if the workbook is unavailable, preserve provisional IG mapping and flag reconciliation outstanding.

Exit gate / P2 entry (client): reproducible direct exchange against the P0.1-qualified payer, with traceable clinical state, discovery, query results, request, response and response-processing evidence; independently reviewed targeted regressions. HTTP 200 alone is insufficient. No Touchstone/API prerequisites for P1, and no external evaluation claims.

### P2 — Independent evaluation

Entry prerequisites (external): the P1 exit gate; approved synthetic-only payer endpoint reachable from the Touchstone peer; existing named test setup, test ID/version and roles; verified proxy URL/auth configuration; documented supported execution/detail/assertion retrieval API operations and a sanitized sample or other authoritative contract. Obtain authorized access locally, not by exposing a private FHIR server or publishing credentials. If external access is unavailable, P1 remains valid within its direct scope; P2 remains blocked.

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

New clinical model, database, UI, replacement or custom reference payer, custom FHIR server, generic CDS Hooks framework, custom conformance engine, DTR/PAS, multi-version support, DIET peer expansion, SHN Gateway integration, production monitoring, automated semantic analysis, repository-wide refactoring. No speculative infrastructure. Add a new component only for a demonstrated gap.

## Review and handoff

Nat owns scope and acceptance; The Nerd implements and records work; Red Star independently reviews changes, evidence and claims; Radiant Control coordinates scope; AEGIS provides external evaluation and clarification. Red Star reviews P0 and this v0.2 revision before Nat authorizes P0.1. P0.1 must be qualified and reviewed before Nat authorizes P1; each later gate requires evidence, independent review and owner acceptance. The current handoff is review-only; no implementation is authorized by this document. Preserve licenses, source pins and independent project boundaries. Do not silently relax requirements or rewrite existing tests to make a result pass.
