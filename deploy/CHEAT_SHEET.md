# Medilacra AWS - Operator Cheat Sheet

**Working deployment:** EC2 `i-09b7b758d9e24926f` in `us-east-1`; instance `nat-50c0d9e8`, user `nat`, host port `18510`. Repository `~/medilacra_fhir_engine`, branch `feat/aws-instance-mvp-20261120`.

## Verified Windows Streamlit forwarding (2026-12-18)

**PASS:** ordinary Windows PowerShell using the native AWS CLI established SSM remote `18510` → local `18510`, and `curl.exe -fsS http://127.0.0.1:18510/_stcore/health` returned `ok`.

```powershell
aws ssm start-session --target i-09b7b758d9e24926f --document-name AWS-StartPortForwardingSession --parameters portNumber=18510,localPortNumber=18510 --profile shn-testing --region us-east-1
```

Leave the window open; browser `http://127.0.0.1:18510`. To eliminate manual typing, create a **local desktop shortcut** to `C:\Windows\System32\cmd.exe` with the full AWS command appended; see [Windows runbook](windows/README.md). A browser bookmark is convenient. No Administrator required.

**NOT ACCEPTED:** The custom unsigned `Open-Medilacra.cmd` launcher failed to create a local listener during initial desktop testing. Windows Smart App Control blocked direct execution; do not run it elevated or disable endpoint protection. The updated candidate source has only offline CI validation.

## Legacy Windows launcher (experimental, not accepted)

A native Windows launcher now lives in [`deploy/windows/`](windows/README.md), using the same Windows `shn-testing` SSO profile that successfully powers automatic WinSCP SFTP. It is **source-tested by Windows CI**, but is **not yet accepted on the operator's desktop**.

- Download/extract the launcher package, then double-click `Open-Medilacra.cmd`.
- The script checks SSO, starts the EC2 `18510→18510` SSM forward in a minimized console, waits for `/_stcore/health` and opens `http://127.0.0.1:18510`.
- `Status-Medilacra.cmd` checks the managed tunnel; `Close-Medilacra-Tunnel.cmd` closes **only** that tunnel, not the EC2 container.
- It refuses to take over an occupied local port that it did not create. Close any existing manual `18510` tunnel before the first test.
- If this desktop test fails, use the manual WSL procedure below as fallback. No Docker rebuild or access-policy change is required.

## Everyday reconnect

### 1. Local WSL terminal A - connect to EC2

```bash
aws sso login --profile shn-testing  # only if expired
aws ssm start-session --profile shn-testing --region us-east-1 \
  --target i-09b7b758d9e24926f
```

### 2. Remote EC2 shell - check or start the existing instance

```bash
sudo -iu ubuntu
cd ~/medilacra_fhir_engine
python3 deploy/instance_manager.py status nat
curl -fsS http://127.0.0.1:18510/_stcore/health
```

If **stopped**:

```bash
python3 deploy/instance_manager.py start nat
python3 deploy/instance_manager.py status nat
```

### 3. Local WSL terminal B - private app tunnel (leave running)

```bash
aws ssm start-session --profile shn-testing --region us-east-1 \
  --target i-09b7b758d9e24926f \
  --document-name AWS-StartPortForwardingSession \
  --parameters '{"portNumber":["18510"],"localPortNumber":["18510"]}'
```

### 4. Windows browser

Open **http://localhost:18510**.

## Diagnostics on EC2, as ubuntu

```bash
docker ps -a
python3 deploy/instance_manager.py status nat
python3 deploy/instance_manager.py logs nat
docker logs --tail 100 medilacra-nat-50c0d9e8
curl -i http://127.0.0.1:18510/_stcore/health
```

### Lifecycle and evidence

```bash
python3 deploy/instance_manager.py list
python3 deploy/instance_manager.py stop nat
python3 deploy/instance_manager.py start nat
python3 deploy/instance_manager.py restart nat
python3 deploy/output_index.py nat
find /srv/medilacra/runs -maxdepth 3 -type f | sort
```

- Output: `/srv/medilacra/runs/p18510_nat-50c0d9e8/`
- Workspace: `/srv/medilacra/workspaces/nat-50c0d9e8/`

## SHN credentials on the running instance (no rebuild)

