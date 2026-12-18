# Medilacra on AWS — operator workflow simplification v0.2

**Date:** 2026-12-17  
**Status:** Windows Streamlit one-click launcher **implemented on the feature branch** as of 2026-12-18; Windows CI syntax + offline status/close PASS. **Real AWS SSM/browser desktop acceptance remains pending.** The broader v0.2 workflow improvements below remain a roadmap. Existing hosted instance is functioning; no live host, Docker, SSH, or credential settings were modified by authoring this note.

## Purpose and design boundary

The initial Medilacra AWS installation works, but successful use took separate WSL SSO login, SSM remote shell, `sudo -iu ubuntu`, remote Docker commands, SSM port-forwarding terminal, WinSCP/SFTP forwarding, SSH key enrollment, manual placement of SHN OAuth JSON and manual per-browser-session selection of its container path. None of those setup operations should be repeated for routine use.

The **goal is one command to access a persistent single-user deployment**, with separate explicit commands for file transfer, health diagnosis, administration and evidence. Preserve the private network boundary, independent Medilacra source ownership, and original test-evidence formats. Never turn the user's laptop into required infrastructure for EC2 container uptime.

### Current working basis

- App host: `i-09b7b758d9e24926f` in `us-east-1`; WSL SSO profile `shn-testing`.
- Existing instance: `nat-50c0d9e8`, Docker container `medilacra-nat-50c0d9e8`, EC2 **loopback-only** port `18510` -> container `8501`.
- Existing Compose `restart: unless-stopped` policy means an already-running container does **not** normally need an EC2 login for every browser visit. If manually stopped, an authorized operator must explicitly start it.
- Existing code: `deploy/instance_manager.py` handles create/start/stop/restart/status/logs/list; `unified/shn_credentials.py` already prefers environment `SHN_CLIENT_FILE` and otherwise a per-session UI-selected path.
- Existing credential file is **already present privately** at EC2 `/srv/medilacra/workspaces/nat-50c0d9e8/state/secrets/shn-client.json`, visible in container `/workspace/state/secrets/shn-client.json`. Do **not** copy the JSON, the SSH private key, or evidence ZIPs into Git.
- Existing evidence root is under `/srv/medilacra/runs/`. Test exports are already possible; automated downloading is *not*.

## User-facing command contract

Implement a **small WSL-hosted command** `medilacra` (initially Bash or Python stdlib), with a tiny nonsecret config file owned by the operator. The CLI must never assume a profile exists on EC2; `aws` commands and SSM tunnel creation run on WSL.

| Command | Required behavior | Phase |
| --- | --- | --- |
| `medilacra open` | Check AWS SSO status; invoke interactive login only when expired; start foreground SSM port forward local `18510` -> target `18510`; wait for local `/_stcore/health`; open Windows browser; keep tunnel supervised; exit cleanly on Ctrl+C | **P0** |
| `medilacra files` | Start separate foreground SSM tunnel local `12022` -> EC2 `22`, with instructions to open an already-saved WinSCP session. Optionally launch WinSCP automatically if its Windows executable/session is configured | **P0** |
| `medilacra doctor` | Confirm local AWS CLI/profile/session-manager-plugin; STS/SSO; target instance ID; local port conflicts; ability to start SSM tunnel; and app health. Distinguish **bad SSO**, **wrong host**, **tunnel disconnected**, **Docker/app down**, and **missing client credentials** where each check is possible. No secret or token values. Do not pretend to inspect the remote Docker daemon without authenticated remote execution | **P0/P1** |
| `medilacra admin` | Open remote SSM shell to the **correct Medilacra ID**. Operator can then `sudo -iu ubuntu`, manage existing instance, inspect logs; no unreviewed Docker auto-start | **P0** |
| `medilacra evidence` | Later: list and retrieve sanitized/exported per-run archives using approved SSH/SFTP-over-SSM or a narrowly scoped S3 bucket, with manifest and SHA-256 verification. Do not scrape arbitrary log directories to the Windows desktop | **P1** |

### Explicit P0 behaviors

- One user-config file (no secrets) should hold `aws_profile=shn-testing`, `region=us-east-1`, `instance_id=i-09b7b758d9e24926f`, `app_port=18510`, `sftp_local_port=12022`, Windows browser action, optional WinSCP saved session ID.
- Run `aws sts get-caller-identity --profile shn-testing` or equivalent auth check first, discarding output. If it fails due to expired SSO, launch `aws sso login` in the WSL environment. Distinguish a missing profile/permissions from an expired session; don't get stuck in endless re-login loops.
- `open` must confirm target/region and prevent attaching to the payer EC2 `i-099f7164520dd8a1a` by accidental copy/paste.
- Keep SSM traffic **private**, no AWS SG ingress changes. Use `AWS-StartPortForwardingSession`; ensure local port isn't already owned by an unrelated process; check readiness before launching browser; report diagnostics when remote application is down.
- Prefer foreground tunnel lifecycle to an invisible background daemon. Output must say clearly that closing the terminal kills the tunnel **but not the EC2 Docker container**.
- Try to reuse an existing valid browser tunnel rather than launching another blindly. If interrupted or localhost is occupied, diagnose instead of reporting success.
- `admin` is separate and explicit: a routine website open should not invoke Docker or need root-equivalent SSH. Keep manual recovery through existing documented instance manager until approved remote-start automation is justified.
- Unit tests must mock AWS/SSM processes and browser launcher; test expired SSO, missing profile, port conflict, failed health check, tunnel exit, Ctrl+C cleanup and correct target ID. CI must not initiate real SSM sessions.

