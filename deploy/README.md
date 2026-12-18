# Medilacra private AWS instance MVP

**Status (2026-12-17):** The **single-operator Medilacra EC2 instance is deployed and healthy**, reachable privately through SSM and tested with live SHN OAuth and CRD/DTR/PAS exchanges. The two exported reference test contracts have **overall FAIL** results; see [AWS deployment acceptance checkpoint](../docs/AWS_DEPLOYMENT_ACCEPTANCE_2026-12-17.md). Two-instance isolation, IRIS connectivity and AWS managed service integrations are **not yet accepted**. Deployment branch: `feat/aws-instance-mvp-20261120`.

## Harvested behavior

The application is still the unified Streamlit `app.py`, `unified/page_catalog.py`, and `unified/legacy.py` from `medilacra_fhir_engine`. Existing SHN CRD/DTR/PAS reference runners and Workbench TestScript execution remain unchanged. Existing SHN `run.json` / `events.jsonl` and Workbench evidence formats are preserved. The two existing execution-context builders now add optional `medilacra_instance_id`, `medilacra_host_port`, and `medilacra_source_ref` fields so each test run can be traced to its isolated container without changing assertion logic or event schemas. October 23 accepted local reference: commit `82c184146afcac3979ed86808ddf91c6d5fc207d`.

## New deployment wrapper

- `deploy/Dockerfile`: unified app in Python 3.10; records resolved dependency versions inside the image. Dependency ranges and base image must be locked to an approved digest for fully reproducible releases.
- `deploy/instance_manager.py`: CLI `create`, `list`, `start`, `stop`, `restart`, `status`, `logs`. Uses Docker Compose and an atomic locked registry. No destructive deletion in v0.1; stopped instances retain ports until a reviewed deprovisioning mechanism is implemented.
- `deploy/entrypoint.py`: Streamlit launcher and JSON operational events with instance/port/image identity. Best-effort credential-line suppression is not a guarantee for arbitrary exception output or sensitive payloads.
- `deploy/output_index.py`: on-demand, metadata-only inventory of the shared run root; does not read payloads, follow symlinks or run a background watcher.
- `deploy/tests`: offline tests of ports, instance separation, secret mounts, registry, Compose arguments and logging.

**Runtime:** one container and Streamlit process per operator; host ports `18510`–`18549` bind exclusively to EC2 `127.0.0.1`; Streamlit listens on container port `8501`. An SSM tunnel grants private workstation access without a public listener. A per-user port is **not** application authentication. The existing `unified/legacy.py` process-wide `os.chdir()` remains unsafe for concurrent sessions *inside the same container*; a container per operator only solves cross-container process sharing. Do not treat this as certified multi-tenant hosting.

**Storage:** `/srv/medilacra/workspaces/<instance-id>/` stores user input, caches, uploads and configuration; `/srv/medilacra/runs/p<port>_<instance-id>/` stores separate `workbench`, `shn`, `hl7`, `disco`, and `mvp0-logs` output paths via bind mounts. All runs are discoverable from one root while individual instances cannot write into one another's mounted directories. Host Docker administrators can still access them all. Existing experiment run IDs are preserved; the port is a human-readable path hint, not the identity key.

## Initial installation on `shn-testing-medilacra` (historical first-time procedure; do not repeat for daily use)

Target EC2: `i-09b7b758d9e24926f`. On 2026-12-16 the operator **successfully built** local image `medilacra-unified:mvp` using checkout SHA `c62c8473fea343e76eb3d233bf2fb9132dcbbdc2`, created instance `nat-50c0d9e8` and launched it on port `18510`. This block documents how that was established, **not a recommended daily start routine**.

Work as an authorized **non-root** Docker operator; the manager refuses root execution so it doesn't accidentally run application containers as UID 0.

```bash
sudo install -d -o "$USER" -g "$(id -gn)" -m 700 /srv/medilacra
git clone https://github.com/natosit-dev/medilacra_fhir_engine.git
cd medilacra_fhir_engine
git switch feat/aws-instance-mvp-20261120
git status --short
git rev-parse HEAD
docker build -f deploy/Dockerfile --build-arg MEDILACRA_SOURCE_SHA="$(git rev-parse HEAD)" -t medilacra-unified:mvp .
python3 deploy/instance_manager.py create nat --image medilacra-unified:mvp --port 18510
python3 deploy/instance_manager.py start nat
python3 deploy/instance_manager.py status nat
python3 deploy/instance_manager.py list
python3 deploy/instance_manager.py logs nat
```

From **local WSL** (not from inside an SSM remote shell), open the browser tunnel and leave its terminal running:

