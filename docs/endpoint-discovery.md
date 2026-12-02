# Endpoint Discovery — v0.1 (2026-12-01)

Scope: Epic's published Brands Bundle, directory inventory, public FHIR/SMART
discovery, and offline analysis. IRIS, authenticated clinical access, other
vendors, scheduled collection and conformance testing are explicitly deferred.

## Run

From the repository root:

    python -m streamlit run app.py

Select Inspection & Tools → Endpoint Discovery. Download the official Epic
directory, or import a previously saved endpoint CSV or Brands Bundle JSON.
Import saved probe JSON files separately. Importing and comparing files make
no network requests. Use the original CSV bytes to associate existing probe
reports with the exact directory snapshot (SHA-256).

For the Dec 1 data, import the 831-record CSV and all three probe JSON files.
Expected baseline: 780 unique normalized HTTPS URLs (verify against the actual
CSV), 10 observed URLs, 14 observation sets, 28 HTTP 200 responses, 28 verified
bodies, two release labels and one REST capability signature.

Select up to ten directory endpoints explicitly and confirm applicable terms
before collecting. The page will not probe on rerun. Select an endpoint and an
observation set to see the original declarations and evidence. Compare latest
verified metadata across two endpoints and export the inventory and reports.

## CLI compatibility

The original two scripts from the Dec 1 endpoint discovery experiment are
adapted into callable modules with their original CLI switches and output schema:

    cd apps/workbench
    python -m toolbench.epic_endpoints --input /path/to/brands.json
    python -m toolbench.epic_probe /path/to/endpoints.csv --match UTSW

Both scripts remain usable without Streamlit or new runtime dependencies.
CLI and UI share extraction, request and persistence logic.

## Storage and decisions

Data is stored locally under apps/workbench/data/endpoint_discovery/:
directories/ (raw bundle and CSV) and observations/ (timestamped JSON reports).
Imported files use content hashes as filenames; duplicate identical reports are
read once. Repeated requests in separate runs are retained. Reports from other
CSV hashes are excluded rather than silently attributed to the selected snapshot.
The data directory is ignored by Git. Production artifacts are not committed.
Generated analysis and observation exports use UTC timestamp-prefixed filenames
and include a matching generated_at field (snapshot preparation time, not
request time). Original probe exports retain their stored filenames and bytes.

Metadata and SMART are separate observations. A response is verified when its
raw UTF-8 body matches the recorded SHA-256, byte count and parsed JSON document.
This verifies internal consistency, not origin or conformance. Failed and
incomplete requests remain visible; declarations from invalid evidence are not
included in capability comparisons.

Signature algorithm rest-without-security-v1 excludes only REST security blocks,
canonicalizes object keys, and retains array order and all other REST fields.
This is exact normalized declaration equality, not semantic equivalence.

## Boundaries

Public discovery uses only GET /metadata and GET /.well-known/smart-configuration
on selected HTTPS directory URLs, with normal TLS verification, no proxy,
redirects, retries or credentials, 15-second socket timeout, 2 MiB response
limit, sequential requests separated by two seconds and stop on 429/503.
DNS precheck rejects non-global addresses but does not provide network isolation
or DNS-rebinding protection. Use only trusted directory sources, locally, as
a single operator. Do not deploy this page as an untrusted multi-user service.
No claim of permission for broad automated collection is made.

Directory download uses the fixed official URL, reports progress, limits the
body to 256 MiB and preserves partial files. The existing launcher changes
process cwd, so evidence paths are resolved relative to the module, and no
background workers are introduced.

## Verification

Offline unit tests cover directory extraction, grouping, evidence verification,
provenance, signature comparison, collection selection and simulated backpressure.
Run from apps/workbench:

    python -m pytest -q tests/test_endpoint_discovery.py

The existing unified navigation test also covers the additional page. No live
production requests should run in CI.

Implementation: ChatGPT (Radiant Control), at owner direction. Source scripts:
Dec 1 chat artifacts epic_endpoints.py v0.2 and epic_probe.py v0.1. Imported
logic retained with small callable extraction, explicit selection and bounded
public DNS checks; UI and analysis are new. No IRIS work or additional
dependencies.


## Bulk collection library — v0.2

A separate terminal process runs the sequential collector. Streamlit reads
checkpoints and displays collection progress; it does not start bulk work.
The Collection manager displays the exact commands for the selected snapshot.
First import previous probe JSON reports to avoid repeated requests.

From apps/workbench, using an existing directory CSV:

    python -m toolbench.epic_collect plan /path/to/endpoints.csv

Planning is offline: it copies the exact CSV into a timestamped collection,
creates a manifest, and checks for prior recorded discovery paths from the same
directory hash. Inspect the pending/reused/uncertain counts before running.
An unfinished campaign for the same snapshot must be resumed, not replanned.

    python -m toolbench.epic_collect run /path/to/collection --confirm-public-discovery
    python -m toolbench.epic_collect status /path/to/collection

The explicit flag indicates the operator has reviewed applicable terms and
has permission for this acquisition. One GET per standard discovery path
(metadata and SMART), not one GET total per endpoint. Sequential, existing
two-second delay, verified HTTPS, no credentials, retries, redirects, or
clinical queries. A 429 or 503 records the response and pauses the campaign;
the persisted Retry-After (minimum 60 seconds) must expire before manual resume.
Do not run the standalone small-sample CLI concurrently.

Storage:

    data/endpoint_discovery/
      directories/
      observations/              # original small runs, imported and retained
      collections/<UTC timestamp>-collection/
        directory.csv            # exact frozen source bytes
        manifest.json            # task identities and reused evidence references
        observations/<task hash>-probe.json

Each request is checkpointed before the network operation and atomically
replaced after its response is recorded. In-flight intents left by interruption
are uncertain, not retried, even when a new plan is created for the same
snapshot. There is no exactly-once delivery guarantee across process crashes.
Failed responses are terminal observations; an uncertain intent is not a
successful or recorded response. Resume uses the same run command. A collection
can finish with uncertainty. Inspect pending and uncertain separately.

The manifest references reused local evidence files by absolute path and
SHA-256; preserve the original library in place. Portable bundle export and
relocation are deferred. The existing analysis interface groups the per-request
files by collection and endpoint while retaining prior small runs separately.
No duplicate copies of reused observations enter the analysis. A local OS
file lock prevents overlapping bulk and Streamlit collection jobs.

For the Dec 1 directory, 780 unique URLs imply 1,560 discovery paths. If the
three original runs are imported, expect 20 paths reused and 1,540 pending
(before any additional local observations). These are planning counts, not
claims of reachability. Successful/unsuccessful collection counts describe
newly recorded requests; reused and uncertain are separate counts.

## Roadmap (not implemented)

- Investigate ASTP/ONC Lantern's public endpoint data and available exports,
  licensing, collection cadence, raw evidence availability and identifiers.
- Add an offline Lantern directory/capability adapter if appropriate; compare
  source provenance and coverage with independent observations.
- Portable library export/relocation, longitudinal comparison and additional
  directory sources when needed. IRIS and authenticated clinical tests remain
  out of scope.

Bulk tests use mocked requests only:

    python -m pytest -q tests/test_endpoint_discovery.py tests/test_epic_collect.py
