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

The client can query IRIS and send prefetch without granting network access to IRIS. Check the original fixture and observed logs for any dependency on callback retrieval. Record omitted or unused delegation as untested. For delegated retrieval, verify reachability from the actual container, separate scoped authorization and denial of access to a second policy by search and direct read. Host localhost is not container localhost. Do not forward IRIS Basic credentials or expose a shared endpoint. Block that path if isolation cannot be demonstrated.
