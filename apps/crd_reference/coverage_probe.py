"""Read-only EPALAB search comparison for an existing qualification run."""

import argparse
import json
import os
import re
from pathlib import Path
from urllib.parse import urlencode

from .local import Endpoint, Evidence


def probe(ev, case):
    endpoint = Endpoint(ev, "epalab")
    patient = case["patient"].split("/")[1]
    policy = case["coverage"].split("/")[1]
    meta = endpoint("GET", "metadata")
    for kind in ("Coverage", "Patient"):
        names = sorted(
            p["name"]
            for rest in meta["rest"]
            if rest["mode"] == "server"
            for r in rest["resource"]
            if r["type"] == kind
            for p in r.get("searchParam", [])
        )
        print(kind, "advertised:", ", ".join(names) or "(none)")
    missing = "absent-" + ev.id
    tests = [
        ("original", "Coverage", {"patient": patient, "status": "active"}),
        ("patient", "Coverage", {"patient": patient}),
        ("missing", "Coverage", {"patient": missing}),
        ("cancelled", "Coverage", {"status": "cancelled"}),
        (
            "other-cancelled",
            "Coverage",
            {"patient": patient + "-other", "status": "cancelled"},
        ),
        ("beneficiary", "Coverage", {"beneficiary": patient}),
        ("policy-id", "Coverage", {"_id": policy}),
        ("patient-id", "Patient", {"_id": patient}),
        ("unknown", "Coverage", {"epalab-unknown-param": "control"}),
    ]
    for name, kind, params in tests:
        for method, strict in [("GET", False), ("GET", True), ("POST", True)]:
            key = f"{name}-{method}-{'strict' if strict else 'default'}"
            headers = {"Accept": "application/fhir+json"}
            if strict:
                headers["Prefer"] = "handling=strict"
            form = urlencode(params)
            path = kind + "?" + form if method == "GET" else kind + "/_search"
            if method == "POST":
                headers["Content-Type"] = "application/x-www-form-urlencoded"
            ev.guard(params)
            result = endpoint.client.request(
                method, path, headers=headers, body=form if method == "POST" else None
            )
            ev.event(
                "search",
                key=key,
                base=endpoint.base,
                method=method,
                path=path,
                params=params,
                strict=strict,
                status=result.status_code,
            )
            print(f"{key:30} HTTP {result.status_code}", end=" ")
            if result.status_code in (401, 403, None):
                raise SystemExit("Check local access before continuing.")
            try:
                data = result.json_body()
            except ValueError:
                data = None
            if not isinstance(data, dict) or data.get("resourceType") not in (
                "Bundle",
                "OperationOutcome",
            ):
                print("unexpected response")
                continue
            ev.save(key, data)
            entries = data.get("entry", [])
            outcomes = [data] + [e.get("resource", {}) for e in entries]
            issues = [
                i.get("code")
                for item in outcomes
                if item.get("resourceType") == "OperationOutcome"
                for i in item.get("issue", [])
            ]
            ids = [
                item.get("id", "")
                for item in outcomes
                if item.get("resourceType") == kind
            ]
            labels = {
                policy: "primary",
                policy + "-alt": "alt",
                policy + "-off": "off",
                policy + "-other": "other",
                patient: "patient",
                patient + "-other": "other-patient",
            }
            print(
                "total",
                data.get("total", "-"),
                "rows",
                [labels.get(i, "unexpected") for i in ids],
                "issues",
                issues,
            )
    ev.event("diagnostic.complete")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_id", type=str)
    args = parser.parse_args()
    if not re.fullmatch("[0-9a-f]{32}", args.run_id):
        parser.error("Expected qualification run ID")
    user, password = os.getenv("IRIS_FHIR_USER"), os.getenv("IRIS_FHIR_PASSWORD")
    if not user or not password or ":" in user:
        parser.error("Set IRIS_FHIR_USER and IRIS_FHIR_PASSWORD locally")
    root = Path.home() / "crd-p1-evidence"
    case = json.loads((root / args.run_id / "qualification.json").read_text())["case"]
    ev = Evidence(Path.home() / "crd-p1-diagnostics", user, password)
    print(ev.path)
    ev.event("diagnostic.start", source_run=args.run_id)
    probe(ev, case)


if __name__ == "__main__":
    main()
