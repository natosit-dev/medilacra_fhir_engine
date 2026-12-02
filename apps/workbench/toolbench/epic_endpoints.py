#!/usr/bin/env python3
"""Epic published Brands Bundle inventory; CLI and Streamlit share functions."""
import argparse
import csv
import json
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

SOURCE = "https://open.epic.com/Endpoints/Brands"
MAX_DIRECTORY_BYTES = 256 * 1024 * 1024


def extract(bundle):
    if bundle.get("resourceType") != "Bundle":
        raise ValueError("Expected a FHIR Bundle")
    entries = bundle.get("entry", [])
    endpoints = [e for e in entries if e.get("resource", {}).get("resourceType") == "Endpoint"]
    if not endpoints:
        raise ValueError("No Endpoint resources found")
    brands = defaultdict(set)
    for entry in entries:
        r = entry.get("resource", {})
        if r.get("resourceType") == "Organization" and r.get("name"):
            for ref in r.get("endpoint", []):
                if ref.get("reference"):
                    brands[ref["reference"]].add(r["name"])
    rows = []
    for entry in endpoints:
        r = entry["resource"]
        org = r.get("managingOrganization", {})
        names = set(brands.get("Endpoint/" + r.get("id", ""), []))
        names.update(brands.get(entry.get("fullUrl", ""), []))
        versions = [x.get("valueCode", "") for x in r.get("extension", [])
                    if x.get("url") == "http://hl7.org/fhir/StructureDefinition/endpoint-fhir-version"]
        rows.append({
            "endpoint_id": r.get("id", ""),
            "endpoint_name": r.get("name", ""),
            "brands": "; ".join(sorted(names)),
            "managing_organization": org.get("display", ""),
            "organization_id": org.get("identifier", {}).get("value", ""),
            "fhir_base_url": r.get("address", ""),
            "fhir_version": "; ".join(sorted(set(filter(None, versions)))),
            "published_status": r.get("status", ""),
        })
    return sorted(rows, key=lambda r: (r["fhir_base_url"], r["endpoint_id"]))


def inventory(out, input_path=None, progress=print):
    """Return raw JSON and CSV paths. Retain partial downloads on failure."""
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    raw_path = out / f"{stamp}-brands.json"
    partial = raw_path.with_suffix(".json.part")
    if input_path:
        raw = Path(input_path).read_bytes()
        if len(raw) > MAX_DIRECTORY_BYTES:
            raise ValueError("Directory exceeds size limit")
        partial.write_bytes(raw)
    else:
        request = Request(SOURCE, headers={"Accept": "application/fhir+json, application/json",
                                           "User-Agent": "epic-endpoint-inventory/0.3"})
        progress(f"GET {SOURCE}")
        received = 0
        start = last = time.monotonic()
        with urlopen(request, timeout=30) as response, partial.open("wb") as f:
            if response.geturl() != SOURCE:
                raise ValueError("Unexpected directory URL after redirect")
            total = response.headers.get("Content-Length")
            progress(f"HTTP {response.status}; size: {total or 'unknown'} bytes")
            while True:
                chunk = response.read1(64 * 1024)
                if not chunk:
                    break
                received += len(chunk)
                if received > MAX_DIRECTORY_BYTES:
                    raise ValueError("Directory exceeds size limit")
                f.write(chunk)
                now = time.monotonic()
                if now - last >= 2 or last == start:
                    f.flush()
                    progress(f"{received / 1048576:,.2f} MiB received; {now-start:.1f}s elapsed")
                    last = now
            if total is not None and received != int(total):
                raise OSError(f"Incomplete response: {received} of {total} bytes")
        progress(f"Download complete: {received:,} bytes")
    partial.replace(raw_path)
    progress(f"Parsing {raw_path.name}")
    rows = extract(json.loads(raw_path.read_bytes()))
    csv_path = out / f"{stamp}-endpoints.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    progress(f"Endpoint resources: {len(rows):,}")
    progress(f"Unique published URLs: {len({r['fhir_base_url'].rstrip('/') for r in rows if r['fhir_base_url']}):,}")
    return raw_path, csv_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--out", type=Path, default=Path("epic-endpoints"))
    args = parser.parse_args()
    raw, csv_path = inventory(args.out, args.input)
    print(f"Raw JSON: {raw}\nCSV: {csv_path}")
    print("Directory inventory only; reachability and Da Vinci capabilities not tested.")


if __name__ == "__main__":
    main()
