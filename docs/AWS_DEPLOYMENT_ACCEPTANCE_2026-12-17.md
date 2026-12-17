# Medilacra on AWS — first authenticated execution checkpoint (2026-12-17)

**Status:** AWS single-instance deployment is **running and externally reachable via private SSM tunnel**; authenticated SHN test exchange and export evidenced. **Neither uploaded reference-suite run passed in full.** This is not a conformance or production-readiness certification.

**Evidence basis:** Operator-provided terminal transcripts, UI screenshots, and four uploaded artifacts reviewed on 2026-12-17. Raw ZIPs and CRD payloads **are deliberately not committed** to this repository. The claims below distinguish host/operator observations from archived machine-readable evidence.

## 1. Working installation and operational path

| Item | Verified finding and qualification |
| --- | --- |
| AWS host | Medilacra EC2 instance ID `i-09b7b758d9e24926f` in `us-east-1`; Ubuntu operator shell hostname `ip-10-40-11-239`, local user `ubuntu`. Do not confuse with IRIS payer `i-099f7164520dd8a1a`. |
| Workstation | Windows/WSL, AWS CLI SSO profile `shn-testing`, SSM session connected to instance; **AWS CLI profile is on WSL, not in the remote EC2 shell**. |
| Docker | Docker 29.10.0 and Compose 5.8.0 previously observed. `ubuntu` granted membership of `docker` group; `docker ps` succeeded without sudo. Docker group is root-equivalent and must be an authorized infrastructure role. |
| Repository/image | Host checkout of `natosit-dev/medilacra_fhir_engine` feature branch `feat/aws-instance-mvp-20261120` at `c62c8473fea343e76eb3d233bf2fb9132dcbbdc2` immediately before operator-reported successful Docker build (2026-12-16). Image tagged `medilacra-unified:mvp`. **This checkout SHA is supported by the shell transcript, not by the ZIP execution context.** |
| Instance | Container `medilacra-nat-50c0d9e8`, stable instance ID `nat-50c0d9e8`, local EC2 binding `127.0.0.1:18510→8501/tcp`. User reported `healthy` status after ~10 hours of uptime and `curl /_stcore/health` returned `ok`. |
| Browser | Local WSL `AWS-StartPortForwardingSession` from laptop port `18510` to EC2 host `18510`. Windows browser opened `http://localhost:18510`. SSM tunnel loss does **not** imply Docker container loss. |
| SFTP | Ubuntu `ssh.socket` active; systemd listening on port 22. Operator generated SSH keypair, installed public key under `/home/ubuntu/.ssh/authorized_keys`, verified host key, successfully entered through WinSCP via SSM-forwarded port `12022`. Neither public inbound SSH security group rules nor public Streamlit exposure were required. |
| SHN JSON | Operator transferred locally held OAuth JSON to EC2 host `/srv/medilacra/workspaces/nat-50c0d9e8/state/secrets/shn-client.json`, restricted permissions and selected **container** path `/workspace/state/secrets/shn-client.json` through Streamlit Authentication UI. Existing workspace/state bind mount enabled this **without** rebuilding the image or creating a new instance. |
| OAuth | Both exported test runs include `auth.token.requested` and `auth.token.acquired`, followed by reuse events; this demonstrates that OAuth client-credentials token acquisition succeeded during the runs. It does **not** prove credential provisioning/rotation via AWS Secrets Manager. |
| Evidence provenance | ZIPs identify execution mode `streamlit`, instance `nat-50c0d9e8`, port `18510`, source ref `medilacra-unified:mvp` and JSON event schema `1.0`. The ZIPs show `git_commit: null`: image tag alone is not a reproducible SHA/digest. |

### Repeatable daily startup

**Local WSL:** log in with `aws sso login --profile shn-testing` when necessary, then open SSM remote shell on **Medilacra instance ID**.

**EC2 shell:** `sudo -iu ubuntu`; `cd ~/medilacra_fhir_engine`; `python3 deploy/instance_manager.py status nat`; start with `python3 deploy/instance_manager.py start nat` **only if needed**; verify `curl -fsS http://127.0.0.1:18510/_stcore/health` returns `ok`.

