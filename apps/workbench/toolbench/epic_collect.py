"""Resumable, local-only collection of published FHIR discovery documents.

Plan is offline. Run/resume requires explicit authorization. Each request has
an atomic evidence checkpoint. An interrupted in-flight request is uncertain,
not automatically retried. No Streamlit dependency.
"""
import argparse
import json
import os
import ssl
import time
from contextlib import contextmanager
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.request import HTTPSHandler, ProxyHandler, build_opener

from . import epic_probe as probe
from . import endpoint_analysis as analysis

KINDS = ("metadata", "smart")
DELAY = 2
TIMEOUT = 15
VERSION = "0.1"


@contextmanager
def collector_lock(root):
    """One bulk collector per local library; OS releases lock on exit/crash."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    with (root / ".collector.lock").open("a+b") as f:
        f.seek(0)
        if not f.read(1):
            f.write(b"0")
            f.flush()
        f.seek(0)
        if os.name == "nt":
            import msvcrt
            try:
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as exc:
                raise RuntimeError("Another collector is active") from exc
            try:
                yield
            finally:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            try:
                fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise RuntimeError("Another collector is active") from exc
            try:
                yield
            finally:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)


def read_manifest(folder):
    return json.loads((Path(folder) / "manifest.json").read_text(encoding="utf-8"))


def observation_path(folder, task):
    return Path(folder) / "observations" / (task["id"] + "-probe.json")


def library_paths(root):
    root = Path(root)
    return sorted(root.glob("observations/*-probe.json")) + sorted(
        root.glob("collections/*/observations/*-probe.json"))


def prior_requests(reports, directory_hash):
    """Reuse recorded terminal attempts, not only successful documents."""
    prior = {}
    for path, report in reports:
        if report.get("source_csv_sha256") != directory_hash:
            continue
        digest = analysis.sha256(path.read_bytes())
        if report.get("status") == "in_flight":
            planned = report.get("planned_request") or {}
            if planned.get("base") and planned.get("kind") in KINDS:
                prior.setdefault((planned["base"], planned["kind"]),
                                 {"file": str(path.resolve()), "file_sha256": digest,
                                  "outcome": "uncertain"})
            continue
        for entry in report["results"]:
            base = probe.normalize(entry["fhir_base_url"])
            for kind, obs in entry["observations"].items():
                suffix = "/metadata" if kind == "metadata" else "/.well-known/smart-configuration"
                if (obs.get("outcome") not in (None, "not_completed", "uncertain")
                        and obs.get("url") == base + suffix):
                    prior[(base, kind)] = {"file": str(path.resolve()), "file_sha256": digest,
                                           "requested_at": obs.get("requested_at"), "http_status": obs.get("http_status"),
                                           "outcome": obs.get("outcome")}
    return prior


def plan(csv_path, root=analysis.DATA_ROOT, progress=print):
    """Freeze directory and task list; no network access."""
    root = Path(root).resolve()
    csv_path = Path(csv_path).resolve()
    raw = csv_path.read_bytes()
    digest = analysis.sha256(raw)
    # Avoid accidentally starting a duplicate campaign instead of resuming.
    for existing in (root / "collections").glob("*/manifest.json"):
        previous = read_manifest(existing.parent)
        if (previous["source_csv_sha256"] == digest
                and previous["status"] not in ("complete", "complete_with_uncertainty")):
            raise ValueError("Resume existing collection instead: " + str(existing.parent))
    # Parse the exact saved bytes, not a potentially changing source.
    collection_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + "-collection"
    folder = root / "collections" / collection_id
    folder.mkdir(parents=True, exist_ok=False)
    snapshot = folder / "directory.csv"
    snapshot.write_bytes(raw)
    groups = probe.group_rows(probe.read_rows(snapshot))
    if not groups:
        raise ValueError("No eligible HTTPS URLs in directory")
    reports, errors = analysis.load_reports(library_paths(root))
    if errors:
        raise ValueError("Cannot safely reuse existing evidence: " + "; ".join(errors[:5]))
    prior = prior_requests(reports, digest)
    pauses = [r["resume_after"] for _, r in reports
              if r.get("source_csv_sha256") == digest and r.get("resume_after")]
    tasks = []
    for base in groups:
        for kind in KINDS:
            key = analysis.sha256((base + "\n" + kind).encode())
            task = {"id": key, "base": base, "kind": kind}
            if (base, kind) in prior:
                task["reused"] = prior[(base, kind)]
            tasks.append(task)
    manifest = {"version": VERSION, "collection_id": collection_id,
                "created_at": probe.utc(), "source_csv": str(csv_path),
                "source_csv_sha256": digest, "directory_records": len(probe.read_rows(snapshot)),
                "endpoint_count": len(groups), "status": "planned", "tasks": tasks,
                "settings": {"methods": ["GET"], "delay_seconds": DELAY, "socket_timeout_seconds": TIMEOUT,
                             "body_limit_bytes": probe.MAX_BYTES, "tls_verification": True,
                             "redirects": False, "retries": False},
                "scope": "Published public discovery only; no clinical access or conformance claim"}
    if pauses:
        resume_after = max(map(datetime.fromisoformat, pauses))
        if resume_after > datetime.now(timezone.utc):
            manifest["resume_after"] = resume_after.isoformat()
    (folder / "observations").mkdir()
    probe.save(folder / "manifest.json", manifest)
    progress(f"Collection: {folder}")
    progress(json.dumps(status(folder, manifest), indent=2))
    return folder


def task_state(folder, task):
    if "reused" in task:
        return "uncertain" if task["reused"].get("outcome") == "uncertain" else "reused"
    path = observation_path(folder, task)
    if not path.exists():
        return "pending"
    report = analysis.load_report(path.read_bytes())
    if report.get("task_id") != task["id"]:
        raise ValueError(f"Checkpoint task ID mismatch: {path}")
    if report.get("status") == "in_flight":
        return "uncertain"
    if report.get("status") != "complete":
        raise ValueError(f"Invalid checkpoint status: {path}")
    if len(report["results"]) != 1:
        raise ValueError(f"Invalid checkpoint entry: {path}")
    result = report["results"][0]
    if result["fhir_base_url"] != task["base"] or set(result["observations"]) != {task["kind"]}:
        raise ValueError(f"Checkpoint does not match planned request: {path}")
    return "recorded"


def status(folder, manifest=None):
    manifest = manifest or read_manifest(folder)
    counts = {k: 0 for k in ("pending", "recorded", "reused", "uncertain", "successful", "unsuccessful")}
    for task in manifest["tasks"]:
        state = task_state(folder, task)
        counts[state] += 1
        if state == "recorded":
            report = analysis.load_report(observation_path(folder, task).read_bytes())
            obs = report["results"][0]["observations"][task["kind"]]
            good = analysis.valid_document(obs, task["kind"]) is not None
            counts["successful" if good else "unsuccessful"] += 1
    return {"collection_id": manifest["collection_id"], "status": manifest["status"],
            "total_requests": len(manifest["tasks"]), **counts,
            "resume_after": manifest.get("resume_after")}


def retry_after(value):
    now = datetime.now(timezone.utc)
    try:
        seconds = max(0, int(value))
        target = now + timedelta(seconds=seconds)
    except (ValueError, TypeError, OverflowError):
        try:
            target = parsedate_to_datetime(value).astimezone(timezone.utc)
        except (ValueError, TypeError, AttributeError, OverflowError):
            target = now + timedelta(seconds=60)
    return max(target, now + timedelta(seconds=60)).isoformat()


def run(folder, progress=print, request_fn=None, sleep=time.sleep):
    folder = Path(folder).resolve()
    root = folder.parents[1]
    with collector_lock(root):
        manifest = read_manifest(folder)
        snapshot = folder / "directory.csv"
        if analysis.sha256(snapshot.read_bytes()) != manifest["source_csv_sha256"]:
            raise ValueError("Frozen directory hash mismatch")
        groups = probe.group_rows(probe.read_rows(snapshot))
        if [(t["base"], t["kind"]) for t in manifest["tasks"]] != [
                (base, kind) for base in groups for kind in KINDS]:
            raise ValueError("Manifest tasks do not match frozen directory")
        for task in manifest["tasks"]:
            if task["id"] != analysis.sha256((task["base"] + "\n" + task["kind"]).encode()):
                raise ValueError("Manifest task identity mismatch")
        # A checkpoint can survive a crash before the manifest is updated.
        pauses = [manifest["resume_after"]] if manifest.get("resume_after") else []
        for path in (folder / "observations").glob("*-probe.json"):
            recorded = analysis.load_report(path.read_bytes())
            if recorded.get("resume_after"):
                pauses.append(recorded["resume_after"])
        if pauses and datetime.now(timezone.utc) < max(map(datetime.fromisoformat, pauses)):
            raise RuntimeError("Service backpressure: do not resume before " + max(map(datetime.fromisoformat, pauses)).isoformat())
        # Reuse is tied to immutable source evidence. Do not silently re-probe if missing.
        checked = {}
        for task in manifest["tasks"]:
            if "reused" in task:
                ref = task["reused"]
                path = Path(ref["file"])
                if path not in checked:
                    checked[path] = analysis.sha256(path.read_bytes())
                if checked[path] != ref["file_sha256"]:
                    raise ValueError("Reused evidence changed: " + str(path))
        pending = [t for t in manifest["tasks"] if task_state(folder, t) == "pending"]
        opener = build_opener(ProxyHandler({}), HTTPSHandler(context=ssl.create_default_context()), probe.NoRedirect())
        request_fn = request_fn or probe.probe
        manifest["status"] = "running"
        manifest["last_started_at"] = probe.utc()
        manifest.pop("resume_after", None)
        probe.save(folder / "manifest.json", manifest)
        try:
            if pending:
                sleep(DELAY)
            for i, task in enumerate(pending, 1):
                base, kind = task["base"], task["kind"]
                path = observation_path(folder, task)
                report = {"script_version": probe.VERSION, "collection_id": manifest["collection_id"],
                          "task_id": task["id"], "started_at": probe.utc(),
                          "source_csv": str(snapshot), "source_csv_sha256": manifest["source_csv_sha256"],
                          "settings": manifest["settings"], "scope": manifest["scope"],
                          "selected_count": 1, "status": "in_flight", "results": [],
                          "planned_request": {"base": base, "kind": kind}}
                # Persist intent BEFORE any network operation. Never retry uncertain intent.
                probe.save(path, report)
                progress(f"[{i}/{len(pending)} pending] {kind} {base}")
                obs = request_fn(opener, base, kind, TIMEOUT)
                report["results"] = [{"fhir_base_url": base, "directory_rows": groups[base],
                                      "observations": {kind: obs}}]
                report["status"] = "complete"
                report["finished_at"] = probe.utc()
                if obs.get("http_status") in (429, 503):
                    report["resume_after"] = retry_after(obs.get("retry_after"))
                probe.save(path, report)
                progress(f"  HTTP {obs.get('http_status')} • {obs.get('outcome')}")
                if report.get("resume_after"):
                    manifest["status"] = "paused_backpressure"
                    manifest["resume_after"] = report["resume_after"]
                    progress("Paused until at least " + manifest["resume_after"])
                    break
                sleep(DELAY)
            else:
                uncertain = any(task_state(folder, t) == "uncertain" for t in manifest["tasks"])
                manifest["status"] = "complete_with_uncertainty" if uncertain else "complete"
        except KeyboardInterrupt:
            manifest["status"] = "interrupted"
            progress("Interrupted; recorded requests preserved. In-flight requests are not retried.")
        except BaseException:
            manifest["status"] = "interrupted"
            raise
        finally:
            manifest["updated_at"] = probe.utc()
            probe.save(folder / "manifest.json", manifest)
        return status(folder, manifest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=analysis.DATA_ROOT)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("plan", help="Freeze directory and reuse prior observations; offline")
    p.add_argument("csv", type=Path)
    p = sub.add_parser("run", help="Run or resume a collection")
    p.add_argument("collection", type=Path)
    p.add_argument("--confirm-public-discovery", action="store_true",
                   help="Confirm applicable terms and permission for selected directory")
    p = sub.add_parser("status", help="Inspect collection offline")
    p.add_argument("collection", type=Path)
    args = parser.parse_args()
    if args.command == "plan":
        with collector_lock(args.root):
            plan(args.csv, args.root)
    elif args.command == "run":
        if not args.confirm_public_discovery:
            parser.error("Explicit --confirm-public-discovery required")
        print(json.dumps(run(args.collection), indent=2))
    else:
        print(json.dumps(status(args.collection), indent=2))


if __name__ == "__main__":
    main()
