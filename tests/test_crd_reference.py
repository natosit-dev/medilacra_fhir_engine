"""No external services. Synthetic responses are test doubles, never payer evidence."""

import json
from copy import deepcopy
from datetime import date
from urllib.parse import parse_qs, urlsplit

import pytest
import requests

from apps.crd_reference.local import PAYER, Endpoint, Evidence
from apps.crd_reference.run import controls, query_set, run
from connectathon.crd_bed import (
    INFO,
    TEMPLATES,
    Stop,
    apply_annotation,
    plan,
    ref,
    scenario,
    selected,
)

DAY = date(2026, 12, 28)
DISC = {
    "services": [{"id": "order-sign-crd", "hook": "order-sign", "prefetch": TEMPLATES}]
}
PASSWORD = "p1-test-private-password"


def response(order, label):
    updated = deepcopy(order)
    parts = [
        {"url": "coverage", "valueReference": order["insurance"][0]},
        {"url": "covered", "valueCode": "covered"},
        {"url": "date", "valueDate": DAY.isoformat()},
        {"url": "coverage-assertion-id", "valueString": "hosp-beds-repeated"},
    ]
    if label == "A":
        parts.append({"url": "doc-needed", "valueCode": "admin"})
        for suffix in ("", "FaceToFace"):
            parts.append(
                {
                    "url": "questionnaire",
                    "valueCanonical": "http://localhost:8080/fhir/Questionnaire/HospitalBedsAndAccessories"
                    + suffix,
                }
            )
    updated.setdefault("extension", []).append({"url": INFO, "extension": parts})
    return {
        "cards": [
            {
                "summary": "Documentation required"
                if label == "A"
                else "Covered - no additional requirements"
            }
        ],
        "systemActions": [{"type": "update", "resource": updated}],
    }


def test_source():
    a, b = [scenario(k, "same", DAY) for k in "AB"]
    assert (a["age"], b["age"]) == (66, 76)
    b["resources"][0]["birthDate"] = a["birthDate"]
    assert a["resources"] == b["resources"]
    assert "ServiceRequest" not in json.dumps(a)
    assert a["order"] == ref(a["resources"][-1])
    with pytest.raises(Stop):
        scenario("A", "same", date(2032, 1, 1))


def test_discovery():
    ctx, queries = query_set(DISC, scenario("A", "test", DAY)["resources"])
    assert len(queries) == 8 and queries["practitioner"] == ctx["userId"]
    for edit in ("missing", "ambiguous", "unsafe"):
        d = deepcopy(DISC)
        if edit == "missing":
            del d["services"][0]["prefetch"]["coverage"]
        if edit == "ambiguous":
            d["services"] *= 2
        if edit == "unsafe":
            d["services"][0]["prefetch"]["patient"] = "https://example.invalid"
        with pytest.raises(Stop):
            plan(d, ctx)
    del ctx["encounterId"]
    with pytest.raises(Stop):
        plan(DISC, ctx)


def test_policy_selection():
    rows = scenario("A", "test", DAY)["resources"]
    org, policy, order = rows[4:]
    alt = controls(rows)[3]
    for candidates in [[alt, policy], [policy, alt]]:
        result = selected({"entry": [{"resource": c} for c in candidates]}, order, org)
        assert result["entry"] == [{"resource": policy}]
    for candidates in [
        [alt],
        [policy, policy],
        [dict(policy, status="cancelled")],
        [dict(policy, beneficiary={})],
    ]:
        with pytest.raises(Stop):
            selected({"entry": [{"resource": c} for c in candidates]}, order, org)


@pytest.mark.parametrize(
    "mutation",
    [
        "id",
        "code",
        "subject",
        "coverage",
        "double",
        "pa",
        "questionnaire",
        "meta",
        "other",
    ],
)
def test_reject_updates(mutation):
    order = scenario("A", "test", DAY)["resources"][-1]
    original = deepcopy(order)
    result = response(order, "A")
    update = result["systemActions"][0]["resource"]
    fields = update["extension"][0]["extension"]
    if mutation == "double":
        result["systemActions"] *= 2
    elif mutation == "coverage":
        fields[0]["valueReference"] = {"reference": "Coverage/other"}
    elif mutation == "pa":
        fields.append({"url": "pa-needed", "valueCode": "auth-needed"})
    elif mutation == "questionnaire":
        fields.pop()
    elif mutation == "other":
        update["extension"].append({"url": "other"})
    else:
        update[mutation] = "wrong"
    with pytest.raises(Stop):
        apply_annotation(order, result, "A")
    assert order == original


def http(status, payload):
    r = requests.Response()
    r.status_code = status
    r._content = json.dumps(payload).encode()
    return r


@pytest.mark.parametrize("mode", ["redirect", "exception", "echo", "sensitive"])
def test_boundary(monkeypatch, tmp_path, mode):
    ev = Evidence(tmp_path, "test", PASSWORD)
    client = Endpoint(ev, "lab")
    calls = []

    def send(session, method, url, **kw):
        calls.append(url)
        assert not session.trust_env and not kw["allow_redirects"]
        if mode == "exception":
            raise requests.ConnectionError("unsafe " + PASSWORD)
        if mode == "redirect":
            r = http(302, {})
            r.headers["Location"] = "http://elsewhere.invalid/" + PASSWORD
            return r
        return http(
            200,
            {"name": PASSWORD} if mode == "echo" else {"access_token": "other-token"},
        )

    monkeypatch.setattr(requests.Session, "request", send)
    for path in (
        "https://example.invalid",
        "//other",
        "../metadata",
        "Patient?token=private",
        "%2e%2e/x",
    ):
        with pytest.raises(Stop):
            client("GET", path)
    with pytest.raises(Stop):
        client("GET", "metadata")
    assert len(calls) == 1
    logs = "".join(f.read_text() for f in ev.path.iterdir())
    for token in (PASSWORD, ev.basic, "other-token", "elsewhere.invalid"):
        assert token not in logs


