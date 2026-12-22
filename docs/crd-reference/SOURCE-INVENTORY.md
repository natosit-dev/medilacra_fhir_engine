# Starting source inventory

Recorded 2026-12-17 from repository inspection. These are candidate reuse sources, not validated combined dependencies. Engine branch already contains its source and application trees; do not copy those again. External links are immutable where inspected. Fetch only authorized sources to a separate local checkout for review. No external source was vendored at branch creation.

## Inherited in this branch (Engine main 8a372eb4e6d896c270d158bc80d199bd97257ef8)

- `src/connectathon/shn_mvp0.py`: seeded clinical reality, supporting FHIR and manifest.
- `src/connectathon/shn_medilacra_crd.py`: existing order-sign projection (fixed prefetch keys, SHN payer-route substitution).
- `src/connectathon/shn_provider/crd.py`: request construction and response interpretation.
- `src/connectathon/shn_provider/scenario.py`, `scenario_registry.py`, `summaries.py`, `mutations.py`: scenarios and behavior.
- `src/connectathon/shn_scenarios/`, `shn_test_cases/`: existing scenario/test JSON; inspect rather than regenerate.
- `apps/mvp0/`, `apps/workbench/`: historical applications and transport/evidence code already in tree. Inspect before retrieving duplicates.
- `pyproject.toml`, `README.md`, `LICENSE`: package boundaries, install/tests and GPLv2 target. Engine does not own OAuth, transport, deployment, UI or conformance decisions. Keep I/O in experiment layer.

## Public external candidate sources

### MediLacra original Touchstone branch
Revision: [8306240f678d4444dd3e57e4f534477e24faff0d](https://github.com/natosit-dev/medilacra/tree/8306240f678d4444dd3e57e4f534477e24faff0d) (feature/aegis-touchstone-crd-20261014).
- [client.py](https://github.com/natosit-dev/medilacra/blob/8306240f678d4444dd3e57e4f534477e24faff0d/connectathon/shn_provider/client.py): optional CRD-only Touchstone route; USER_KEY; SHN OAuth remains separate; do not reuse SHN-specific assumptions blindly.
- [transport tests](https://github.com/natosit-dev/medilacra/blob/8306240f678d4444dd3e57e4f534477e24faff0d/tests/test_shn_touchstone_transport.py): endpoint validation, direct default, proxy selection, non-CRD isolation.
- [reference suite](https://github.com/natosit-dev/medilacra/blob/8306240f678d4444dd3e57e4f534477e24faff0d/connectathon/shn_provider/reference_suite.py): execution and evidence patterns.
- No root LICENSE found at this revision during setup; confirm rights before copying. Prior proxy support is not evidence of execution-details API support.

### MediLacra core
[9a55f0f2dc7f120a98021ac0d9def43e83bc8b5b](https://github.com/natosit-dev/medilacra/tree/9a55f0f2dc7f120a98021ac0d9def43e83bc8b5b): hl7_demo/generators.py, models and scenario profiles. Prefer Engine's already harvested equivalent where sufficient; verify source lineage and license before further reuse.

### Dali
[e05808606520b38f9c2327c10491e9fbb9701da9](https://github.com/natosit-dev/medilacra_dali/tree/e05808606520b38f9c2327c10491e9fbb9701da9): hl7_demo/controlled_reality.py, hl7_demo/generators.py, docs/CLINICAL-SCENARIO-REGISTER.md, config/scenarios. Reuse clinical reality -> representation -> evaluation methodology; no need to import allergy-specific corpus. Root license AGPLv3; review before integrating code into GPLv2 Engine.

### DIET
[b5242c065b1a66b50130297a414e5267a6923bb9](https://github.com/natosit-dev/DIET/tree/b5242c065b1a66b50130297a414e5267a6923bb9): deploy/lab/compose.yaml, scripts/prepare-lab-backend.sh, config/reference-stack.json, config/scenarios/crd/, tests/lab/qualify_backend.py, docs/LAB-P1.md. Existing deployment uses CRD 2.2.1; existing encounter-start fixture and peer runtime are not a CRD 2.1 client. [LAB-P1 closeout branch](https://github.com/natosit-dev/DIET/tree/a10b4db6c69a64393cb0be8a993404e4d49a3041) reports owner qualification for bounded standalone HTTP behavior; independent fresh-host and clinical correctness not established. Apache-2.0; do not incorporate into GPLv2-only combined code without rights/license review. Reuse deployment method or separate dependency as appropriate.

### Da Vinci
[Pinned provider b9dcbdc523872a503046930fdae8e159fb68c0f4](https://github.com/HL7-DaVinci/br-provider/tree/b9dcbdc523872a503046930fdae8e159fb68c0f4): frontend/src/hooks/use-cds-hooks.ts and referenced cds-prefetch utilities for discovery, template resolution and coverage filtering. Confirm actual source license and version compatibility, not assumed conformance. Prefer narrow reuse. [Published CRD 2.1 IG](https://hl7.org/fhir/us/davinci-crd/STU2.1/) (verify exact published version and dependencies during P0).

## Owner-local inputs (not published)

- CRD 2.1 workbook BR-Req-CRD-2-1-0.xlsx: keep unmodified, annotate separately; owner to supply local path.
- AEGIS technical working-session notes and current Touchstone API/setup documentation: owner to supply as needed. API details and setup IDs are not verified by this handoff.
- Standalone private workbench: optional source of transport/evidence code; use already inherited apps/workbench first. Obtain authorized local access and check disclosure rights before copying. No private source or URLs staged.
- Credentials, endpoint configuration, execution archives: local only; synthetic data only. Never commit secrets or unreviewed evidence.

## Licensing and scope

Target repository is public and root LICENSE is GPLv2. Different licenses are not automatically compatible. Source inventory is not a grant of redistribution rights, approval of combined-code licensing, or permission to publish private materials. P0 must record concrete decisions and preserve attribution before any external source copy. No user-specific data or proprietary workbook contents are included in this commit.
