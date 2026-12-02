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
