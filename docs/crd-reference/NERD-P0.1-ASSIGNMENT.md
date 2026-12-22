# Assignment for The Nerd — P0.1 payer qualification

Repository: natosit-dev/medilacra_fhir_engine
Branch: feature/crd-2.1-reference
Date: 2026-12-21
Status: **For Red Star review; do not execute until Nat authorizes. P1 remains on hold.**
Starting evidence: P0 investigation commit `6b4db38b55d5128f6fb49bb42ef9ab7b488efa34`.

## Objective

Qualify one existing CRD 2.1.0-capable payer for the direct order-sign experiment. Establish a minimal executable starting point, not a payer implementation or a conformance certification. Read the [revised plan](DESIGN-BUILD-PLAN.md), [P0 findings](P0-FINDINGS.md), [regression report](P0-REGRESSION.md) and [source inventory](SOURCE-INVENTORY.md). Do not repeat the entire P0 investigation.

## Work (after authorization)

1. **Find the candidate.** Inspect existing Da Vinci payer releases/revisions and associated builds or available approved reference service. Pin the candidate by immutable revision and image digest (or reproducible build recipe); verify application-level CRD 2.1 behavior/version evidence against the published IG and pinned dependencies. The prior DIET candidate declares 2.2 in source; changing the 2.2.1 IG package pin does not demonstrate 2.1 compatibility. Record rejected candidates and reasons briefly.
2. **Qualify the runtime.** Prefer an existing authorized Docker host and adapt only the standalone LAB-P1 deployment methodology. Record Docker/runtime versions, exact commands, startup exit status, version pins, effective sanitized configuration, and direct endpoint observations: FHIR metadata if relevant, GET /cds-services response, observed hook/service ID, version and prefetch templates. Establish source/build provenance, not merely an image tag or version string. If a published control fixture/probe already exists, it may be used for a bounded synthetic exchange; preserve and label it separately from the future client. No custom server, no production traffic, no unauthorized access or public exposure.
3. **Qualify the clinical mapping.** Identify existing rule/fixture evidence for expected payer behavior, payer Organization identifier(s), plan identity and coverage requirements. Check the existing lumbar-fusion-auth seed 43 (CPT 22633, ICD-10-CM M43.16) against that configuration. Report source-to-target mapping, missing provider/requester references, coverage period and selection needs, and any fixture mismatch. Propose the smallest justified configuration or fixture adaptation (without changing the clinical indication or importing SHN route semantics); if the scenario cannot support a known rule, stop for owner decision. Actual Engine projection changes belong in P1.
4. **Reconcile requirements when supplied.** Ask Nat for the workbook and AEGIS notes via an approved local/private path, not the repository. Preserve originals, reconcile only the relevant initial published CRD 2.1 obligations with source rows. If unavailable, retain provisional IG citations/IDs and mark reconciliation blocked, not complete. Do not publish restricted inputs.
5. **Prepare the direct handoff.** Provide minimal replay instructions and concrete P1 file changes already identified in P0; keep a single inherited Workbench transport and evidence path. Confirm which dependencies are needed; no speculative dependencies. Record any directly relevant baseline regressions with actual commands and exit statuses. Do not fix whole-repo pytest collection or unrelated MVP-0 fixture issues under this assignment.

## Deliverables

- `docs/crd-reference/P0.1-FINDINGS.md`: candidate/version evidence and provenance, runtime/direct discovery observations, fixture and identity mapping, uncertainty, accepted/rejected/blocked status, and explicit P1 entry recommendation.
- Minimal reproducible approved-host preparation instructions and sanitized evidence references (commands, exact revisions/configuration pins, endpoint and discovery observations; separate any upstream control from client evidence).
- Decision/work log update. Relevant locally reconciled requirement annotations only if verified and safe to publish; otherwise leave the template and record the outstanding input.

## Acceptance and stop conditions

Red Star must be able to inspect the evidence that the candidate is defensibly CRD 2.1-capable for the selected direct experiment, directly reachable on an approved synthetic endpoint, advertises order-sign, and has a viable known-rule fixture/coverage mapping. Discovery alone does not establish behavioral conformance; P1 must demonstrate the actual client exchange. Record failures and uncertainty, including unavailable or unverified version/image provenance. If the environment is unavailable, report blocked and specify the exact owner-supplied prerequisite. No invented results.

Touchstone named setup, API contract, proxy reachability and real external assertions are **P2 prerequisites**, not P0.1 or P1 blockers. Retain the historic mocked proxy results as mocked. Do not access or disclose private endpoints, credentials, PHI or proprietary test content. No payer source vendoring, no new payer, no P1 client coding, no changes to DIET or existing application runtime, no merge to main or release. Stop at the report pending Red Star review and Nat's P1 authorization.
