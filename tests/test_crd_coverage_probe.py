import json
from urllib.parse import parse_qs, urlsplit

import requests

from apps.crd_reference.coverage_probe import probe
from apps.crd_reference.local import Evidence


def test_read_only_epalab_probe(tmp_path, monkeypatch, capsys):
    ev = Evidence(tmp_path, "example", "test-password-123")
    seen = []

    def send(session, method, url, **kwargs):
        assert not session.trust_env and not kwargs["allow_redirects"]
        assert url.startswith("http://127.0.0.1:52773/csp/healthshare/epalab/fhir/r4/")
        r = requests.Response()
        r.status_code = 200
        if url.endswith("/metadata"):
            assert method == "GET"
            data = {
                "rest": [
                    {
                        "mode": "server",
                        "resource": [
                            {"type": "Coverage", "searchParam": [{"name": "patient"}]}
                        ],
                    }
                ]
            }
        else:
            if method == "POST":
                assert url.endswith(("/Coverage/_search", "/Patient/_search"))
                assert (
                    kwargs["headers"]["Content-Type"]
                    == "application/x-www-form-urlencoded"
                )
                params = parse_qs(kwargs["data"])
            else:
                assert method == "GET"
                params = parse_qs(urlsplit(url).query)
            strict = kwargs["headers"].get("Prefer") == "handling=strict"
            seen.append((method, strict, params))
            data = {"resourceType": "Bundle", "total": 0}
            if strict and "epalab-unknown-param" in params:
                r.status_code = 400
                data = {
                    "resourceType": "OperationOutcome",
                    "issue": [{"code": "invalid"}],
                }
        r._content = json.dumps(data).encode()
        return r

    monkeypatch.setattr(requests.Session, "request", send)
    probe(ev, {"patient": "Patient/p1", "coverage": "Coverage/c1"})
    assert len(seen) == 27
    for i in range(0, len(seen), 3):
        q = seen[i][2]
        assert seen[i : i + 3] == [
            ("GET", False, q),
            ("GET", True, q),
            ("POST", True, q),
        ]
    assert seen[0][2] == {"patient": ["p1"], "status": ["active"]}
    assert "HTTP 400" in capsys.readouterr().out
    assert (ev.path / "unknown-POST-strict.json").exists()
    assert all(ev.basic not in f.read_text() for f in ev.path.iterdir())
