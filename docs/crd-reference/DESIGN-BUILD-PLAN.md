# CRD 2.1 reference implementation — design and build plan v0.3

2026-12-30 · Proposed for owner review. P0.1 closeout is open. P1 code awaits authorization.

## Purpose and scope

Build a bounded, reproducible provider/client reference implementation for HL7 Da Vinci CRD 2.1.0. Demonstrate standards-driven application behavior independently of SHN, DIET or a specific transport architecture. The published IG and its normative dependencies establish requirements; Touchstone evaluates selected behaviors; the implementation demonstrates them. A reference implementation is itself subject to evaluation, not an oracle.

Use one hook (`order-sign`) and one synthetic E0250 hospital bed order under two controlled birth dates. Trace the clinical fact through storage, retrieval, payer interpretation and the resulting order. P2 ends this project. Additional hooks and lumbar fusion remain deferred. No certification, eligibility, actual coverage policy or prior authorization decision is claimed.

## Architecture

    Existing MediLacra clinical reality / seeded scenario
        -> existing FHIR projection
        -> CRD client (discovery, context, prefetch, request, response)
        -> direct HTTP or configured Touchstone peer-to-peer path
        -> qualified reference payer
        -> local evidence + external assertion results

Engine owns clinical state, payload construction, pure interpretation and test cases. The thin executable experiment owns endpoint configuration, authentication, discovery/query I/O, execution and evidence. Proposed placement is `apps/crd_reference/` for CLI and execution; retain or extend the existing `src/connectathon/` domain functions as appropriate. Do not force a namespace migration or reorganize the repository. Existing workbench and MVP-0 applications remain unchanged unless a demonstrated dependency requires a narrowly reviewed change. No Streamlit dependency for this experiment.

Reuse the Engine for clinical generation and the Workbench for transport and evidence. Keep the provider FHIR store distinct from the independently deployed payer. See the [provider investigation](PROVIDER-FHIR.md) and [P1 assignment](NERD-P1-ASSIGNMENT.md). No SHN Gateway, Smart Trust, DIET runtime or external proxy is required for the direct experiment.

## Implementation passes

### P0 — Inventory completed

The Nerd delivered the [P0 findings](P0-FINDINGS.md), [regression report](P0-REGRESSION.md) and decision log. Keep those as historical evidence, not as claims of a qualified environment. Root tests: 17 passed; separate Workbench: 40 passed; MVP-0: 122 passed, 2 failed (external PIQITT checkout and address fixture unavailable); historical proxy: 8 passed with mocked HTTP; repository-wide pytest: 6 collection errors after diagnostic dependencies. The run was not clean-room or a live conformance test.

### P0.1 — Bounded qualification pending closeout

The [runtime report](P0.1-RUNTIME.md) documents execution against unmodified br-payer at `f99fdd3872fe7811c0fad9d21448652c6133296d`. Both controls matched the rule. The owner relayed favorable source review. Discovery omits a CRD version, startup errors remain unexplained and D18 remains open. Restrict proposed qualification to these controls.

Before closeout, independently verify the original manifest and 22 files, build inputs, revision, image, discovery, fixture edits, request diff, statuses, bodies, action targets and logs against the report. Record discrepancies and missing evidence. Preserve the original collection. Rerun only to address a specific gap. Nat owns disposition of the findings and residual uncertainty.

### P1 — Direct order-sign

Enter after review of the audit and provider recommendation, bounded payer acceptance and Nat's explicit authorization. Qualify the provider before relying on it. Stop on a failed prerequisite and report the exact failure.

- Generate and snapshot the two DeviceRequest realities. Use explicit dates, preserve all identity relationships and isolate the trials.
- Adapt existing order construction behind the legacy wrapper; isolate hardcoded SHN route/payer identifiers and fabricated prefetch keys. Use fresh hookInstance UUIDs for separate invocations. Keep clinical reality independent of payer-specific routing.
- Retrieve live CDS service discovery; select an advertised compatible hook/service ID, stop on ambiguity, resolve applicable templates (including required dependencies), execute real local FHIR queries, distinguish unsupported templates, missing input, query failure and empty results, and construct request. Implement only the required template behavior; do not build a generic query engine.
- Execute direct exchange, interpret cards and applicable actions/extensions (including order/coverage-targeted coverage-information actions), preserve evidence and resulting synthetic state. Do not collapse repeated actions into lossy summary fields.
- Reuse Workbench transport/logging with origin restrictions, no credential-bearing redirects, sensitive header/URL/body/error redaction and sanitized artifacts. Verify the imports can be used without coupling to Streamlit. If a shared change is needed, propose it narrowly for review.
- Add focused tests for reference coherence, fresh IDs, service selection, dependency ordering, coverage selection, action targeting, secret exclusion and error handling. Record isolated baseline/targeted outcomes and any new failures; no blanket skip or rewriting tests to pass. Map the selected applicable obligations to CRD 2.1 IG and workbook annotations when privately supplied; if the workbook is unavailable, preserve provisional IG mapping and flag reconciliation outstanding.
- Verify both administrative outcomes independently of HTTP success. Preserve and compare the original, proposed and applied DeviceRequest. Prove persistence by reading it back. Report delegated access separately from provider-side queries.

