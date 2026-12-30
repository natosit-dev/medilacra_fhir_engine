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

## 2026-12-18 — The Nerd · P0 investigation

Tested b1651a79be800963140c339924530ebc84fc1ad2, docs-only delta from D01. [Commands and sanitized results](P0-REGRESSION.md) include the Git transport exception, diagnostic app dependencies and isolated runs. Expected editable install and regression baseline. Install succeeded, root-wide pytest stopped at collection twice. Root tests 17 passed, Workbench 40 passed, MVP-0 122 passed and two failed, separate historical proxy tests 8 passed. No fixes or test changes.

- D08 (proposed): preserve lumbar-fusion-auth seed 43 with explicit provider and payer qualification. Prefer inherited Workbench transport and logging alone. No external source copied.
- D09 (gate recommendation): hold P1. Candidate source advertises 2.2. Docker, verified 2.1 service, covered fixture, reachable synthetic peer, named setup/API evidence and workbook mapping outstanding. No local server exposure, external clinical transaction, account access or raw evidence publication.
- [Findings and Red Star review scope](P0-FINDINGS.md) record static versus observed results, license boundaries, local obligation IDs and proposed files. No architecture approval inferred. Owner and independent review pending.


## 2026-12-21 — Radiant Control · scope/gate revision for Red Star

Reviewed The Nerd's committed findings and regression report at `6b4db38b55d5128f6fb49bb42ef9ab7b488efa34`; no independent rerun performed. Nat requested updated plan and assignment for Red Star review, not implementation. Historical results and original P0 acceptance criteria remain preserved.

- D10 (revision proposed for review; narrows D07/D09): accept P0 as an investigation only after independent review and owner acceptance; split remaining payer qualification into P0.1. No blanket requirement for a green unrelated repo suite; retain all observed failures and gate on new or relevant regressions.
- D11 (proposed): P0.1 qualification must precede P1: immutable candidate/source-build provenance, defensible CRD 2.1 version evidence beyond IG label, approved directly reachable service, observed order-sign discovery and viable fixture/coverage mapping. Do not create a replacement payer or change DIET. If not achievable, report blocked.
- D12 (proposed): move external reachability, named setup and Touchstone execution/assertion API prerequisites to P2. Preserve independent evaluation and detected negative case as later exit requirements; do not reduce them to mock or HTTP success.
- D13 (proposed reuse selection): lumbar-fusion-auth seed 43, existing Engine clinical projections/request builder with reference corrections at P1, inherited Workbench transport/logger (verify safe isolation); prior Touchstone route behavior in P2; DIET deployment method only. No new framework, UI, clinical model or source vendoring.
- D14: workbook and AEGIS notes supplied privately by Nat when available; public annotations only where verified and authorized, IG normative authority. Outstanding reconciliation is recorded, not treated as performed.

Docs-only revision: [design/build plan v0.2](DESIGN-BUILD-PLAN.md), [P0.1 assignment](NERD-P0.1-ASSIGNMENT.md) and handoff. No runtime changes, deployments, access requests, external testing, private documents or new conformance claims. Red Star review pending; P0.1 and P1 both on hold until explicitly authorized by Nat.

## 2026-12-21 — The Nerd · P0.1 qualification blocked

Nat's instruction to proceed applied to the revised assignment at 84be4fd3b9ddfcb643bad983c9ac933b1e1150d8. No independent acceptance inferred. [Qualification evidence and replay](P0.1-FINDINGS.md) record source pins, commands, exit statuses, anonymous Git TLS exception and fixture analysis.

- D15 (recommendation): hold P1. Earlier br-payer f99fdd3 merits observation only. Another revision installs 2.1.0 while advertising 2.2. Docker build exit 127, no direct observations. Engine 17 and Workbench 40 tests passed after dependency preparation. Prior unrelated failures remain recorded.
- D16 (owner decision pending): no bundled lumbar-fusion rule identified. Obtain a matching known-rule configuration or explicitly revise the experiment. Do not substitute a conditional fallback for positive rule evidence. Private reconciliation pending, no restricted inputs committed.

No runtime, DIET, fixture or CSV changes. Return to Red Star for review.

## 2026-12-22 — The Nerd · P0.1 requirements follow-up

Initial C01–C04 and logging reconciliation recorded privately. Original checksums verified unchanged. No private content or annotations published. Public CSV remains a template. No test execution or conformance claim.

