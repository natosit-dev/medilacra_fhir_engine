# Decision and work log

## 2026-12-17 — setup and approved scope

- D01: Engine is the primary repository; no new repository. Branch feature/crd-2.1-reference starts from main `8a372eb4e6d896c270d158bc80d199bd97257ef8`.
- D02: Target CRD 2.1.0 provider/client, order-sign first, appointment-book second; other obligations explicitly tracked.
- D03: Reuse MediLacra synthetic clinical realities/FHIR projections, existing request builder, historical Touchstone proxy, and DIET deployment approach. No new platform. CLI first.
- D04: Source workbook remains unchanged; annotations separate; IG normative authority; external results preserved and claims scoped.
- D05: Engine domain/execution boundaries retained; proposed apps/crd_reference placement subject to P0 file-level inspection. No repository-wide refactor.
- D06: Public destination with GPLv2 root; source rights and licensing require review. No cross-repo source copied at setup; immutable candidate references recorded instead. Existing Engine files inherited unchanged. Private workbook, account details, notes and evidence excluded.
- D07: P0 first, Red Star review before P1. Payer CRD 2.1 compatibility, Touchstone setup/API and source reuse rights unresolved.

Setup work: inspected repository package boundaries, candidate source revisions, public/private visibility and root license headers. Created feature branch and handoff documents. No tests executed, no runtime changes, no API calls to Touchstone, no deployment or conformance results. Future entries should record date, revision, actor, commands, expected/observed results, decisions and evidence paths. Do not claim readiness beyond demonstrated evidence.