@pytest.mark.parametrize(
    "fault",
    ["none", "ignored-filter", "wrong-patient", "paged", "stale", "lost", "wrong-card"],
)
def test_pair(monkeypatch, tmp_path, fault):
    ev = Evidence(tmp_path, "test", PASSWORD)
    store = {}
    sent = []
    writes = []

    def send(session, method, url, **kw):
        assert kw["allow_redirects"] is False and not session.trust_env
        headers = kw["headers"]
        body = json.loads(kw.get("data", "null"))
        if url.startswith(PAYER):
            assert "Authorization" not in headers
            if url.endswith("cds-services"):
                return http(200, DISC)
            if method == "POST":
                sent.append(body)
                data = body["prefetch"]
                assert data["user"] == data["practitioner"]
                assert data["coverage"]["entry"][0]["resource"]["payor"][0][
                    "reference"
                ] == ref(data["payorOrganization"])
                assert "fhirServer" not in body and "fhirAuthorization" not in body
                assert len(body["prefetch"]["coverage"]["entry"]) == 1
                assert body["prefetch"]["deviceHistory"]["entry"] == []
                draft = body["context"]["draftOrders"]["entry"][0]["resource"]
                label = (
                    "A"
                    if body["prefetch"]["patient"]["birthDate"].startswith("1960")
                    else "B"
                )
                reply = response(draft, label)
                if fault == "wrong-card":
                    reply["cards"] = []
                return http(200, reply)
        else:
            assert headers["Authorization"] == "Basic " + ev.basic
        if url.endswith("metadata"):
            return http(
                200, {"resourceType": "CapabilityStatement", "fhirVersion": "4.0.1"}
            )
        path = urlsplit(url).path.split("/r4/")[1]
        if method == "POST":
            for entry in body["entry"]:
                row = entry["resource"]
                assert ref(row) not in store and entry["request"]["ifNoneMatch"] == "*"
                store[ref(row)] = dict(row, meta={"versionId": "1"})
            return http(
                200,
                {
                    "resourceType": "Bundle",
                    "type": "transaction-response",
                    "entry": [
                        {"response": {"status": "201 Created"}} for _ in body["entry"]
                    ],
                },
            )
        if method == "PUT":
            writes.append(path)
            assert headers["If-Match"] == 'W/"1"'
            if fault == "stale":
                return http(412, {})
            if fault != "lost":
                store[path] = dict(body, meta={"versionId": "2"})
            return http(200, store[path])
        if path in store:
            row = store[path]
            if fault == "wrong-patient" and path.startswith("Patient/"):
                return http(200, dict(row, birthDate="1980-01-01"))
            return http(200, row)
        params = parse_qs(urlsplit(url).query)
        rows = [r for r in store.values() if r["resourceType"] == path]
        if "patient" in params:
            rows = [
                r
                for r in rows
                if r.get("subject", r.get("beneficiary"))["reference"]
                == "Patient/" + params["patient"][0]
            ]
            if fault != "ignored-filter":
                rows = [
                    r for r in rows if r["status"] in params["status"][0].split(",")
                ]
        else:
            rows = [
                r
                for r in rows
                if r["practitioner"]["reference"] == params["practitioner"][0]
            ]
        links = [{"relation": "next"}] if fault == "paged" else []
        return http(
            200,
            {
                "resourceType": "Bundle",
                "type": "searchset",
                "link": links,
                "entry": [{"resource": r} for r in reversed(rows)],
            },
        )

    monkeypatch.setattr(requests.Session, "request", send)

    def execute():
        run(Endpoint(ev, "lab"), Endpoint(ev), ev, DAY, pair=True)

    if fault == "none":
        execute()
        assert len(writes) == 2 and sent[0]["hookInstance"] != sent[1]["hookInstance"]
        assert all(
            json.loads((ev.path / (label + "-order.json")).read_text())["assertion"]
            == "hosp-beds-repeated"
            for label in "AB"
        )
    else:
        with pytest.raises(Stop):
            execute()
        assert len(writes) == int(fault in ("stale", "lost"))
    assert all(
        ev.basic not in f.read_text() and PASSWORD not in f.read_text()
        for f in ev.path.iterdir()
    )


def test_unrelated_extension_and_wrong_canonical():
    order = scenario("A", "test", DAY)["resources"][-1]
    order["extension"] = [{"url": "https://example.invalid/keep", "valueBoolean": True}]
    result = response(order, "A")
    updated, _ = apply_annotation(order, result, "A")
    assert updated["extension"][0] == order["extension"][0]
    assert len(order["extension"]) == 1
    part = result["systemActions"][0]["resource"]["extension"][-1]["extension"][-1]
    part["valueCanonical"] = part["valueCanonical"].replace(
        "localhost", "other.invalid"
    )
    with pytest.raises(Stop):
        apply_annotation(order, result, "A")


def test_cli_default_and_unconfirmed_namespace(monkeypatch, tmp_path):
    from apps.crd_reference.__main__ import main

    monkeypatch.setattr(
        requests.Session, "request", lambda *a, **k: pytest.fail("unexpected HTTP")
    )
    monkeypatch.setattr("sys.argv", ["crd_reference", "--output", str(tmp_path)])
    assert main() == 0
    assert len(list(tmp_path.glob("*/*-preview.json"))) == 2
    monkeypatch.setattr(
        "sys.argv", ["crd_reference", "pair", "--output", str(tmp_path)]
    )
    assert main() == 1
    assert any('"failed"' in p.read_text() for p in tmp_path.glob("*/events.json"))
