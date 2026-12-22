# Assignment for The Nerd — P0 (historical)

**Status as of 2026-12-21:** investigation delivered at `6b4db38b55d5128f6fb49bb42ef9ab7b488efa34`; independent review pending. The original assignment below is preserved for review against the completed work. The proposed next task is [P0.1 payer qualification](NERD-P0.1-ASSIGNMENT.md), governed by the revised v0.2 plan and pending Red Star review and Nat's authorization. No P1 implementation authorized.

Repository: natosit-dev/medilacra_fhir_engine
Branch: feature/crd-2.1-reference
Baseline: `8a372eb4e6d896c270d158bc80d199bd97257ef8`
Date: 2026-12-17

## Objective

Prepare this existing repository for a small transport-independent CRD 2.1.0 provider reference client. Do not start implementing P1 before P0 review. Read [design/build plan](DESIGN-BUILD-PLAN.md) and [source inventory](SOURCE-INVENTORY.md) first.

## Work

1. Confirm checkout, clean state, revision and available tooling. Run existing documented regression commands (including editable install and pytest where appropriate); record command, environment, exit status and failures. No invented results or modified tests to conceal regressions.
2. Inventory existing clinical generators, FHIR projections, CRD request builders, scenario registry and test fixtures in this branch. Select one existing seeded clinical scenario and inspect consistency of patient, coverage, provider and order references.
3. Inspect immutable original MediLacra Touchstone proxy branch files, route selection, auth handling, tests and existing evidence machinery. Evaluate existing workbench alternatives locally if authorized. Pick one minimal execution mechanism; do not import both frameworks.
4. Inspect DIET LAB-P1 deployment, pinning and qualification; confirm current candidate payer supports selected CRD 2.1 order-sign behavior and compatible fixture/coverage. Do not assume swapping IG package versions changes application behavior. Document direct connectivity, discovery, version evidence and endpoint reachability for Touchstone. Preserve exact revisions.
5. Confirm current Touchstone peer-to-peer setup, existing named test setup and supported API execution/retrieval operations from owner-provided documentation or approved account access. Do not invent endpoints or expose private endpoints. Avoid production traffic and credentials in code/evidence.
6. Identify concrete changes for discovery-driven prefetch, context, service selection, response handling and evidence. Reuse upstream prefetch logic only after license review; examine required dependency/query behavior before deciding what to implement. Map the relevant initial obligations to the published CRD 2.1 IG and owner's workbook locally.
7. Produce a file-level implementation proposal, reuse/rights inventory and minimal starting environment. Identify existing functionality versus adaptation versus new code; justify each new dependency. Do not vendor source until rights and disclosure boundaries are confirmed.

## Deliverables

- `P0-FINDINGS.md` under this directory: baseline, exact source refs, selected scenario, payer and Touchstone findings, proposed file-level changes, unresolved questions and explicit P1 readiness recommendation.
- Baseline regression report with actual commands and outputs or appropriately sanitized evidence references.
- Update decision/work log; record all deviations, blockers and scope decisions.
- Provide runnable preparation instructions if dependencies are qualified. Note unsupported or unverified assumptions. Keep restricted artifacts local.

## Acceptance and stop conditions

P0 passes only if Red Star can inspect a coherent reuse inventory and evidence of the starting environment, selected payer and test path, or owner has explicitly approved a documented narrower interim gate. If credentials, endpoint reachability, version compatibility or licensing block work, report the blocker and what evidence is needed; do not start building a replacement payer, new framework or infrastructure. No P1 implementation, no merge to main, no release without review. No PHI, secrets, private source or restricted evidence in the public repository.
