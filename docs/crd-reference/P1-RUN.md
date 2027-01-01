# E0250 · P1 local operator guide

Run from the repository root in the Engine environment. The CLI defaults to offline preview. The other modes write to IRIS. No SHN, Touchstone or delegated retrieval participates. This is an experimental client for a single pinned service. Read [D26–D28](DECISIONS-WORK-LOG.md) for review status.

## Start offline

```bash
python -m pip install -e '.[dev]' 'requests>=2.32' 'jsonpath-ng>=1.7'
python -m pytest -q tests/test_crd_reference.py
python -m apps.crd_reference preview
```

The printed private directory under ~/crd-p1-evidence contains A-preview.json and B-preview.json. Compare Patient.birthDate (1960-05-15 vs 1950-05-15), the derived age and identical draft DeviceRequest. Preview makes zero network calls and does not generate payer decisions.

## Qualify the provider

Use only a disposable, isolated, synthetic-only IRIS namespace. The CLI takes the lowercase path component under http://127.0.0.1:52773/csp/healthshare/ and appends /fhir/r4. Confirm the target locally. Supplying the namespace affirms isolation. The client cannot infer it from metadata. Do not use a shared PIQITT store. No automated cleanup or reset. Fresh per-run IDs and create-only transaction entries keep failed runs inspectable. Expect 26 qualification records (seven baseline, six identity, role and policy controls, and 13 history records; see controls in run.py).

Keep IRIS_FHIR_USER and IRIS_FHIR_PASSWORD in the local environment. Confirm the [pinned payer](P0.1-RUNTIME.md) startup logs and loopback mapping to port 18081. Live modes check the running container name and image ID, R4 metadata on both endpoints and exact order-sign discovery. An unexpected build or service requires review.

```bash
read -r -p 'Isolated synthetic IRIS namespace: ' NS
python -m apps.crd_reference qualify --isolated-namespace "$NS"
```

Qualification writes a transaction, reads every seed back, then runs eight actual discovery queries. Expected membership includes matches and exclusions for status and patient or practitioner. Unexpected entries, paging, missing results or contradictory totals stop execution. Both orders of two active policies must select the one linked by insurance. No order-sign POST in this mode.

## Direct pair

```bash
start=$(date -u +%Y-%m-%dT%H:%M:%SZ)
python -m apps.crd_reference pair --isolated-namespace "$NS"
result=$?
docker logs --since "$start" crd-p01-f99fdd3 2>&1 | grep -E 'CrdPrefetchSvc|ResourceResolver|fhirtest.access'
printf 'Pair exit status %s\n' "$result"
```

Pair repeats qualification and adds two separate seven-resource trials. Each trial uses fresh logical IDs and hookInstance. Both use seed 43 and the same UTC day. The age split must still hold. The runner checks payer assertion date against that day. Avoid midnight rollover. The normalized request comparison removes only trial ID prefixes, hookInstance, server versions/timestamps and patient birth date. A failed run may leave earlier writes in place.