## One-time configuration change: credential defaults

The current working container has a persistent `/workspace/state/secrets/shn-client.json`. The user currently types this path into Streamlit **Authentication** on each new browser session. No new Medilacra authentication component is needed: `unified/shn_credentials.py` already supports environment `SHN_CLIENT_FILE`, so configure it once as:

```yaml
environment:
  SHN_CLIENT_FILE: "/workspace/state/secrets/shn-client.json"
```

**Implementation requirement:** add a reviewed `configure` command to `deploy/instance_manager.py` or a versioned Compose-generation option that updates the existing instance's configuration **without allocating a new identity/port or replacing the existing output/workspace directories**. Apply the changed environment through a controlled Compose container **recreation** (not a Docker image rebuild), with backup/config validation and rollback. Verify persisted files and UI/OAuth behavior afterward. This is a **non-secret path**, not the JSON value. For production-oriented security, prefer the manager's already supported **read-only host secret bind mount** over the current writable `state` directory; a separate Secrets Manager plan is P1 and requires scoped IAM/rotation validation.

Don't claim that the client JSON being discovered implies successful OAuth. The existing token acquisition remains an explicit functional check; secrets must never be printed.

## SFTP and evidence ergonomics

- Keep existing SSH public key authorization and verified host fingerprint; WinSCP already works with SFTP via private SSM tunnel, so save the WinSCP session once. No new file-sharing server, public port, or in-browser file manager.
- `files` should not force the user to repeat the SSH wizard or recreate the `.ppk` key.
- Keep the common host evidence root and immutable per-run identity. Later `evidence` should pull only requested exports and verify manifest/hash, not ingest whole secret-bearing working directories.
- Original ZIPs (including TP-01 DTR relaunch HTTP 422 and TP-02 `doc-needed` mismatch) remain private evidence. Do not silently change assertions to make the operator view green.

## Recommended build increments and stop lines

**P0 / Streamlit Windows candidate BUILT, live validation PENDING:** native Windows shortcut and PowerShell launcher are in [`deploy/windows/`](../deploy/windows/README.md). It uses the already-authorized Windows AWS CLI, SSM plugin and Windows SSO profile, manages a minimized SSM forwarding process, validates local health, and opens the browser. Windows CI parses the script and runs offline status/close without AWS. A real operator desktop smoke test is required before marking P0 accepted. The old WSL CLI proposal and `admin`/`files` commands can be deferred: WinSCP SFTP has separately succeeded using native Windows SSM proxy. **No new server-side service.**

**P0.5 / 1 configuration PR:** implement/update existing instance secret-path defaults through managed Compose config, with rollback and no source-code image rebuild. Prove new browser sessions find the file and OAuth still works. Do not overwrite existing SSH/JSON configuration or copy any actual credentials into Git.

**P1 only if needed:** add `doctor` with optional operator-authorized remote health, inspect/read-only evidence retrieval, host image-provenance pin, and optional S3/Secrets Manager access. Delay the multiuser web portal, background tunnels, job scheduler, autoscaling and general-purpose monitoring UI.

### Acceptance criteria

1. From a clean local WSL terminal, an operator types **`medilacra open`** and reaches `http://localhost:18510` without manually logging into the EC2 shell or starting Docker, as long as the container is running.
2. On expired SSO, the launcher initiates interactive SSO login in WSL and resumes automatically. On broken tunnel or stopped container, it reports which boundary failed and never says "app healthy" without a real response.
3. From a second local WSL terminal, **`medilacra files`** exposes the saved WinSCP connection securely with no SSH setup repeated.
4. Fresh Streamlit browser session defaults to the existing on-container SHN JSON path after the one-time Compose configuration change. Credential presence and OAuth success remain independently reported.
5. No new public ports, no Docker socket in app containers, no credentials in Git/logs, no lost run artifacts, no regenerated instance IDs, and no untested claims of multiuser isolation.

**Decision:** simplify **operator workflow first**; only add code where an identified repeat action still needs a human. The already-deployed single-instance app, AWS SSO/SSM identity boundary, persistent workspace, SHN test runner and evidence formats remain authoritative.
