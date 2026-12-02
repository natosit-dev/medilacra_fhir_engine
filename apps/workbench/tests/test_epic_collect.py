"""Bulk collection tests: synthetic directory, mocked network, real local files."""
import json
from datetime import datetime, timedelta, timezone

import pytest

from toolbench import endpoint_analysis as analysis
from toolbench import epic_collect as bulk
from toolbench import epic_probe as probe

BASE = "https://example.org/fhir"


def make_directory(tmp_path):
    p = tmp_path / "directory.csv"
    p.write_text("endpoint_name,fhir_base_url\nExample," + BASE + "\n")
    return p


def fake_observation(base, kind, code=200):
    suffix = "/metadata" if kind == "metadata" else "/.well-known/smart-configuration"
    doc = ({"resourceType": "CapabilityStatement", "rest": []} if kind == "metadata"
           else {"authorization_endpoint": BASE + "/authorize", "token_endpoint": BASE + "/token"})
    raw = json.dumps(doc)
    return {"url": base + suffix, "requested_at": probe.utc(), "http_status": code,
            "outcome": ("capability_statement" if kind == "metadata" else "smart_configuration")
                       if code == 200 else "http_error",
            "document": doc, "raw_body": raw, "body_bytes": len(raw.encode()),
            "body_sha256": analysis.sha256(raw.encode())}


def test_offline_plan_and_complete(tmp_path):
    source = make_directory(tmp_path)
    root = tmp_path / "library"
    folder = bulk.plan(source, root)
    assert bulk.status(folder)["pending"] == 2
    calls = []
    def request(opener, base, kind, timeout):
        calls.append(kind)
        return fake_observation(base, kind)
    result = bulk.run(folder, request_fn=request, sleep=lambda _: None)
    assert calls == ["metadata", "smart"]
    assert result["recorded"] == result["successful"] == 2
    assert result["status"] == "complete"
    bulk.run(folder, request_fn=request, sleep=lambda _: None)
    assert calls == ["metadata", "smart"]
    reports, errors = analysis.load_reports(bulk.library_paths(root))
    assert not errors
    index, matching = analysis.index_reports(reports, analysis.sha256(source.read_bytes()))
    assert len(index[BASE]) == 1
    assert analysis.statistics(index)["requests"] == 2


def test_prior_evidence_reused(tmp_path):
    source = make_directory(tmp_path)
    root = tmp_path / "library"
    out = root / "observations"
    out.mkdir(parents=True)
    report = {"source_csv_sha256": analysis.sha256(source.read_bytes()), "status": "complete",
              "results": [{"fhir_base_url": BASE, "observations": {
                  "metadata": fake_observation(BASE, "metadata")}}]}
    probe.save(out / "existing-probe.json", report)
    folder = bulk.plan(source, root)
    assert bulk.status(folder)["reused"] == 1
    calls = []
    def request(opener, base, kind, timeout):
        calls.append(kind)
        return fake_observation(base, kind)
    assert bulk.run(folder, request_fn=request, sleep=lambda _: None)["recorded"] == 1
    assert calls == ["smart"]
    (out / "existing-probe.json").write_text("{}")
    with pytest.raises(ValueError, match="Reused evidence changed"):
        bulk.run(folder, request_fn=request, sleep=lambda _: None)


def test_interruption_never_repeats_uncertain_request(tmp_path):
    root = tmp_path / "library"
    source = make_directory(tmp_path)
    folder = bulk.plan(source, root)
    def interrupted(*args):
        raise KeyboardInterrupt()
    result = bulk.run(folder, request_fn=interrupted, sleep=lambda _: None)
    assert result["uncertain"] == 1
    assert result["pending"] == 1
    calls = []
    def request(opener, base, kind, timeout):
        calls.append(kind)
        return fake_observation(base, kind)
    result = bulk.run(folder, request_fn=request, sleep=lambda _: None)
    assert calls == ["smart"]
    assert result["status"] == "complete_with_uncertainty"
    assert result["uncertain"] == 1
    next_folder = bulk.plan(source, root)
    assert bulk.status(next_folder)["pending"] == 0
    assert bulk.status(next_folder)["uncertain"] == 1


def test_backpressure_persists_and_blocks_resume(tmp_path):
    folder = bulk.plan(make_directory(tmp_path), tmp_path / "library")
    calls = []
    def request(opener, base, kind, timeout):
        calls.append(kind)
        return {**fake_observation(base, kind, 429), "retry_after": "120"}
    result = bulk.run(folder, request_fn=request, sleep=lambda _: None)
    assert result["status"] == "paused_backpressure"
    assert result["recorded"] == result["unsuccessful"] == 1
    assert result["pending"] == 1
    with pytest.raises(RuntimeError, match="backpressure"):
        bulk.run(folder, request_fn=request, sleep=lambda _: None)
    # Simulate the manifest write being lost; checkpoint still enforces pause.
    manifest = bulk.read_manifest(folder)
    manifest.pop("resume_after")
    probe.save(folder / "manifest.json", manifest)
    with pytest.raises(RuntimeError, match="backpressure"):
        bulk.run(folder, request_fn=request, sleep=lambda _: None)
    assert calls == ["metadata"]


def test_modified_frozen_directory_refused(tmp_path):
    folder = bulk.plan(make_directory(tmp_path), tmp_path / "library")
    (folder / "directory.csv").write_text("changed")
    with pytest.raises(ValueError, match="hash mismatch"):
        bulk.run(folder, request_fn=lambda *_: pytest.fail("unexpected network"))
