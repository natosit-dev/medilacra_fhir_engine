"""The local experiment, with injectable provider and payer operations for tests."""

import re
from copy import deepcopy
from datetime import date

from connectathon.crd_bed import (
    apply_annotation,
    card_matches,
    check,
    link,
    plan,
    ref,
    request,
    scenario,
    selected,
)


def clinical(resource):
    value = deepcopy(resource)
    meta = value.get("meta", {})
    for k in ("versionId", "lastUpdated"):
        meta.pop(k, None)
    if not meta:
        value.pop("meta", None)
    return value


def seed(provider, resources):
    entries = [
        {"request": {"method": "PUT", "url": ref(r), "ifNoneMatch": "*"}, "resource": r}
        for r in resources
    ]
    reply = provider(
        "POST", "", {"resourceType": "Bundle", "type": "transaction", "entry": entries}
    )
    check(
        reply["type"] == "transaction-response"
        and len(reply["entry"]) == len(entries)
        and all(e["response"]["status"].split()[0] == "201" for e in reply["entry"]),
        "seed not all creates",
    )
    for source in resources:
        check(
            clinical(provider("GET", ref(source))) == source, "seed read-back mismatch"
        )


def query_set(discovery, resources):
    patient, user, _role, encounter, _org, _policy, _order = resources[:7]
    context = {
        "patientId": patient["id"],
        "userId": ref(user),
        "encounterId": encounter["id"],
    }
    return context, plan(discovery, context)


def controls(resources):
    """Extra records for qualification only, never sent to the payer."""
    patient, user, role, _, _, policy, order = resources
    other = dict(patient, id=patient["id"] + "-other")
    second = dict(user, id=user["id"] + "-other")
    extra = [
        other,
        second,
        dict(role, id=role["id"] + "-other", practitioner=link(second)),
        dict(policy, id=policy["id"] + "-alt"),
        dict(policy, id=policy["id"] + "-off", status="cancelled"),
        dict(policy, id=policy["id"] + "-other", beneficiary=link(other)),
    ]
    for kind in ("DeviceRequest", "MedicationRequest", "ServiceRequest"):
        statuses = ["active", "completed", "draft"]
        if kind == "DeviceRequest":
            statuses.append("on-hold")
        key = {
            "DeviceRequest": "codeCodeableConcept",
            "MedicationRequest": "medicationCodeableConcept",
            "ServiceRequest": "code",
        }[kind]
        for status in statuses + ["other"]:
            extra.append(
                {
                    "resourceType": kind,
                    "id": order["id"] + "-" + status,
                    "intent": "order",
                    "status": "active" if status == "other" else status,
                    "subject": link(other if status == "other" else patient),
                    key: {"text": "Synthetic search control"},
                }
            )
    return extra


def retrieve(provider, queries, resources):
    patient, user = resources[:2]
    found = {}
    for key, path in queries.items():
        data = provider("GET", path)
        if "?" not in path:
            check(
                ref(data) == path and clinical(data) in resources, "wrong direct read"
            )
            found[key] = data
            continue
        check(
            data["resourceType"] == "Bundle" and data["type"] == "searchset",
            "expected searchset",
        )
        check(
            not any(x["relation"] == "next" for x in data.get("link", [])),
            "incomplete search",
        )
        kind = path.split("?")[0]

        def matches(r, kind=kind):
            if r["resourceType"] != kind:
                return False
            if kind == "PractitionerRole":
                return r["practitioner"] == link(user)
            if kind == "Coverage":
                return r["beneficiary"] == link(patient) and r["status"] == "active"
            statuses = {"active", "completed"}
            if kind == "DeviceRequest":
                statuses.add("on-hold")
            return r["subject"] == link(patient) and r["status"] in statuses

        expected = {ref(r): r for r in resources if matches(r)}
        actual = [e["resource"] for e in data.get("entry", [])]
        check(
            len(actual) == len(expected) == data.get("total", len(actual))
            and {ref(r): clinical(r) for r in actual} == expected,
            "search inclusion/exclusion mismatch",
        )
        # Drop server links and search metadata from the projected payload.
        found[key] = {
            "resourceType": "Bundle",
            "type": "collection",
            "entry": [{"resource": r} for r in actual],
        }
    return found