**Second local WSL terminal:** open `AWS-StartPortForwardingSession` from local `18510` to remote `18510` and browse `http://localhost:18510`. The SSH/SFTP tunnel to `22`/local `12022` is separate. See [operator cheat sheet](../deploy/CHEAT_SHEET.md).

### Credential and file-transfer details

The unified app's `SHN_CLIENT_FILE` environment variable is not required if the operator selects the container file path in **Operational Reality → Authentication**, which stores it in Streamlit session state. The app confirms presence of the `client_id` and `client_secret` keys before a separate OAuth acquisition test. Paths are **server/container paths**, not Windows or WSL paths. The active file was stored in the existing per-instance persistent `state` mount. Do not copy any JSON credential, client key, token, or raw SHN evidence into Git, issues, container image layers, chat or general-purpose logs.

Host key identified by operator from Medilacra EC2 public host key (ED25519): `SHA256:caHsOjZkVLqirtISJ10+XX0LT/KJiQICjskQgqHxFFA`. Verify the host fingerprint via a trusted session each time SSH host identity changes. SSH/SFTP through SSM is a separate encrypted protocol, and SSM's shell transcript does not log its payload.

## 2. Uploaded evidence inventory (content-addressed)

All timestamps below are UTC on **December 17, 2026**. Archives were inspected in place; attached artifact filenames and SHA-256 sums are retained for private evidence reconciliation. Raw content stays out of the repository.

| Artifact | SHA-256 | Contents / integrity |
| --- | --- | --- |
| `medilacra-test-log-tp01-20261217T201038Z-4f51f5c4.zip` | `953ad1d673b3f2c8935ab2882d081f2af1025e7b422efc47bc8737ef134f3bdc` | `run.json`, `result.json`, `events.jsonl`, 5 sets of request/response/summary/transport; 82 events; **20/20** artifact bytes match manifest size and SHA-256 after `operations/` → `artifacts/` archive-path translation. |
| `medilacra-test-log-tp02-20261217T201151Z-24453814.zip` | `31b918b99daedd4bfe3a160a82f01c69ad7d2158ef74d4b2e121eda1b01e4fad` | `run.json`, `result.json`, `events.jsonl`, 3 sets of request/response/summary/transport; 52 events; **12/12** artifacts match manifest bytes and hashes. |
| `crd_request.json` | `5320c8e1538055a61ceee3f947b67654984e3a919005f38ce4263abdaa4d3bd9` | Independently supplied lumbar-fusion CDS Hooks `order-sign` request (CPT `22633`, ICD-10-CM `M43.16`, route `00301`). Not the TP-01 home-health test payload. |
| `crd_response.json` | `35ec8d7714b8621c001cc5b911287f56403d3349d21f8682060c94fda7c45aa8` | Related CRD response has zero cards and one `update` systemAction on a `ServiceRequest`; coverage `conditional`, `pa-needed=auth-needed`, `doc-needed=clinical`; no independent semantic validator report supplied. |

**Method:** for the ZIPs, extract `run.json.artifact_index`; map each indexed `operations/<stage>/<name>.json` to ZIP member `artifacts/<stage>/<name>.json`; recompute SHA-256 and compare length/expected hash. Archive bytes and individual unredacted payloads should be retained privately. No blanket assertion of secret-free payloads or authorization to publish those records is implied.

## 3. TP-01 — full 00301 round trip

- Run `tp01-20261217T201038Z-4f51f5c4`; started `20:10:38.602407Z`, completed `20:10:40.865227Z`; elapsed **2,262.8 ms**; overall **FAIL**.
- Contract is the **home-health** `G0151` / `MBR-COVERED` route `00301` flow, distinct from the separate lumbar fusion CRD sample. Five operations:
  - `crd`: **PASS**, HTTP 200, `doc-needed=clinical`, questionnaire present.
  - `dtr`: **PASS**, HTTP 200, package and expected HomeHealthAssessment questionnaire present; **warning** patient demographic prepopulation skipped because matching payer-side beneficiary identifier unavailable.
  - `pas-submit`: **PASS**, HTTP 200, ClaimResponse outcome complete, `A4` review-action (pending) and one CommunicationRequest per test expectations. This is **not authorization approval**.
  - `dtr-relaunch`: **FAIL**, HTTP **422**, payer response says no questionnaires associated with context `AUTH-TRN0003`; expected 200 plus package/questionnaire. The reason for context resolution failure is not independently established by this evidence; do not presume SHN is at fault or the test harness is correct without further comparison.
  - `pas-inquire`: **PASS**, HTTP 200, inquiry response count 1 met the test contract's minimum.
