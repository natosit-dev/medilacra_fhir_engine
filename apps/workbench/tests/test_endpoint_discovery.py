import csv
import hashlib
import json
from pathlib import Path

import pytest

from toolbench import epic_endpoints as directory, epic_probe as probe
from toolbench import endpoint_analysis as analysis

BASE = "https://example.org/fhir"


def test_directory_extract_and_cli_inventory(tmp_path):
    bundle = {"resourceType": "Bundle", "entry": [
        {"resource": {"resourceType": "Endpoint", "id": "a", "name": "Example",
                      "address": BASE, "status": "active"}},
        {"resource": {"resourceType": "Organization", "id": "b", "name": "Brand",
                      "endpoint": [{"reference": "Endpoint/a"}]}}]}
    source = tmp_path / "source.json"
    source.write_text(json.dumps(bundle))
    raw, inventory = directory.inventory(tmp_path / "out", source)
    assert raw.read_bytes() == source.read_bytes()
    rows = probe.read_rows(inventory)
    assert rows[0]["brands"] == "Brand"
    assert list(probe.group_rows(rows)) == [BASE]


def test_group_rows_and_url_policy():
    rows = [{"fhir_base_url": BASE}, {"fhir_base_url": "https://EXAMPLE.org/fhir/"},
            {"fhir_base_url": "http://example.org"}, {"fhir_base_url": BASE + "?token=abc"}]
    assert len(probe.group_rows(rows)[BASE]) == 2
    with pytest.raises(ValueError):
        probe.normalize("https://user:secret@example.org/fhir")
    with pytest.raises(ValueError):
        probe.normalize("https://example.org:8443/fhir")


def observation(kind="metadata", date="2026-12-01T12:00:00Z"):
    doc = ({"resourceType": "CapabilityStatement", "software": {"version": "May 2026"},
            "fhirVersion": "4.0.1", "rest": [{"mode": "server", "resource": [
                {"type": "Patient", "interaction": [{"code": "read"}]}]}]}
           if kind == "metadata" else
           {"authorization_endpoint": BASE + "/authorize", "token_endpoint": BASE + "/token"})
    raw = json.dumps(doc, ensure_ascii=False)
    return {"http_status": 200, "outcome": "capability_statement" if kind == "metadata" else "smart_configuration",
            "requested_at": date, "document": doc, "raw_body": raw, "body_bytes": len(raw.encode()),
            "body_sha256": hashlib.sha256(raw.encode()).hexdigest()}


def test_integrity_and_invalid_document():
    obs = observation()
    assert analysis.verify(obs) == "verified"
    assert analysis.valid_document(obs, "metadata") is not None
    obs["body_bytes"] = 1
    assert analysis.verify(obs) == "mismatch"
    assert analysis.valid_document(obs, "metadata") is None
    assert analysis.verify({}) == "not_verifiable"


def test_signature_and_compare():
    a = observation()["document"]
    b = json.loads(json.dumps(a))
    b["rest"][0]["security"] = {"cors": True}
    assert analysis.signature(a) == analysis.signature(b)
    b["rest"][0]["resource"][0]["interaction"].append({"code": "search-type"})
    assert analysis.compare(a, b)["changed"] == ["Patient"]
    assert analysis.signature(a) != analysis.signature(b)


def test_import_dedup_and_snapshot_provenance(tmp_path):
    def report(date, hash_value="correct"):
        return {"source_csv_sha256": hash_value, "started_at": date, "status": "complete",
                "results": [{"fhir_base_url": BASE, "observations": {
                    "metadata": observation(date=date), "smart": observation("smart", date)}}]}
    a = json.dumps(report("2026-12-01T12:00:00Z")).encode()
    b = json.dumps(report("2026-12-01T13:00:00Z")).encode()
    c = json.dumps(report("2026-12-01T14:00:00Z", "other")).encode()
    p = analysis.import_bytes(a, tmp_path, "-probe.json")
    assert p == analysis.import_bytes(a, tmp_path, "-probe.json")
    (tmp_path / "duplicate-probe.json").write_bytes(a)
    analysis.import_bytes(b, tmp_path, "-probe.json")
    analysis.import_bytes(c, tmp_path, "-probe.json")
    reports, errors = analysis.load_reports(tmp_path.glob("*.json"))
    assert not errors
    assert len(reports) == 3
    index, matching = analysis.index_reports(reports, "correct")
    assert len(matching) == 2
    assert analysis.statistics(index) == {"observation_sets": 2, "requests": 4, "http_200": 4, "verified": 4}
    assert analysis.latest(index[BASE], "metadata")["requested_at"] == "2026-12-01T13:00:00Z"
    row = analysis.inventory_rows({BASE: [{"endpoint_name": "Example"}]}, index)[0]
    assert row["observation_sets"] == 2
    assert row["release"] == "May 2026"


def test_collection_stops_on_backpressure_and_saves(tmp_path, monkeypatch):
    path = tmp_path / "source.csv"
    path.write_text("fhir_base_url\n" + BASE + "\n")
    calls = []
    def fake_probe(opener, base, kind, timeout):
        calls.append((base, kind))
        return {"http_status": 429, "outcome": "http_error", "elapsed_seconds": 0.1}
    monkeypatch.setattr(probe, "probe", fake_probe)
    monkeypatch.setattr(probe.time, "sleep", lambda seconds: None)
    result = probe.collect(path, tmp_path / "out", [BASE], progress=lambda s: None)
    report = analysis.load_report(result.read_bytes())
    assert report["status"] == "stopped_service_backpressure"
    assert calls == [(BASE, "metadata")]
    assert report["source_csv_sha256"] == analysis.sha256(path.read_bytes())


def test_collection_rejects_non_directory_selection(tmp_path):
    path = tmp_path / "source.csv"
    path.write_text("fhir_base_url\n" + BASE + "\n")
    with pytest.raises(ValueError):
        probe.collect(path, tmp_path, ["https://other.example/fhir"])


def test_public_dns_rejects_private(monkeypatch):
    monkeypatch.setattr(probe.socket, "getaddrinfo",
                        lambda *a, **kw: [(None, None, None, None, ("127.0.0.1", 443))])
    with pytest.raises(ValueError):
        probe.public_dns(BASE)


def test_export_timestamp():
    from datetime import datetime, timezone

    now = datetime(2026, 12, 1, 23, 58, 14, 881027, tzinfo=timezone.utc)
    payload = {"started_at": "original observation time", "counts": {"requests": 2}}
    name, raw = analysis.export_json(payload, "endpoint-analysis", now=now)
    assert name == "20261201T235814881027Z-endpoint-analysis.json"
    assert json.loads(raw) == {**payload, "generated_at": now.isoformat()}
    assert "generated_at" not in payload
    observation_name, _ = analysis.export_json(payload, "endpoint-observation", now=now)
    assert observation_name == "20261201T235814881027Z-endpoint-observation.json"