- **Requirement 33.** Follow events.json from discovery to the resolved paths in each source snapshot, returned JSON and submitted body. The runner projects searchsets into collection Bundles without paging links or search metadata. It keeps the selected Coverage only. The independently read Organization appears under supplemental payorOrganization. The supplemental user key copies practitioner because [the pinned resolver](https://github.com/HL7-DaVinci/br-payer/blob/f99fdd3872fe7811c0fad9d21448652c6133296d/server/src/main/java/org/hl7/davinci/cdshooks/shared/ResourceResolver.java#L341-L358) checks user before a server read and [scans prefetch for referenced resources](https://github.com/HL7-DaVinci/br-payer/blob/f99fdd3872fe7811c0fad9d21448652c6133296d/server/src/main/java/org/hl7/davinci/cdshooks/shared/ResourceResolver.java#L104-L124). These two extra keys are payer-specific hypotheses. Inspect payer access logs for fallback reads even on success.
- **Requirement 34.** Verify the selected Coverage, beneficiary, payor and period against the draft. No fhirServer or fhirAuthorization is sent. Delegated access remains untested. A rejection of the prefetch-only body is a finding. Do not substitute the payer's localhost FHIR URL.
- **Action.** Inspect each card and systemActions in the response. Require one matching update and the expected documentation, questionnaire canonicals, billing code if present, assertion and Coverage. Preserve the payer assertion verbatim. Apply only the coverage extension, re-read before writing, require If-Match and compare an independent read-back at a new version. Missing pa-needed is not a PA determination.

## Evidence and failures

Use the printed run directory. environment.json identifies versions and revision. events.json indexes HTTP method, path, status, timing and artifact stem. Numbered files contain logical JSON, not wire bytes. Successful controls also have A-order.json and B-order.json with before, proposed, applied and readBack. Exit 1 means inspect the last event and preceding artifacts. For example, HTTP 412 stops the write path without retry. HTTP error bodies, raw exception strings and sensitive content are deliberately excluded. Keep all logs private.

Initial targeted checks on a partial checkout of a66e33a plus this change, Python 3.12, exit 0 for each:

- python -m pytest -q tests/test_crd_reference.py — 25 passed using synthetic data and mocked HTTP.
- From apps/workbench, python -m pytest -q tests/test_workbench_core.py — 16 passed.
- Preview produced two source snapshots. The [historical regression baseline](P0-REGRESSION.md) covers broader suites that were not rerun here. Live IRIS transactions, actual payer acceptance, server-side provenance and P2 assertions remain unverified.

## Dec 30 · First live qualification stopped at Coverage

Owner-reported run at 72038fc completed the seed transaction, individual read-backs and discovery-driven Patient read. The Coverage search returned both expected policies plus the cancelled and other-patient controls, all marked match. The subsequent ten GETs each returned the same four IDs, including the nonexistent patient query. Single-filter failures rule out an AND vs OR explanation alone. Root cause open. No order-sign was submitted.

From the Engine root with the local IRIS variables set, run this against the existing synthetic EPALAB state only. Substitute the original qualification directory name for RUN_ID.

```bash
python -m apps.crd_reference.coverage_probe RUN_ID
```

The probe reads EPALAB metadata, then compares default GET, strict GET and strict form POST to the FHIR _search route. The unknown parameter is intentional. Current fixture expectations are primary + alt for the original query, off alone for cancelled, and no matches for missing or other-cancelled. Inspect row identities and OperationOutcome issues, not only totals. The probe reports the first page and preserves logical responses under ~/crd-p1-diagnostics. Completion means collection finished. It never qualifies the provider, creates records or contacts the payer. The new probe test plus the original 25 CRD tests passed with mocked HTTP.

## Jan 1, 2027 · Coverage status predicate absent in EPALAB

Owner-reported results on IRIS for Health 2026.1 Build 235U, synthetic data only. The diagnostic at dc9d808 found Coverage.patient, beneficiary and status advertised. Across default GET, strict GET and strict form POST, six supported Coverage filter cases each returned the same four policies. Coverage and Patient _id controls selected the intended records. An unknown parameter produced an invalid issue under default handling and HTTP 400 under strict handling. In a separate 14-query count check, 13 matched expectations. Only Coverage status failed.

The owner enabled SQL logging in EPALAB, ran two strict GETs, then disabled the SQL channel. Comparison of the reported JsonAdvSQL match queries, with whitespace simplified:

| Search | Predicate in logged SQL | Bound value | SQL rows | Bundle total |
|---|---|---|---:|---:|
| DeviceRequest?status=completed | A.status_Value = ? | completed | 1 | 1 |
| Coverage?status=cancelled | No WHERE clause | None logged | 4 | 4 |

The unexpected count was already present at match-query execution. This localizes the **status** discrepancy to or before SQL generation. No SQL trace yet for patient or beneficiary. Cause remains open. Check the generated Coverage column definitions, then compare an explicit status filter against the stored search values if that column exists. Preserve the current records and original trace. No reindex, client-side workaround or relaxation of qualification. P1 remains blocked before order-sign.

### Search table inspection (same namespace and run)

Owner-reported INFORMATION_SCHEMA.COLUMNS results for HSFHIR_X0001_S show 14 columns on Coverage and 64 on DeviceRequest. Coverage has identity, source, version and timestamp fields only. Its four rows have MDVersion 1 and distinct _id_Value values. Selecting A.status_Value from Coverage failed at prepare with SQLCODE -29 (field absent). DeviceRequest has status_Value and patient reference columns. Its six status values include exactly one completed order.

This rules out a merely empty status_Value column on the observed Coverage table. It does not rule out separate search relations, or establish why the match query omitted the predicate. Inspect the local SearchColumn metadata, related tables and a second namespace's schema before changing the repository. Compare metadata only across namespaces. No reindex or schema edits.

### Jan 1 · Search mapping comparison

The owner queried HS_FHIRServer_Storage_Json.SearchColumn for Coverage and DeviceRequest in EPALAB. All 18 returned mappings belong to DeviceRequest (including patient and status). Zero rows matched Coverage. The first related-table query filtered TABLE_NAME only. It cannot exclude columns in tables where only TABLE_SCHEMA mentions Coverage.

Of 194 tables with at most 14 columns, 146 are three-column Compartments tables and 48 have exactly 14 columns. Using the 146 compartment name stems as an ordering, 28 consecutive stems from Appointment through CoverageEligibilityRequest have 14-column base tables. The preceding AllergyIntolerance and following CoverageEligibilityResponse do not appear among the 14-column tables. This suggests a broader pattern worth testing. It does not establish failures for 48 resources or prove an installer fault.

Run this read-only comparison in EPALAB and PIQITT. Preserve missing mappings as explicit zeroes. Compare repository keys if a namespace contains multiple endpoints.

```sql
SELECT T.TABLE_SCHEMA, T.TABLE_NAME, COUNT(S.ParamName) AS Mappings FROM INFORMATION_SCHEMA.TABLES T LEFT JOIN HS_FHIRServer_Storage_Json.SearchColumn S ON UPPER(S.ResourceType)=UPPER(T.TABLE_NAME) WHERE T.TABLE_SCHEMA LIKE 'HSFHIR%X%S' AND T.TABLE_NAME IN ('AllergyIntolerance','Appointment','Claim','Condition','Coverage','CoverageEligibilityRequest','CoverageEligibilityResponse','DeviceRequest') GROUP BY T.TABLE_SCHEMA,T.TABLE_NAME ORDER BY T.TABLE_SCHEMA,T.TABLE_NAME
```

No direct modification of generated tables or metadata. PIQITT provides a second installation on the same instance, not an independent product build.
