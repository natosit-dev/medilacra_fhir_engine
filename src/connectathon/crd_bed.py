"""One synthetic E0250 experiment, pinned to br-payer f99fdd3."""

import re
from copy import deepcopy
from datetime import date
from uuid import uuid4

from .shn_mvp0 import build_reality

HCPCS = "http://www.cms.gov/Medicare/Coding/HCPCSReleaseCodeSets"
INFO = "http://hl7.org/fhir/us/davinci-crd/StructureDefinition/ext-coverage-information"
BIRTH = {"A": "1960-05-15", "B": "1950-05-15"}
TEMPLATES = {
    "patient": "Patient/{{context.patientId}}",
    "coverage": "Coverage?patient={{context.patientId}}&status=active",
    "encounter": "Encounter/{{context.encounterId}}",
    "practitionerRoles": "PractitionerRole?practitioner={{context.userId}}",
    "practitioner": "{{context.userId}}",
    "deviceHistory": "DeviceRequest?patient={{context.patientId}}&status=active,on-hold,completed",
    "medicationHistory": "MedicationRequest?patient={{context.patientId}}&status=active,completed",
    "serviceHistory": "ServiceRequest?patient={{context.patientId}}&status=active,completed",
}


class Stop(ValueError):
    """Only fixed diagnostic labels may reach the run log."""


def check(condition, label):
    if not condition:
        raise Stop(label)


def ref(r):
    return r["resourceType"] + "/" + r["id"]


def link(r):
    return {"reference": ref(r)}


def age(birth, day):
    born = date.fromisoformat(birth)
    return day.year - born.year - ((day.month, day.day) < (born.month, born.day))


def scenario(label, prefix, day, seed=43):
    check(re.fullmatch("[a-z0-9-]{1,28}", prefix), "invalid local prefix")
    base = build_reality(seed)
    birth = BIRTH[label]
    years = age(birth, day)
    check((years <= 70) == (label == "A"), "controls no longer straddle threshold")

    def make(kind, key, **values):
        return dict(resourceType=kind, id=prefix + "-" + key, **values)

    patient = make(
        "Patient",
        base.patient.patient_id,
        birthDate=birth,
        name=[{"text": base.patient.patient_name}],
        gender={"M": "male", "F": "female"}[base.patient.sex],
    )
    user = make(
        "Practitioner",
        base.encounter.ordering_provider_id,
        name=[{"text": base.encounter.ordering_provider_name}],
    )
    role = make("PractitionerRole", "role", practitioner=link(user), active=True)
    encounter = make(
        "Encounter",
        base.encounter.encounter_id,
        status="in-progress",
        subject=link(patient),
        participant=[{"individual": link(user)}],
        **{
            "class": {
                "system": "http://terminology.hl7.org/CodeSystem/v3-ActCode",
                "code": "AMB",
            }
        },
    )
    org = make(
        "Organization",
        base.payer_id,
        identifier=[{"system": "urn:oid:2.16.840.1.113883.6.300", "value": "00001"}],
    )
    policy = make(
        "Coverage",
        base.coverage_id,
        status="active",
        beneficiary=link(patient),
        payor=[link(org)],
        period={"start": f"{day.year}-01-01", "end": f"{day.year}-12-31"},
    )
    order = make(
        "DeviceRequest",
        "bed",
        status="draft",
        intent="order",
        subject=link(patient),
        encounter=link(encounter),
        requester=link(user),
        insurance=[link(policy)],
        authoredOn=day.isoformat(),
        codeCodeableConcept={
            "coding": [
                {
                    "system": HCPCS,
                    "code": "E0250",
                    "display": "Hospital bed, fixed height, with any type side rails, with mattress",
                }
            ]
        },
    )
    return {
        "label": label,
        "seed": seed,
        "date": day.isoformat(),
        "age": years,
        "birthDate": birth,
        "order": ref(order),
        "coverage": ref(policy),
        "patient": ref(patient),
        "resources": [patient, user, role, encounter, org, policy, order],
    }


def plan(discovery, context):
    services = [s for s in discovery["services"] if s["hook"] == "order-sign"]
    check(
        len(services) == 1 and services[0]["id"] == "order-sign-crd",
        "unexpected service",
    )
    templates = services[0]["prefetch"]
    check(templates == TEMPLATES, "discovery drift")
    for name in ("patientId", "encounterId", "userId"):
        pattern = ("Practitioner/" if name == "userId" else "") + r"[A-Za-z0-9.-]{1,64}"
        check(re.fullmatch(pattern, context.get(name, "")), "invalid context")
    return {
        key: re.sub(r"\{\{context\.(\w+)\}\}", lambda m: context[m[1]], template)
        for key, template in templates.items()
    }


