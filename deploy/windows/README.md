# Medilacra — one-click Windows Streamlit launcher

**Status: implementation candidate — Windows end-to-end launch has not yet been tested on the operator's desktop.** It does not alter any EC2 resources.

This launcher uses your **native Windows AWS CLI**, Session Manager plugin, and Windows SSO profile `shn-testing` to open the existing private Medilacra Streamlit application at `http://127.0.0.1:18510`. It maintains an SSM tunnel in a minimized Windows console instead of requiring you to copy AWS commands into WSL or log into EC2.

## First-time setup

1. Confirm Windows PowerShell runs `aws --version`, `session-manager-plugin --version`, and `aws sts get-caller-identity --profile shn-testing` (run `aws sso login --profile shn-testing` if necessary).
2. Put all launcher files into one folder on Windows (for example `C:\Users\Spooky\Tools\Medilacra`). Do not install the Windows launcher on EC2 or run it from WSL.
3. Double-click **`Open-Medilacra.cmd`**. It checks SSO, launches the SSM forward in its own minimized console, polls the Streamlit health endpoint for up to 45 seconds, and opens the browser on success.
4. Future access: double-click the same file. It recognizes an existing managed tunnel, rather than opening another.
5. Make a Windows desktop shortcut to `Open-Medilacra.cmd` if convenient.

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
- The managed SSM session is attached to a minimized console. If Windows/SSM terminates it (including session timeout), relaunch the shortcut. The wrapper does **not** promise an always-on reconnect service.
- The launcher refuses an existing local port occupied by another/untracked process, and verifies process ID + process start time + command line before trying to reuse or close its own session.
- A local health response verifies Streamlit is responding, **not** an authenticated SHN test or complete application conformance.
- WinSCP SFTP has its own independently verified automatic `AWS-StartSSHSession` proxy; this launcher is **only for Streamlit**.
- Running unsigned local PowerShell scripts is allowed through the `.cmd` wrapper's **process-only** execution policy setting. Review the script before running; do not enable a persistent global execution policy bypass.

## Failure handling

- `aws.exe not found` / `session-manager-plugin.exe not found`: install native Windows tools and reopen PowerShell.
- SSO login failure: check `aws sso login --profile shn-testing` and the Windows profile permissions.
- Local port already used: close any old manual SSM forward first; the launcher will not hijack it.
- No health within 45 seconds: verify the correct EC2 target, AWS/SSM access, and from an authorized EC2 shell check `python3 deploy/instance_manager.py status nat` plus `curl -fsS http://127.0.0.1:18510/_stcore/health`.
- An SSM tunnel can fail even while Docker is healthy; a failing health check doesn't justify recreating the app.

**Validation still needed on Windows:** correct AWS CLI argument handling from `Start-Process`, minimized session lifetime, browser opening, restart/reuse, terminal cleanup and port conflict. Do not label this production-ready before a real desktop smoke test.
