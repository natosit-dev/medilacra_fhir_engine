# Provider FHIR investigation · 2026-12-30

**Try local IRIS first if the target is isolated for synthetic use.** If the existing namespace is shared, cannot be reset safely or lacks required search behavior, evaluate a disposable instance of DIET's pinned FHIR Candle image. No new server code. This is a source review at Engine `2382fc4`. The owner's WSL services were unavailable from the review environment.

## Evidence for the choice

- The [IRIS profile](../../apps/workbench/config/systems/iris-fhir-local.json) targets the lowercase PIQITT namespace on localhost port 52773. [Oct 16 acceptance](../../apps/workbench/docs/TESTING_RESULTS_v0.1_2026-10-16.md#L212-L262) records authenticated Patient PUT 201, GET 200 and DELETE 204. [Oct 23](../RELEASE_ACCEPTANCE_2026-10-23.md) reconfirmed metadata only. Neither establishes current uptime or multi-resource support.
- [Patient CRUD](../../apps/workbench/testscripts/iris/patient-crud.json) demonstrates the operation sequence. Its fixed ID and delete make it unsuitable for probing a shared store. Use [TransportClient.request](../../apps/workbench/toolbench/transport.py#L76-L100) for generated resources and [RunLogger](../../apps/workbench/toolbench/logging.py#L119-L145) plus JSON artifacts for evidence. No complete E0250 loader was identified in the Engine, Core, DALI or DIET searches. Verify imports and redaction. The transport accepts absolute URLs and [does not explicitly disable redirects](../../apps/workbench/toolbench/transport.py#L168-L180). Constrain each origin and prevent redirect following before credentialed use. Keep credentials local.
- DIET's [reference stack](https://github.com/natosit-dev/DIET/blob/b5242c065b1a66b50130297a414e5267a6923bb9/config/reference-stack.json) pins Candle as synthetic_ehr. [Inventory T01](https://github.com/natosit-dev/DIET/blob/b5242c065b1a66b50130297a414e5267a6923bb9/docs/evidence/P-027-dependency-inventory.csv) records execution. The [Compose override](https://github.com/natosit-dev/DIET/blob/b5242c065b1a66b50130297a414e5267a6923bb9/deploy/isolated/docker-compose.isolated.yml) uses the upstream stack. Standalone R4 setup, search semantics and isolation still need proof. Reuse only the image if required. DIET's [payer lab](https://github.com/natosit-dev/DIET/blob/b5242c065b1a66b50130297a414e5267a6923bb9/docs/LAB-P1.md) used projected prefetch without a provider endpoint. It cannot establish delegated retrieval here.

## Read-only first check

From the Engine root in the existing Workbench environment, confirm the effective local profile points to the intended test system, then run the existing [metadata script](../../apps/workbench/testscripts/iris/capability-statement.json).

```bash
(cd apps/workbench && python -m toolbench.run \
  --system iris-fhir-local --credential none \
  --testscript testscripts/iris/capability-statement.json)
```

Retain the CapabilityStatement, version, advertised interactions and search parameters. A successful script checks HTTP and resource type only. Confirm R4, the actual namespace and authorization for isolated writes before seeding. Never reset the PIQITT namespace or overwrite an existing record.

## Qualification matrix

The [recorded discovery](P0.1-RUNTIME.md) matched [these templates](P0.1-FINDINGS.md). Fetch discovery again at execution. Log each actual key, template, context substitution, resolved relative URL, status, response and corresponding outgoing value. Never populate prefetch from this table.

| Key | Historical template | Discriminating check |
|---|---|---|
| patient | `Patient/{{context.patientId}}` | Exact ID and birth date |
| coverage | `Coverage?patient={{context.patientId}}&status=active` | Include active selected policy, exclude inactive and other patient |
| encounter | `Encounter/{{context.encounterId}}` | Seed a linked encounter for this test. Record missing context separately |
| practitionerRoles | `PractitionerRole?practitioner={{context.userId}}` | Match the referenced Practitioner and exclude another user |
| practitioner | `{{context.userId}}` | Resolve typed user reference once |
| deviceHistory | `DeviceRequest?patient={{context.patientId}}&status=active,on-hold,completed` | Include qualifying history and exclude the draft order |
| medicationHistory | `MedicationRequest?patient={{context.patientId}}&status=active,completed` | Match both listed statuses, exclude other patients and statuses |
| serviceHistory | `ServiceRequest?patient={{context.patientId}}&status=active,completed` | Match both listed statuses, exclude other patients and statuses |

Use known matches and exclusions in a separate qualification run. Check result identities across pages. A 200 with ignored filters or an empty store proves little. Distinguish empty searches, missing input, unsupported templates and failures. Read back the payer Organization separately and trace how its reference resolves. The Coverage template requests no Organization include. Avoid silently enriching the returned Bundle.

## What the payer can see

The client can query IRIS and send prefetch without granting network access to IRIS. Track prefetch augmentation and subsequent reference reads separately. Record omitted or unused delegation as untested. For delegated retrieval, verify reachability from the actual container, separate scoped authorization and denial of access to a second policy by search and direct read. Host localhost is not container localhost. Do not forward IRIS Basic credentials or expose a shared endpoint. Block that path if isolation cannot be demonstrated.

## Dec 30 update from owner-supplied terminal excerpts

The local IRIS R4 metadata advertises all nine resource types, required search parameter names, updateCreate, versioned-update, history and system transactions. Live payer discovery still lists the same eight templates. Actual search results, authenticated writes for this scenario and isolation remain unverified.

### Dec 28 control A (age 66)

In order-sign-execution.log lines 4–26, the local server and request fhirServer point to the same FHIR base inside the payer container. The request supplied no fhirAuthorization. The payer performed HTTP reads against its own server.

| Source | Observed |
|---|---|
| Incoming prefetch | Patient and a collection Bundle containing one Coverage. The draft DeviceRequest came in context. |
| Payer augmentation | Practitioner read returned version 1. Service, device and medication histories and practitioner roles returned Bundles. Entry counts are unknown. |
| Skipped | Encounter lacked context.encounterId. |
| Additional access | Lines 27–36 show a search through prefetch for the payor reference, then local HTTP reads of Organization/cms and Practitioner/full. |

Later direct probes returned 200 for the Organization and Practitioner and 404 for the Patient, Coverage and draft order. These probes describe the later state only. The full evidence archive still awaits independent audit.

### Dec 28 control B (age 76) and comparison

In order-sign-over70-execution.log lines 4–24 the local and requested FHIR bases again coincide. Both runs flagged six missing keys and followed the same sequence of five requests against the payer's own FHIR server. Both skipped Encounter after the device search because the template could not resolve.

| Operation | A log lines | B log lines |
|---|---|---|
| ServiceRequest search | 9–13 | 9–11 |
| Practitioner/full read, version 1 | 14–16 | 12–14 |
| DeviceRequest search | 17–19 | 15–17 |
| Encounter skipped | 20 | 18 |
| MedicationRequest search | 21–23 | 19–21 |
| PractitionerRole search | 24–26 | 22–24 |
| Check seven prefetch keys for Organization/cms | 27–33 | 25–31 |
| Read Organization/cms, then Practitioner/full again | 35–36 | 32–33 |

The observed search parameters match. The four search Bundles have different IDs across runs. Neither excerpt establishes their contents, which fields CQL used, or why a second Practitioner read occurred. The matching sequence strengthens the age comparison while leaving independence of provider retrieval untested.

### P1 implication

Keep the [rule controls](P0.1-RUNTIME.md). The observed self-reads cannot demonstrate independent provider retrieval. Capture access logs alongside outgoing prefetch even when all keys are supplied. In particular, the Coverage search does not request the payor resource. Test how that reference resolves before depending on a prefetch-only path. Use distinguishable synthetic provider identifiers where possible and preserve the payer program identifier. Record which system answered each read and flag accidental fallback to payer fixtures.