```bash
aws sso login --profile shn-testing
aws ssm start-session --profile shn-testing --region us-east-1 \
  --target i-09b7b758d9e24926f \
  --document-name AWS-StartPortForwardingSession \
  --parameters '{"portNumber":["18510"],"localPortNumber":["18510"]}'
```

Browse to `http://localhost:18510`. The second operator should use a separate port and SSM tunnel, e.g. `18511`.

## WinSCP/SFTP from Windows — automatic SSM proxy (verified 2026-12-18)

**Preferred method:** WinSCP saved Windows site named `Medilacra AWS (SSM)`. Uses Windows-native AWS CLI / Session Manager plugin and the Windows `shn-testing` SSO profile; **no separately running WSL SSH tunnel required**.

- Protocol: SFTP; host: `i-09b7b758d9e24926f`; port: `22`; username: `ubuntu`; key: previously authorized private Windows `.ppk`.
- Advanced → Connection → Proxy: `Local`; DNS at proxy end: `Yes`.
- Local proxy command:

```text
aws ssm start-session --target %host --document-name AWS-StartSSHSession --parameters "portNumber=%port" --profile shn-testing --region us-east-1
```

When SSO expires, authenticate from **Windows PowerShell** with `aws sso login --profile shn-testing`, then open the saved WinSCP connection. Confirm SSH host key with a separately trusted host fingerprint. The operator's screenshot shows successful SFTP-3 access to the remote per-instance secrets directory. **This is private SSH-over-SSM, not permanent VPC access, and does not open a public port.**

**Fallback:** Previous WSL `AWS-StartPortForwardingSession` to EC2 port `22`, local port `12022`; WinSCP site `127.0.0.1:12022` with **Proxy=None**. Do not confuse the port `12022` from the fallback with remote SSH port `22` in the automatic proxy site.

See [2026-12-18 WinSCP checkpoint](../docs/AWS_WINSCP_SSM_DIRECT_ACCESS_2026-12-18.md) for prerequisites, observed failures, verification boundary and audit/security caveats. This SFTP change does **not** remove the separate `18510` Streamlit SSM browser tunnel.

## Verified existing-instance SHN credential setup (2026-12-17)

The working deployed instance `nat-50c0d9e8` was created **without** `--shn-client-file`, but it already has an isolated persistent `state` bind mount. The operator therefore did **not** recreate, rebuild, or modify the container to install credentials.

1. Open local WSL SSM tunnel to the Medilacra EC2 SSH port using `AWS-StartPortForwardingSession`, remote port `22`, local port `12022`. Ubuntu 24.04 uses `ssh.socket` activation; `ssh.service inactive` is not a blocker if the socket is active and port 22 is listening.
2. Use WinSCP SFTP `ubuntu@127.0.0.1:12022` with the **operator's authorized private key**. The host ED25519 key fingerprint observed on 2026-12-17 was `SHA256:caHsOjZkVLqirtISJ10+XX0LT/KJiQICjskQgqHxFFA`; verify against a trusted host session before accepting.
3. Upload the existing privately issued `shn-client.json` from the operator's Windows/WSL file system to **EC2 host** `/srv/medilacra/workspaces/nat-50c0d9e8/state/secrets/shn-client.json`. Keep the directory mode `700` and set the file mode `600`. Do not copy actual contents to the Git repository, image, browser chat, or logs.
4. From a running Streamlit browser session, go to **Operational Reality → Authentication** and select **container path** `/workspace/state/secrets/shn-client.json`. This is a different path than the EC2 host path, thanks to the existing `state` bind mount.
5. First confirm the file has required `client_id` and `client_secret` keys, **then** separately acquire OAuth token. Two 2026-12-17 exported runs contain `auth.token.acquired` events; that is stronger evidence than merely seeing a file in the UI.

The path entered on the Authentication page lives in Streamlit **session state**, not in the container's startup environment. A new browser session can require entering the path again. For auto-defaulting on fresh startup, deploy an explicit read-only secret mount with `SHN_CLIENT_FILE` in a **reviewed** instance configuration; do not recreate the existing instance casually.

## One-time fix: make the existing server JSON the startup default (2026-12-18)

The deployment manager now **generates** `SHN_CLIENT_FILE: "/workspace/state/secrets/shn-client.json"` for an instance that uses its per-instance state mount, unless an explicit `--shn-client-file` read-only mount was configured (in which case the default remains `/run/secrets/shn-client.json`). **No secret is embedded** in the generated Compose or image: this is only the absolute container-side path. The unified Auth Workbench already honors `SHN_CLIENT_FILE` as its first-priority default. Local standalone runs still use their pre-existing local-file fallbacks when `SHN_CLIENT_FILE` isn't set.

**Existing running instance `nat-50c0d9e8` is NOT automatically updated** by changing the Git branch: it has a pre-existing generated `compose.yaml`. Apply the following **once**, during an acceptable brief Streamlit interruption, on Medilacra EC2 as the authorized non-root `ubuntu` Docker operator:

```bash
cd ~/medilacra_fhir_engine
# Update source if desired, but this does not rewrite generated Compose.
git pull --ff-only

COMPOSE=/srv/medilacra/workspaces/nat-50c0d9e8/compose.yaml
test -s /srv/medilacra/workspaces/nat-50c0d9e8/state/secrets/shn-client.json
cp -a "$COMPOSE" "$COMPOSE.bak.$(date -u +%Y%m%dT%H%M%SZ)"
nano "$COMPOSE"
```

Under the `medilacra:` service's existing `environment:` mapping, insert exactly **one** line alongside `MEDILACRA_DB_PATH` and `MEDILACRA_INSTANCE_ID`:

```yaml
      SHN_CLIENT_FILE: "/workspace/state/secrets/shn-client.json"
```

Then validate and apply the **configuration change** (without building an image or assigning a new user/port):

```bash
docker compose -p ml-nat-50c0d9e8 -f "$COMPOSE" config -q
python3 deploy/instance_manager.py start nat
python3 deploy/instance_manager.py status nat
curl -fsS http://127.0.0.1:18510/_stcore/health && echo
```

Compose will recreate the existing container if needed to apply the environment change, interrupting active Streamlit browser sessions but retaining the same instance identity and mounted files. Do **not** use `create nat`, `docker compose down -v`, or `docker volume prune`. Check the mounted file and configured **path only**, without printing credentials:

```bash
docker exec medilacra-nat-50c0d9e8 sh -c 'test -r "$SHN_CLIENT_FILE" && echo "SHN credential path readable"'
```

Reopen the browser through its existing SSM tunnel and navigate to **Operational Reality → Authentication** in a **new browser session**. It should initially display `/workspace/state/secrets/shn-client.json` with the valid-file status; independently test OAuth acquisition. If a previous Streamlit session selected another path, that session-state override can remain until the browser session is reset.

**Rollback:** stop and diagnose if the config validation or recreation fails. Restore the newest `compose.yaml.bak.*` *only after identifying the intended backup*, validate with `docker compose config -q`, then run the existing instance manager `start nat` again. This change is not yet evidenced as applied on EC2 merely by the source/CI commit.

## Credentials, logging and evidence boundaries

An optional `--shn-client-file /secure/path/shn-client.json` during `create` requires a preprovisioned, mode-600 host file. It is mounted read-only to `/run/secrets/shn-client.json` and that **path**, not the secret, is exported as `SHN_CLIENT_FILE`. Retrieval and rotation from `shn-testing/` Secrets Manager are **not implemented yet**.

Docker logs use rotation (10MB x 3), with JSON operational events from the launcher. CloudWatch shipping has **not** been configured. Keep SHN and Workbench run evidence in its native versioned format; never conflate HTTP transport success with a passing test assertion. S3 backup and ECR push/pull by digest are future AWS acceptance gates.

Inspect the central output folder:

```bash
python3 deploy/output_index.py nat
find /srv/medilacra/runs -maxdepth 3 -type f | sort
python3 -m unittest discover -s deploy/tests -v
```

## Real acceptance gates — updated 2026-12-17

1. **Partially PASS**: image built from a recorded host checkout SHA; six deployment wrapper tests passed; running private Streamlit health endpoint returned `ok`; human operator navigated the unified UI. Dependency freeze, image-digest pin and complete inside-container offline regression recheck are pending.
2. **PENDING**: two-container concurrent isolation, separate DuckDB writers, persistence across a container restart and same-instance multi-tab race testing.
3. **Partially PASS**: WinSCP/SFTP through SSM succeeded and operator transferred an SHN credential JSON with restrictive permissions; synthetic fixture exchange, different-user permissions and recovery tests remain pending.
4. **Partially PASS**: SHN OAuth and live CRD/DTR/PAS transport/execution are confirmed by exported ZIP evidence, with important overall FAIL outcomes for TP-01 (DTR relaunch HTTP 422) and TP-02 (CRD expectation mismatch). **Pending**: scoped ECR, Secrets Manager, CloudWatch, evidence S3 and private IRIS payer/provider FHIR connectivity. The IRIS hosts previously bound port `52773` to loopback.
5. **Partially PASS**: documented observed steps and reviewed artifact hashes in [2026-12-17 checkpoint](../docs/AWS_DEPLOYMENT_ACCEPTANCE_2026-12-17.md). A second-operator handoff remains pending.

**Deliberately deferred:** web self-provisioning, identity proxy, autoscaling, background cohort workers, continuous folder monitoring, all-version log migration, multi-tenant security certification and complete PIQITT/DiScO standalone process deployment.