- D17: Nat deferred synthetic host work. D15 and D16 remain open. No deployment, endpoint access or P1 work.
- [STU 2.1 Supported Hooks](https://hl7.org/fhir/us/davinci-crd/STU2.1/hooks.html) distinguishes client minimum support from primary-hook response duties. Preserve project priorities. [Prefetch](https://hl7.org/fhir/us/davinci-crd/STU2.1/foundation.html) limits Coverage access per invocation. Review [controlling hook invocation](https://hl7.org/fhir/us/davinci-crd/STU2.1/deviations.html) when more than one coverage is relevant. Track discovery-to-payload verification independently of external assertion coverage.

## 2026-12-22 — Radiant Control · second Red Star review recorded

Red Star reviewed `3004d67a90f0eb1895127144da479278a31df4fd` and recommended accepting P0.1 investigation findings while deferring the unmet qualification gate. Radiant Control checked the pinned source and public IG/API documentation; see the [review addendum](P0.1-FINDINGS.md#2026-12-22--second-independent-review-addendum). No independent runtime execution or private annotation review.

- D18 (candidate limitation): f99fdd3 warns/selects the first of multiple prefetched Coverages rather than rejecting them as required for multiple accessible Coverages. Record the static discrepancy; no payer patch or conformance-oracle claim. Client single-Coverage selection applies to both prefetch and delegated access.
- D19 (fixture research): PT is appointment-book only; hospital beds has an order-sign coverage trigger and may merit separate positive-control investigation if authorized. Verify actual fixture coding/identity/rule match before use. D16 unresolved; no new scenario approved.
- D20 (P2 preparation): official automation API documents named setup, status, execution/script detail and alternative FHIR TestReport retrieval. Account-specific access/assertions remain unverified. Preserve discovery-to-query-to-result-to-payload evidence; proposed mismatched synthetic Patient negative control remains unexecuted.
- Gate recommendation unchanged: D15 qualification unmet/deferred, D16 open, D17 host work deferred, P1 on hold. P0.1 investigation findings favorable on independent review, pending owner acceptance; no architecture work, deployment, fixture substitution, runtime changes or merge.

## 2026-12-28 — Nat · local payer controls

- D21 (observed) — Host work resumed. The [Dec 28 runtime report](P0.1-RUNTIME.md) supersedes the earlier Docker availability block. CRD 2.1.0 installation, discovery and five active plans observed. E0250 at ages 66 and 76 returned covered in both runs, with administrative documentation and two questionnaires only at 66. Local verification reported 22/22 OK. Identical assertion IDs require separate run correlation.
- D22 (proposed) — Review the hospital bed pair as a P1 control. D16 lumbar fusion mapping remains open. D18 still applies. Pending independent review and owner decision on P1. No provider client or external evaluation was exercised.

## 2026-12-30 — P0.1 reconciliation and P1 proposal

Nat relayed Red Star's favorable Dec 28 review of [PR #5](https://github.com/natosit-dev/medilacra_fhir_engine/pull/5). The reviewer compared the fixture, plan and CQL to the reported behavior. No independent replay or raw evidence audit. This entry records review and proposed dispositions, without granting owner acceptance.

- D15 / D17 / D19 — The local build and two rule executions supersede the host block. Recommend qualification only for the E0250 pair after [closeout](DESIGN-BUILD-PLAN.md). No general CRD version determination from discovery.
- D16 — Preserve lumbar fusion unchanged and defer rule matching.
- D18 — Retain the static multiple-Coverage discrepancy. No runtime reproduction or upstream modification.
- D20 — Keep named Touchstone runs, assertion retrieval and mutation testing in P2.
- D21 / D22 — Recommend accepting reported outcomes and using this pair as the first control. The archive was unavailable here. Original verification remains owner-reported.
- D23 (proposed) — Preserve the payer assertion ID verbatim. [CRDHelpers](https://github.com/HL7-DaVinci/br-payer/blob/f99fdd3872fe7811c0fad9d21448652c6133296d/library/common/CRDHelpers.cql#L139-L143) uses prefix, date and Coverage ID. The repeated value is expected and cannot distinguish invocations. Correlate with run ID and fresh hookInstance.
- D24 (proposed) — Carry DeviceRequest identity through reality, projection, insurance, draft, action and stored order. Leave legacy ServiceRequest scenarios intact.
- D25 — Current scope ends with P2. No appointment-book phase, SHN or Smart Trust integration.
- [Provider investigation](PROVIDER-FHIR.md) recommends evaluating local IRIS first and DIET's pinned Candle image if needed. Neither has qualified for this experiment. P1 remains on hold.

## 2026-12-30 — P1 implementation authorization

- D26 — Nat merged PR #6 (a66e33a) after favorable Red Star review of the revised design and assignment. Red Star recommended holding execution for evidence review.
- D27 — Nat accepted the reported controls as a working basis to proceed. The attempted archive contained zero files per Red Star. Original artifact audit and formal P0.1 closeout remain open. A new run cannot verify the old one.
- D28 — Nat authorized building P1 without another evidence review first. Qualify isolated IRIS first. The earlier sequencing in the plan and assignment is superseded for implementation. No live P1 result, independent P1 review or external conformance finding is claimed.
- Implementation choice for review — Use the [local P1 runner](P1-RUN.md) with no callback credentials or provider URL in the CDS body. Keep all advertised keys and record two supplemental entries for the pinned payer. Qualify deliberate history and competing policy controls separately from A and B.
