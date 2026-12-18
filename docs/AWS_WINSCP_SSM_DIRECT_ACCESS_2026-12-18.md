# Medilacra AWS — WinSCP SFTP through automatic SSM proxy

**Checkpoint:** 2026-12-18 (operator screenshots and PowerShell output)  
**Status:** **PASS — operator connected from Windows WinSCP to Medilacra EC2 using native Windows AWS CLI and the WinSCP Local proxy.** This is a file-access checkpoint; it does not change the existing browser/Streamlit tunnel or mean Medilacra is publicly exposed.

## Why this was built

The first Medilacra file-transfer workflow required opening a WSL terminal and keeping an SSM port forward (local `12022` → EC2 `22`) alive while separately connecting WinSCP to `127.0.0.1:12022`. SHN DevOps confirmed there is **no standing VPN or persistent VPC access by design**; per-session, IAM-authenticated SSM is the approved infrastructure access pattern. DevOps suggested an SSM-proxied SSH configuration for SFTP and a shell alias for Streamlit.

## Working configuration (Windows WinSCP)

Save a dedicated WinSCP site as **Medilacra AWS (SSM)** with:

| Parameter | Value |
| --- | --- |
| File protocol | `SFTP` |
| Host name | `i-09b7b758d9e24926f` (EC2 *instance ID*, **not** `127.0.0.1`) |
| Port number | `22` (remote SSH port, **not** old local tunnel port `12022`) |
| User name | `ubuntu` |
| Authentication | The **existing authorized Windows .ppk private key**, stored only on operator workstation |
| Advanced → Connection → Proxy → Proxy type | `Local` |
| Advanced → Connection → Proxy → DNS lookup at proxy end | `Yes` (operator-selected) |
| Local proxy command | As below |

```text
aws ssm start-session --target %host --document-name AWS-StartSSHSession --parameters "portNumber=%port" --profile shn-testing --region us-east-1
```

**The command is executed by Windows WinSCP**, not by an AWS CLI inside the remote EC2 shell. `%host` expands to the EC2 instance ID and `%port` to `22`; Windows AWS CLI, AWS SSO and the Session Manager plugin supply the approved private SSH transport. No manual WSL SSM SSH-forwarding window is required for this saved WinSCP connection. The WinSCP **site label** shown after connecting may still say `ubuntu@127.0.0.1` from the original saved configuration; the reviewed session editor showed the correct instance-ID/port/local-proxy settings. If unsure, verify from session configuration and WinSCP connection logs, **not** the tab label.

### Windows prerequisites — observed

PowerShell:

```powershell
aws --version
session-manager-plugin --version
aws configure list-profiles
aws sso login --profile shn-testing
aws sts get-caller-identity --profile shn-testing --region us-east-1
```

Operator confirmed Windows AWS CLI **2.44.3** and Session Manager plugin **1.2.936.0** were installed, and configured `shn-testing` via `aws configure sso --profile shn-testing`. SSO start URL `https://d-9067c37f4b.awsapps.com/start`, region `us-east-1`, AWS account `975254526458`, role `SHN-TestingOps-Access`. This is a **separate Windows SSO profile** from the working WSL profile. The initial PowerShell `aws` command was unrecognized before Windows CLI installation.

**Initial failure:** An attempted WinSCP proxy via `C:\Windows\System32\wsl.exe ... aws ssm start-session ...` yielded `Error 232: The pipe is being closed` / `Server unexpectedly closed network connection`, despite Windows being able to run `wsl.exe ... aws --version` and list the WSL profile. We did not establish the root cause of the binary-stream proxy failure; the operator instead installed and configured Windows-native AWS CLI + Session Manager plugin.

**Second failure:** The first Windows-native proxy attempt reported that the server unexpectedly closed the connection. Restarting WinSCP was suggested because it had been open during the CLI installation. Subsequently the operator showed a successful WinSCP directory listing. **The evidence establishes a successful working configuration after this sequence, not the specific cause of the initial native attempt's failure.**

### Verified outcome

The operator's final WinSCP screenshot showed a connected SFTP-3 session, with the local pane at the WSL workbench credential directory and the remote pane at:

```text
/srv/medilacra/workspaces/nat-50c0d9e8/state/secrets/
```

The server-side `shn-client.json` was present and displayed owner-only `rw-------` permissions. This checkpoint records the **filename and rights only**, not the JSON content. The screenshot verifies SFTP reachability and file listing. No new upload, download, secret rotation, or application-side OAuth test was performed as part of this specific WinSCP proxy checkpoint.

SSH host public-key fingerprint from the previously trusted EC2 shell:

```text
SHA256:caHsOjZkVLqirtISJ10+XX0LT/KJiQICjskQgqHxFFA
```

Compare the WinSCP host-key prompt to this value when configuring or changing the saved site; reverify from a trusted channel on host-key changes. Never commit the `.ppk`, SSH private key, SSO token cache, `shn-client.json` or live SHN response payloads.

## What this removes — and what remains

**Removed for routine WinSCP usage:** manual WSL login and a separately supervised `AWS-StartPortForwardingSession` for `12022→22`; the WinSCP Local proxy starts SSM automatically. Retain the older `127.0.0.1:12022` saved site as a fallback until the new method has been used repeatedly.

**Still required for Streamlit:** a separate SSM port-forwarding session `18510→18510` and browser at `http://localhost:18510`. SFTP automatic proxy does **not** expose Streamlit or make it persistent. SHN DevOps suggested a launcher/alias for the web application and SSO-based application ingress if additional users later need routine access. No standing VPN, third-party overlay network, new security-group ingress or app-facing SSO service has been installed.

**AWS audit boundary:** IAM/SSM session initiation can be logged, but SSH/SFTP stream contents are not captured as an SSM shell transcript. Do not claim payload-level auditing from the proxy alone.

## Next small increment

Add a Windows launcher for the existing single-user Streamlit SSM port forwarding, with conditional SSO authentication, stable `18510` target and optional health check/browser opening. Leave the backend, access policy, container and credential file unchanged. Larger multiuser app-level SSO needs DevOps design/approval.

Related: [operator cheat sheet](../deploy/CHEAT_SHEET.md), [deployment acceptance](AWS_DEPLOYMENT_ACCEPTANCE_2026-12-17.md), [operator UX proposal](AWS_OPERATOR_UX_SIMPLIFICATION_V0_2.md).
