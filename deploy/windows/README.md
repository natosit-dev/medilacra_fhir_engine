# Medilacra — one-click Windows Streamlit launcher

**Status (2026-12-18): DIRECT NATIVE WINDOWS AWS SSM FORWARDING + STREAMLIT HEALTH VERIFIED; FIRST SCRIPTED DESKTOP LAUNCH FAILED.** The initial launcher version created a Windows AWS process but **did not establish a listening port** on `127.0.0.1:18510`. Operator screenshots show TCP connect failure and an unhealthy state, not a working tunnel. The first launcher also hid AWS/SSM console error output. A diagnostic revision now exposes that console and rejects elevation. **Its actual Windows SSM forwarding behavior remains unverified.** No EC2 resources were altered.

This launcher uses your **native Windows AWS CLI**, Session Manager plugin, and Windows SSO profile `shn-testing` to open the existing private Medilacra Streamlit application at `http://127.0.0.1:18510`. It is designed to maintain an SSM tunnel in a separate Windows AWS console, rather than require manual WSL tunneling or logging into EC2. The diagnostic version keeps the AWS window visible until we verify the desktop behavior.

## Confirmed access path (2026-12-18) — preferred until launcher is approved

From **ordinary Windows PowerShell** (not WSL and not Administrator):

```powershell
aws ssm start-session --target i-09b7b758d9e24926f --document-name AWS-StartPortForwardingSession --parameters portNumber=18510,localPortNumber=18510 --profile shn-testing --region us-east-1
```

**Operator-confirmed output:** `Starting session with SessionId...`, `Port 18510 opened...`, `Waiting for connections...`. In another Windows PowerShell console, `curl.exe -fsS http://127.0.0.1:18510/_stcore/health` returned **`ok`**, and SSM logged `Connection accepted`. This proves Windows AWS CLI → SSM forwarding → healthy Streamlit, but **does not validate the unsigned custom launcher**.

For everyday convenience **without running downloaded scripts**, create a Windows Desktop shortcut **locally** using New → Shortcut, with this target:

```text
C:\Windows\System32\cmd.exe /k aws ssm start-session --target i-09b7b758d9e24926f --document-name AWS-StartPortForwardingSession --parameters portNumber=18510,localPortNumber=18510 --profile shn-testing --region us-east-1
```

Name it `Medilacra SSM`. The target uses built-in Windows cmd.exe to invoke the **exact proven native AWS command**. The console stays open for session duration and shows errors if the session drops. Add a normal browser bookmark to `http://127.0.0.1:18510` (optionally pin it to your bookmarks bar). Start the shortcut, wait until it reports the port opened, then open the bookmark. That is **two clicks without a bespoke unsigned launcher**, and no new AWS resources. If Windows endpoint protection blocks a locally created shortcut, follow organization guidance; do not bypass it using elevation.

Do not start two forwards to `18510` simultaneously. Closing the shortcut console ends the local tunnel, **not** the EC2 container. The original custom `.cmd`/PowerShell launcher remains experimental and must not be represented as accepted.

## First-time setup

1. Confirm Windows PowerShell runs `aws --version`, `session-manager-plugin --version`, and `aws sts get-caller-identity --profile shn-testing` (run `aws sso login --profile shn-testing` if necessary).
2. Put all launcher files into one folder on Windows (for example `C:\Users\Spooky\Tools\Medilacra`). Do not install the Windows launcher on EC2 or run it from WSL.
3. **First verify the native Windows AWS SSM command in ordinary PowerShell** (below); this isolates AWS/IAM/plugin errors before trying the launcher. The launcher itself is **unsigned**: if Windows Smart App Control blocks it, don't use Run as Administrator or disable security. An approved code-signed distribution is needed for an unattended Windows shortcut.
4. Once the direct command is proven and the launcher has been approved by endpoint security, run **`Open-Medilacra.cmd`** as an ordinary user. The diagnostic revision launches SSM in a **visible console** so errors can be read, polls port-listening and Streamlit health separately, and opens the browser only after health succeeds.
5. Later access: run the same approved launcher to reuse a verified managed tunnel. A process ID alone does **not** establish forwarding. An SSM error can leave a stale process/registry entry.
6. A desktop shortcut is a later acceptance step, after endpoint protection and actual AWS/SSM transport have been validated.

## Commands