**Working direct WinSCP connection (2026-12-18):** Save a Windows WinSCP site as `Medilacra AWS (SSM)`. No manually supervised local SSH tunnel is needed.

| WinSCP setting | Value |
| --- | --- |
| Protocol | `SFTP` |
| Host | `i-09b7b758d9e24926f` |
| Port | `22` (NOT `12022`) |
| User | `ubuntu` |
| SSH private key | Existing authorized Windows `.ppk`; never commit |
| Advanced → Connection → Proxy | `Local` |
| DNS lookup at proxy end | `Yes` |

Local proxy command:

```text
aws ssm start-session --target %host --document-name AWS-StartSSHSession --parameters "portNumber=%port" --profile shn-testing --region us-east-1
```

**Windows prerequisites:** Native Windows AWS CLI + Session Manager plugin, separately configured Windows `shn-testing` SSO profile. Authenticate from **Windows PowerShell** with `aws sso login --profile shn-testing` when expired. In WinSCP, click the saved site and Login; WinSCP starts the SSH-over-SSM transport. Confirm EC2 ED25519 host key against `SHA256:caHsOjZkVLqirtISJ10+XX0LT/KJiQICjskQgqHxFFA`.

**Fallback only:** Old WinSCP site `127.0.0.1:12022` with Proxy=None requires a separate **local WSL** `AWS-StartPortForwardingSession` tunnel `12022→22`. Do not use that local port for the new proxy.

The operator confirmed connected SFTP directory listing on 2026-12-18. Details and troubleshooting: [Windows WinSCP SSM checkpoint](../docs/AWS_WINSCP_SSM_DIRECT_ACCESS_2026-12-18.md).

The **SHN-issued secret JSON** lives on the EC2 host at:

```text
/srv/medilacra/workspaces/nat-50c0d9e8/state/secrets/shn-client.json
```

Server-side permissions: `state/secrets` mode `700` and `shn-client.json` mode `600`. **Do not paste or commit contents.**

**New deployment default (source updated 2026-12-18):** the instance manager generates `SHN_CLIENT_FILE=/workspace/state/secrets/shn-client.json` in Compose for instances using the state mount. The *already-running* `nat` container will keep the old default until its existing generated Compose file is edited and the container is safely recreated. One-time rollout: [deployment README](README.md#one-time-fix-make-the-existing-server-json-the-startup-default-2026-12-18).

For immediate use **before** applying that one-time change, in Streamlit → **Operational Reality → Authentication**, set **SHN client JSON file path** to the **container-side** path:

```text
/workspace/state/secrets/shn-client.json
```

Confirm file recognition, then **Acquire/Prepare Credentials**. Before the one-time Compose update, this selection is stored in per-browser-session state. After applying the default, new sessions should prefill the correct path. No need to rerun `create nat`. Successful OAuth is independent of JSON presence.

**Live evidence checkpoint:** Dec 17 TP-01 and TP-02 ZIPs contain OAuth token-acquired events, and test request/response archives passed manifest SHA-256 checks (20/20 and 12/12). **Both reference-suite test runs are overall FAIL**: TP-01 DTR relaunch HTTP 422; TP-02 CRD `doc-needed=admin` vs expected `no-doc`. See [full review](../docs/AWS_DEPLOYMENT_ACCEPTANCE_2026-12-17.md). Do not report them as test passes just because other steps returned HTTP 200.

## Recovery and guardrails

- SSM **broken pipe**: reconnect; container often keeps running independently. Check status before restarting.
- Terminal freezes: try **Ctrl+Q** (releases accidental Ctrl+S flow-control pause).
- Local WSL prompt is `spooky@` - launch AWS CLI and tunnels there; EC2 prompt is `ubuntu@ip-10-40-11-239` - manage Docker and test the local app there.
- Keep the tunnel open to use the website. Ctrl+C stops **the tunnel**, not the Docker container.
- **Do not** rerun `create nat`; it already exists. Rebuild/clone only for deployment changes, not daily operation.
- Docker permission denied? Confirm remote user with `whoami` and membership with `id -nG`; **do not run the instance manager via sudo**.
- `git pull` alone doesn't update an existing running container image.
- Port 18510 is private access, **not application-level authentication**. Do not publish it publicly.

Full deployment runbook: [deploy/README.md](README.md).