def qualify(provider, discovery, ev, day):
    case = scenario("A", "q" + ev.id[:20], day)
    resources = case["resources"]
    resources.extend(controls(resources))
    ctx, queries = query_set(discovery, resources)
    ev.save("qualification", {"case": case, "context": ctx, "queries": queries})
    seed(provider, resources)
    results = retrieve(provider, queries, resources)
    coverage = results["coverage"]
    org, policy, order = resources[4:7]
    for _ in range(2):
        chosen = selected(coverage, order, org)
        check(clinical(chosen["entry"][0]["resource"]) == policy, "selection mismatch")
        ev.event(
            "qualification.selection",
            candidates=[ref(e["resource"]) for e in coverage["entry"]],
            chosen=ref(policy),
        )
        coverage["entry"].reverse()


def trial(label, provider, payer, ev, day):
    case = scenario(label, label.lower() + ev.id[:20], day)
    rows = case["resources"]
    discovery = payer("GET", "cds-services")
    context, queries = query_set(discovery, rows)
    ev.save(label + "-source", {"case": case, "queries": queries, "context": context})
    seed(provider, rows)
    prefetched = retrieve(provider, queries, rows)
    org = provider("GET", ref(rows[4]))
    before = provider("GET", case["order"])
    check(clinical(org) == rows[4] and clinical(before) == rows[6], "changed baseline")
    version = before["meta"]["versionId"]
    check(re.fullmatch(r"[a-zA-Z0-9.-]{1,64}", version), "missing order version")
    body = request(context, before, prefetched, org)
    ev.event(
        "invoke",
        control=label,
        hookInstance=body["hookInstance"],
        coverage=case["coverage"],
        supplemental={"payorOrganization": ref(org), "user": context["userId"]},
    )
    reply = payer("POST", "cds-services/order-sign-crd", body)
    agrees = card_matches(reply, label)
    ev.event("card", control=label, agrees=agrees)
    updated, assertion = apply_annotation(before, reply, label)
    check(agrees, "card disagreement")
    check(provider("GET", case["order"]) == before, "stale order")
    provider("PUT", case["order"], updated, version)
    after = provider("GET", case["order"])
    check(
        after["meta"]["versionId"] != version and clinical(after) == clinical(updated),
        "annotation not persisted",
    )
    ev.save(
        label + "-order",
        {
            "before": before,
            "proposed": reply["systemActions"][0]["resource"],
            "applied": updated,
            "readBack": after,
            "assertion": assertion,
            "hookInstance": body["hookInstance"],
        },
    )
    return body


def normalized(body, prefix):
    """Compare both requests modulo local identities and repository timestamps."""

    def clean(v):
        if isinstance(v, list):
            return [clean(x) for x in v]
        if isinstance(v, dict):
            return {
                k: clean(x)
                for k, x in v.items()
                if k not in ("hookInstance", "lastUpdated", "versionId")
            }
        if isinstance(v, str):
            return v.replace(prefix + "-", "trial-")
        return v

    result = clean(body)
    del result["prefetch"]["patient"]["birthDate"]
    return result


def run(provider, payer, ev, day: date, *, pair=False):
    for endpoint, path in [(provider, "metadata"), (payer, "fhir/metadata")]:
        meta = endpoint("GET", path)
        check(
            meta["resourceType"] == "CapabilityStatement"
            and meta["fhirVersion"] == "4.0.1",
            "expected R4",
        )
    discovery = payer("GET", "cds-services")
    qualify(provider, discovery, ev, day)
    ev.event("provider.qualified", scope="eight queries and selection")
    if pair:
        a = trial("A", provider, payer, ev, day)
        b = trial("B", provider, payer, ev, day)
        check(
            a["hookInstance"] != b["hookInstance"]
            and normalized(a, "a" + ev.id[:20]) == normalized(b, "b" + ev.id[:20]),
            "unexpected pair difference",
        )
        ev.event(
            "pair.matched",
            differences=[
                "birthDate",
                "trial IDs",
                "hookInstance",
                "server versions and timestamps",
            ],
        )