| Windows command | Function |
| --- | --- |
| `Open-Medilacra.cmd` | Authenticate if necessary → open private tunnel → health-check → browser. |
| `Status-Medilacra.cmd` | Check managed tunnel process and Streamlit health (no AWS login). |
| `Close-Medilacra-Tunnel.cmd` | Close only the launcher-managed tunnel process tree, **not** EC2/Docker. |

PowerShell equivalent:

```powershell
.\Medilacra.ps1 open
.\Medilacra.ps1 status
.\Medilacra.ps1 close
```

## Operational boundaries

- AWS target: **Medilacra** `i-09b7b758d9e24926f`, not payer EC2 `i-099f7164520dd8a1a`.
- AWS profile: **Windows** `shn-testing`; region `us-east-1`. No dependency on WSL's AWS profile.
- Tunnel: AWS's `AWS-StartPortForwardingSession`, remote EC2 port `18510` → Windows `127.0.0.1:18510`. No public Streamlit listener, VPN, or new infrastructure.
- Uses the existing `medilacra-nat-50c0d9e8` container. It does **not** start/rebuild/recreate Docker. Docker has `restart: unless-stopped` in its Compose config; if the container has been explicitly stopped, handle recovery through the existing EC2 instance-manager CLI.
- Session state contains only a process ID, creation time and nonsecret target metadata under `%LOCALAPPDATA%\Medilacra\streamlit-ssm.json`. Never stores AWS tokens, SHN JSON, SSH keys, or log payloads.
- The diagnostic SSM session runs in a visible Windows AWS console. Keep it open while using the browser; minimize it when working. A successful `aws.exe` process start **does not** establish a forwarded TCP listener. The wrapper does **not** promise always-on reconnect.
- The launcher refuses an existing local port occupied by another/untracked process, and verifies process ID + process start time + command line before trying to reuse or close its own session.
- A local health response verifies Streamlit is responding, **not** an authenticated SHN test or complete application conformance.
- WinSCP SFTP has its own independently verified automatic `AWS-StartSSHSession` proxy; this launcher is **only for Streamlit**.
- The launcher is **unsigned**. Windows Smart App Control / enterprise application-control policies may block it. **Do not run as Administrator to bypass the block and do not disable security protections.** Obtain an approved signed distribution or use the direct, vendor-supplied AWS CLI command from ordinary PowerShell while the launcher is undergoing approval. The original `.cmd` wrapper included a process-scoped execution policy flag; it does not override Smart App Control or certify the script as trusted.

## Known-good diagnostic: run AWS directly on Windows first

In **ordinary, non-Administrator PowerShell**, after `aws sso login --profile shn-testing` as needed:

```powershell
aws ssm start-session --target i-09b7b758d9e24926f --document-name AWS-StartPortForwardingSession --parameters portNumber=18510,localPortNumber=18510 --profile shn-testing --region us-east-1
```

**Verified on the operator's Windows desktop 2026-12-18.** If it connects, leave it running and use another PowerShell window to check:

```powershell
Test-NetConnection 127.0.0.1 -Port 18510
curl.exe -fsS http://127.0.0.1:18510/_stcore/health
```

Expected when working: TCP connection succeeds and health returns `ok`. If the CLI reports `AccessDenied`, invalid `--parameters`, SSM failure, or any other error, preserve the **error text only**, not tokens. The earlier failed launcher **did not listen** on the local port. If AWS works directly but the launcher fails, the launcher is the defect; do not change the EC2 app or authorized SSH keys.

**Important:** The previous attempt ran the unsigned launcher as Administrator after Windows app protection blocked double-click execution. Elevation was not needed for the requested AWS operation and could select a different Windows user profile or SSO cache. The diagnostic revision explicitly rejects elevated `open`.

## Failure handling

- `aws.exe not found` / `session-manager-plugin.exe not found`: install native Windows tools and reopen PowerShell.
- SSO login failure: check `aws sso login --profile shn-testing` and the Windows profile permissions.
- Local port already used: close any old manual SSM forward first; the launcher will not hijack it.
- No health within 45 seconds: verify the correct EC2 target, AWS/SSM access, and from an authorized EC2 shell check `python3 deploy/instance_manager.py status nat` plus `curl -fsS http://127.0.0.1:18510/_stcore/health`.
- An SSM tunnel can fail even while Docker is healthy; a failing health check doesn't justify recreating the app.

**Validation still needed on Windows:** correct AWS CLI argument handling from `Start-Process`, minimized session lifetime, browser opening, restart/reuse, terminal cleanup and port conflict. Do not label this production-ready before a real desktop smoke test.
