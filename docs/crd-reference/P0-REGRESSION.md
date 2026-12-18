# P0 regression report · 2026-12-18

The Nerd · sanitized local results. Engine feature/crd-2.1-reference at b1651a79be800963140c339924530ebc84fc1ad2. Clean git status before execution. Parent 8a372eb4e6d896c270d158bc80d199bd97257ef8 differs only by six docs/crd-reference files. Debian 13 Linux x86_64, Python 3.12.16, setuptools 84.2.1, wheel 0.48.0, shared interpreter with user packages. This was not a clean-room installation. Public Git clones encountered a certificate chain error. Per-command TLS verification bypass was used for anonymous reads only, with revisions checked against the GitHub connector or pinned inventory. No global change. Use normal verified Git on a trusted host.

## Replay and observed outcomes

Start in that Engine checkout. For isolation use a disposable Python environment. README specifies Python >=3.10. Versions below are observed, not a lockfile. Run commands independently to retain failures.

| Command in execution order | Exit | Observation |
|---|---:|---|
| `python -m pip install -e '.[dev]'` | 0 | medilacra-fhir-engine 0.1.0 editable, Faker 40.83.0, pytest 9.2.0 |
| `python -m pytest -q` | 2 | 12 collection errors, 3 warnings in 1.19s. Missing duckdb ×4, jinja2 ×1, requests ×1, toolbench ×5 and one module collision |
| `python -m pytest -q tests` | 0 | 17 passed, 1 warning in 0.15s |
| `docker --version` | 127 | command not found |
| Seed probe below | 0 | four supporting resources, draft order, requester absent, repeated request equal |
| `python -m pip install 'duckdb>=1' 'jinja2>=3.1' 'requests>=2.32' 'jsonpath-ng>=1.7'` | 0 | Diagnostic app dependencies only, resolved 2.0.1, 3.1.6, 2.34.2, 1.18.0 respectively |
| `(cd apps/mvp0 && python -m pytest -q tests)` | 1 | 122 passed, 2 failed, 37 warnings in 3.74s |
| `(cd apps/workbench && python -m pytest -q tests)` | 0 | 40 passed, 1 warning in 0.38s |
| `python -m pytest -q` | 2 | 6 collection errors, 3 warnings in 1.92s |
| `python -m pytest -q tests` | 0 | 17 passed, 1 warning in 0.09s |

Remaining root collection failures involve Workbench imports of toolbench in test_connectivity, test_endpoint_discovery, test_epic_collect, test_explain and test_workbench_core. Pytest imported connectathon.shn_provider.test_case from apps/mvp0 before collecting the same module under src. Separate working directories diagnose this collision without altering test discovery. Root tests cover smoke, source integrity, credentials and navigation. They do not qualify CRD.

MVP-0 failures under apps/mvp0/tests:

- test_connectathon_piqitt_integration.py::test_real_piqitt_converter_can_feed_local_connectathon_pack asserted that PIQITT_REPO must identify a separate Connectathon checkout. Unset here.
- test_disco_inferno.py::test_fast_hl7_export_skips_sdoh_lookups_without_changing_shared_builder raised FileNotFoundError for ./ref/address.csv. No replacement data supplied.

Warnings included pytest plugin and datetime deprecations. Generated untracked logs/ excluded. No tracked runtime or test edits.

Separate natosit-dev/medilacra checkout 8306240f678d4444dd3e57e4f534477e24faff0d, same interpreter, after app dependencies: `python -m pytest -q tests/test_shn_touchstone_transport.py` exited 0, 8 passed, 1 warning in 0.17s. Fake HTTP only.

## Seed probe

Run at Engine root after editable install. Checks linkage within the projection only.

```bash
python - <<'PY'
from connectathon.shn_provider.scenario import get_scenario
from connectathon.shn_provider.scenario_registry import build_scenario_reality
from connectathon.shn_mvp0 import supporting_fhir
from connectathon.shn_provider.crd import build_request
s = get_scenario("lumbar-fusion-auth")
r = build_scenario_reality(s, 43)
f = supporting_fhir(r)
q = build_request(s, 43)
c, p = q["context"], q["prefetch"]
o = c["draftOrders"]["entry"][0]["resource"]
assert c["patientId"] == p["patient"]["id"] == f["patient"]["id"]
assert o["subject"] == p["coverage"]["beneficiary"] == {"reference":"Patient/"+c["patientId"]}
assert o["insurance"] == [{"reference":"Coverage/"+f["coverage"]["id"]}]
assert p["coverage"]["id"] == f["coverage"]["id"]
assert f["coverage"]["payor"] == [{"reference":"Organization/"+f["payer"]["id"]}]
assert p["coverage"]["payor"][0]["reference"] == "#"+p["coverage"]["contained"][0]["id"]
assert c["userId"] == "Practitioner/"+r.encounter.ordering_provider_id
assert o["id"] == f["service_request"]["id"]
print(sorted(f), o["status"], "requester" in o, q == build_request(s, 43))
PY
```

Observed stdout:

```text
['coverage', 'patient', 'payer', 'service_request'] draft False True
```
