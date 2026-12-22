# CRD 2.1 reference implementation — handoff

Revised: 2026-12-21. Owner: Nat Osit. Status: P0 investigation recorded; v0.2 scope/gates and P0.1 assignment prepared for Red Star review. P0.1 execution and P1–P3 remain gated.

Start with [revised design and build plan v0.2](DESIGN-BUILD-PLAN.md), [P0 findings](P0-FINDINGS.md) and [regression report](P0-REGRESSION.md). Review [The Nerd's next assignment (P0.1)](NERD-P0.1-ASSIGNMENT.md) against the [historical P0 assignment](NERD-P0-ASSIGNMENT.md). [Source inventory](SOURCE-INVENTORY.md) contains immutable revision references and reuse boundaries. [Decision and work log](DECISIONS-WORK-LOG.md) records the setup. [Requirements annotation template](requirements-annotations.csv) is intentionally empty.

This branch is based on Engine main `8a372eb4e6d896c270d158bc80d199bd97257ef8`. Existing source, tests, fixtures and applications are inherited without duplication. P0 recorded baseline test execution and offline findings; no CRD reference client implementation, live payer qualification or conformance claim has been made.

Owner-supplied materials (not checked into this public repository): the CRD 2.1 requirements workbook BR-Req-CRD-2-1-0.xlsx, AEGIS working-session notes, Touchstone account configuration and access details. Keep these in an approved local location; do not publish them or raw execution evidence without review. Use the public CRD IG for normative citations. Do not require unrestricted access to private materials to run the public code.