Exit gate / P2 entry (client): reproducible direct exchange against the P0.1-qualified payer, with traceable clinical state, discovery, query results, request, response and response-processing evidence; independently reviewed targeted regressions. HTTP 200 alone is insufficient. No Touchstone/API prerequisites for P1, and no external evaluation claims.

### P2 — Independent evaluation

Entry prerequisites (external): the P1 exit gate; approved synthetic-only payer endpoint reachable from the Touchstone peer; existing named test setup, test ID/version and roles; verified proxy URL/auth configuration; documented supported execution/detail/assertion retrieval API operations and a sanitized sample or other authoritative contract. Obtain authorized access locally, not by exposing a private FHIR server or publishing credentials. If external access is unavailable, P1 remains valid within its direct scope; P2 remains blocked.

- Adapt the recovered Touchstone peer-to-peer configuration, preserve authentication boundaries and credential hygiene. Use existing named setup as appropriate; confirm actual API contract before coding.
- Execute selected order-sign through Touchstone; retrieve execution details, archive raw sanitized result and individual assertion outcomes with test identity/version.
- Map observed assertions to relevant requirements; isolate request, response, fixture, environment and test defects. Correct supported client deficiencies and rerun.
- Execute at least one intentional negative test and demonstrate the expected assertion failure. Do not treat an unrelated endpoint error as successful negative testing.

Gate: inspectable independently evaluated order-sign exchange with explicit scoped results, negative behavior detected, and failures retained. If proxy/API unavailable, manual evidence may document investigation but does not satisfy automated evidence retrieval gate without owner approval.

## Requirements and evidence

Preserve the owner-supplied workbook unmodified locally. Use published IG references as normative authority; where workbook interpretation differs, record the discrepancy rather than silently resolve it. Annotate only relevant rows in a companion CSV (template in this directory). Do not publish the workbook, AEGIS proprietary test definitions or participant evidence without authorization. Store requirement identity/source row, actor, applicability, implementation status, test reference/result, evidence path and notes. Where CRD 2.1 lacks published requirement IDs, use stable local identifiers with exact source references.

Reuse a single existing run/evidence mechanism rather than combining frameworks. Logical per-run artifacts: manifest (revision, dependency pins, IG, seed, scenario, environment, test IDs, timing, outcome), clinical reality, observed discovery, prefetch query/results, exact synthetic request/response, transport status, Touchstone execution/assertions, requirements mapping and scoped result. Record redactions and preserve failures; never store credentials, tokens, PHI, or raw sensitive logs. If redacted, label artifacts as redacted rather than claiming byte identity. Distinguish transport success, response semantics, conformance assertions and clinical expectations. Keep request-side and response-side results distinct.

## Definition of done

Reproduce both direct controls and document the evaluated order-sign path, including at least one detected intentional negative case. Retain individual external assertions, traceability, untested requirements, failures, dependency pins, runnable instructions and baseline comparisons with exit status. If a mutation escapes detection, report that result and keep the corresponding gate open.

## Out of scope

New clinical model, database, UI, replacement or custom reference payer, custom FHIR server, generic CDS Hooks framework, custom conformance engine, DTR/PAS, multi-version support, DIET peer expansion, SHN Gateway integration, production monitoring, automated semantic analysis, repository-wide refactoring. No speculative infrastructure. Add a new component only for a demonstrated gap.

## Review and handoff

Nat owns scope and acceptance. The Nerd implements after authorization. Red Star independently reviews evidence and changes. Radiant Control coordinates the handoff. AEGIS supplies external evaluation and clarification. Preserve source pins, licenses, historical findings and independent project boundaries. Each transition requires evidence, review and owner acceptance.
