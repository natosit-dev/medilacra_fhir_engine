# The Nerd · P1 direct order-sign assignment

**Pending Nat's authorization.** Follow the [v0.3 gates](DESIGN-BUILD-PLAN.md). Start from accepted main. Record revision, dependencies, commands, exit codes and decisions. No changes to the payer or unrelated applications.

1. Qualify an isolated provider using the [matrix](PROVIDER-FHIR.md). Recheck the pinned payer image, startup, metadata and discovery. Stop on ambiguous service, identity, unsafe target or unresolved required data. Keep failed evidence.
2. Reuse [build_reality](../../src/connectathon/shn_mvp0.py#L65) for common seeded facts. Inspect [manifest](../../src/connectathon/shn_mvp0.py#L196), [projection](../../src/connectathon/shn_mvp0.py#L242) and [invariants](../../src/connectathon/shn_mvp0.py#L421) before adapting them. Use a narrow E0250 scenario with a DeviceRequest ID from the outset. No phantom ServiceRequest. Leave legacy DTR paths alone.
3. Freeze a shared baseline. Use 1960-05-15 and 1950-05-15, recording the payer evaluation date and actual ages. Check that the pair still straddles the rule threshold (70 included on the documentation side). Use clean isolated trials so A's updated order cannot become B's history. Diff the source and outgoing payloads. Explain every nonclinical variation including UUIDs, versions and timestamps.
4. Seed and read back Patient, Practitioner, role, Encounter, payer Organization, Coverage and draft DeviceRequest with coherent references. Map the payer program to the [recorded identifier](P0.1-RUNTIME.md) at the boundary. Keep server-assigned ID mappings if needed. Verify beneficiary, effective dates, active status, payor, requester and order insurance. Select the order-linked policy explicitly. Reject ambiguity. In a separate test reverse two active policies and prove selection remains stable. Record filtering and exclude other policies from every payer-visible path.
5. Resolve discovery through actual queries. Preserve the unfiltered local result, selection rationale and submitted prefetch. Check Patient ID and birth date against source. Send one order per invocation with a fresh UUID. Use separate provider and payer transport configurations. Correlate by run and hookInstance, preserving the original assertion ID.
6. Keep cards and all system actions separately. Match each proposed update to the correct resource type, ID, subject and Coverage before applying it. Reject conflicts, unrelated changes and stale versions. Save before, proposed, applied and read-back states. Check preservation of order code, insurance and unrelated clinical fields.

| Expected against the pinned rule | A | B |
|---|---|---|
| Coverage | covered | covered |
| Documentation | admin | absent |
| Questionnaire references | 2 | 0 |
| Updated order | same DeviceRequest | same DeviceRequest |

Record card agreement independently. Missing pa-needed remains absent. Neither outcome establishes prior authorization.

## Return for independent review

- Small headless CLI, focused domain changes and tests following [P0 reuse findings](P0-FINDINGS.md). Include wrong Patient, missing context, ignored filters, wrong Coverage, stale or misdirected action, duplicate assertion ID, redirects and secret exclusion.
- Reproduction instructions, evidence index, sanitized failure examples and comparison to [historical regressions](P0-REGRESSION.md). Keep raw synthetic evidence private. Label any changes from original bytes.
- Trace requirements 33 and 34 separately. Identify which observations are client-side, payer-side or unavailable. Record delegated access as unverified unless exercised. Defer Touchstone, proxy work and external assertion claims to P2.
