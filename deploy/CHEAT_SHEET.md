# Medilacra AWS - Operator Cheat Sheet

**Working deployment:** EC2 `i-09b7b758d9e24926f` in `us-east-1`; instance `nat-50c0d9e8`, user `nat`, host port `18510`. Repository `~/medilacra_fhir_engine`, branch `feat/aws-instance-mvp-20261120`.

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