def selected(bundle, order, org):
    insurance = order["insurance"]
    check(len(insurance) == 1, "ambiguous insurance")
    matches = [
        e["resource"]
        for e in bundle.get("entry", [])
        if link(e["resource"]) == insurance[0]
    ]
    check(len(matches) == 1, "selected policy missing or ambiguous")
    c = matches[0]
    check(
        c["resourceType"] == "Coverage"
        and c["beneficiary"] == order["subject"]
        and c["payor"] == [link(org)]
        and c["status"] == "active"
        and c["period"]["start"] <= order["authoredOn"] <= c["period"]["end"],
        "ineligible policy",
    )
    # Never forward the unfiltered Bundle, paging links, totals or other policies.
    return {"resourceType": "Bundle", "type": "collection", "entry": [{"resource": c}]}


def request(context, order, prefetch, org):
    data = deepcopy(prefetch)
    data["coverage"] = selected(data["coverage"], order, org)
    # Supplemental read, separately evidenced. No callback URL or delegated token.
    data["payorOrganization"] = org
    # f99fdd3 advertises practitioner but ResourceResolver reads "user".
    data["user"] = data["practitioner"]
    return {
        "hook": "order-sign",
        "hookInstance": str(uuid4()),
        "prefetch": data,
        "context": dict(
            context,
            draftOrders={
                "resourceType": "Bundle",
                "type": "collection",
                "entry": [{"resource": order}],
            },
        ),
    }


def card_matches(response, label):
    expected = (
        "Documentation required"
        if label == "A"
        else "Covered - no additional requirements"
    )
    return [c.get("summary") for c in response.get("cards", [])] == [expected]


def apply_annotation(order, response, label):
    actions = response["systemActions"]
    check(len(actions) == 1 and actions[0]["type"] == "update", "ambiguous update")
    proposed = deepcopy(actions[0]["resource"])
    additions = proposed.pop("extension", [])
    existing = order.get("extension", [])
    check(
        proposed == {k: v for k, v in order.items() if k != "extension"},
        "clinical or version change",
    )
    check(
        len(additions) == len(existing) + 1
        and additions[:-1] == existing
        and all(x["url"] != INFO for x in existing),
        "extension conflict",
    )
    annotation = additions[-1]
    check(
        set(annotation) == {"url", "extension"} and annotation["url"] == INFO,
        "unexpected annotation",
    )
    fields = {}
    types = {
        "coverage": "valueReference",
        "covered": "valueCode",
        "date": "valueDate",
        "coverage-assertion-id": "valueString",
        "doc-needed": "valueCode",
        "questionnaire": "valueCanonical",
        "billingCode": "valueCoding",
    }
    for item in annotation["extension"]:
        key = item["url"]
        check(
            key in types and set(item) == {"url", types[key]},
            "unexpected annotation field",
        )
        fields.setdefault(key, []).append(item[types[key]])
    check(
        fields.get("coverage") == order["insurance"]
        and fields.get("covered") == ["covered"],
        "wrong determination",
    )
    check(fields.get("date") == [order["authoredOn"]], "unexpected payer date")
    assertion = fields.get("coverage-assertion-id", [])
    check(
        len(assertion) == 1 and assertion[0].startswith("hosp-beds-"),
        "unexpected assertion",
    )
    check(
        fields.get("doc-needed", []) == (["admin"] if label == "A" else []),
        "wrong documentation",
    )
    codes = fields.get("billingCode", [])
    check(
        len(codes) <= 1
        and all(c["system"] == HCPCS and c["code"] == "E0250" for c in codes),
        "billing mismatch",
    )
    names = sorted(fields.get("questionnaire", []))
    check(
        names
        == (
            [
                "http://localhost:8080/fhir/Questionnaire/HospitalBedsAndAccessories",
                "http://localhost:8080/fhir/Questionnaire/HospitalBedsAndAccessoriesFaceToFace",
            ]
            if label == "A"
            else []
        ),
        "wrong questionnaires",
    )
    result = deepcopy(order)
    result.setdefault("extension", []).append(annotation)
    return result, assertion[0]