- **Comparison:** the October 23 locally accepted TP-01 evidence recorded **5/5 HTTP 200 and PASS** (see [local release acceptance](RELEASE_ACCEPTANCE_2026-10-23.md)). The December DTR-relaunch 422 is a **new observed difference** worth investigating by request/response/trace comparison, not proof of a specific defect.

## 4. TP-02 — 00300 approval path

- Run `tp02-20261217T201151Z-24453814`; started `20:11:51.645596Z`, completed `20:11:53.237854Z`; elapsed **1,592.2 ms**; overall **FAIL**.
- Contract is the `L8000` route `00300` approval path:
  - `crd`: **FAIL** assertion, HTTP 200. Expected `doc-needed=no-doc`; observed `doc-needed=admin`, while questionnaire presence matched. This mismatch is also documented in the October 23 local acceptance.
  - `dtr`: **PASS**, HTTP 200, package and PriorAuthRequired questionnaire present. Same payer identifier/demographic prepopulation warning.
  - `pas-submit`: **PASS**, HTTP 200, ClaimResponse outcome complete, `A1` / “Certified in total,” authorization field populated.
- HTTP success is not sufficient to turn an assertion failure into a passing test. A1 is a response observed for this synthetic test case, **not a production authorization**.

## 5. Acceptance matrix — strictly observed vs unproven

| Capability | Status | Evidence boundary |
| --- | --- | --- |
| AWS SSO / SSM private shell | **PASS** | User terminal transcript |
| Nonroot Docker/Compose, image build, per-user container start | **PASS for one instance** | Docker build and launch terminal output |
| Health, private localhost tunnel, unified browser UI | **PASS for one instance** | `healthy` and `ok`, UI screenshot/user confirmation |
| SSH socket, public-key auth, WinSCP transfer | **PASS for one operator** | User completed transfer; no private key published |
| SHN JSON read and OAuth token acquisition | **PASS** | Exported events `auth.token.acquired`; no secrets pasted |
| CRD/DTR/PAS exchange & evidence exports | **PASS for transport/export** | Operation summaries, events, artifact integrity |
| TP-01 complete assertion contract | **FAIL** | 422 DTR relaunch |
| TP-02 complete assertion contract | **FAIL** | CRD doc-needed mismatch |
| Two-container concurrent isolation and DuckDB persistence across restart | **NOT YET VERIFIED** | No 2-instance/DB proof supplied |
| IRIS payer/provider reachability from Medilacra EC2 | **NOT YET VERIFIED** | Separate EC2 hosts' FHIR Docker ports previously loopback-only |
| CloudWatch, evidence S3, ECR digest deployment, Secrets Manager retrieval/rotation | **NOT YET VERIFIED** | Local container image; not cloud distribution/integration |

## 6. Immediate follow-ups, without expanding the architecture

1. **Preserve original ZIPs privately**, record their SHA-256s, and compare the December TP-01 DTR-relaunch request/context with the October 23 successful run. Query traces if authorized; retain the actual HTTP 422 error. This is the first substantive change to investigate.
2. Clarify TP-02 `doc-needed` contract expectation (`no-doc` vs `admin`) with test/payer owners; do not silently relax assertions solely to obtain green badges.
3. Keep test log provenance honest: the current ZIPs have `git_commit: null` and only the mutable tag `medilacra-unified:mvp`. On EC2 inspect the immutable image ID and OCI revision label; for future runs record the image digest or pinned source SHA explicitly.
4. Test two independent instances, filesystem isolation, and persistent DuckDB only when additional operator usage warrants it; don't claim them from offline unit tests.

**Disposition:** First hosted single-user Medilacra runtime and authenticated SHN workflow **accepted as a functional integration milestone**, with **explicit failed test contracts and unresolved production/security gates**. Evidence and expected/observed semantics retained, not recast as generalized SHN conformance.
