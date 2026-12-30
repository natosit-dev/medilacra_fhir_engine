"""Transport and private logical JSON evidence for the isolated WSL experiment."""

import base64
import json
import re
from importlib.metadata import version
from urllib.parse import urlsplit
from uuid import uuid4

import requests

from apps.workbench.toolbench.logging import (
    RunLogger,
    assert_no_sensitive_keys,
    write_json,
)
from apps.workbench.toolbench.safety import sanitize_value
from apps.workbench.toolbench.systems import TestSystem
from apps.workbench.toolbench.transport import TransportClient
from connectathon.crd_bed import check

PAYER = "http://127.0.0.1:18081"
IRIS = "http://127.0.0.1:52773/csp/healthshare"


class Evidence:
    def __init__(self, root, user="", password=""):
        self.id = uuid4().hex
        self.path = root / self.id
        self.path.mkdir(mode=0o700, parents=True, exist_ok=False)
        self.log = RunLogger(self.id, "order-sign", "local-crd")
        self.basic = (
            base64.b64encode(f"{user}:{password}".encode()).decode() if password else ""
        )
        self.secrets = [s for s in (password, self.basic) if s]
        self.save(
            "environment",
            dict(
                self.log.context,
                dependencies={
                    p: version(p) for p in ("Faker", "requests", "jsonpath-ng")
                },
                delegated="untested",
                touchstone="untested",
            ),
        )

    def guard(self, data):
        raw = json.dumps(data, ensure_ascii=False)
        check(
            not any(
                s in raw or json.dumps(s, ensure_ascii=False)[1:-1] in raw
                for s in self.secrets
            ),
            "credential echo blocked",
        )
        check(
            not re.search(
                r'"(?:authorization|fhirAuthorization|cookie|token|secret|password)"\s*:|(?:Basic|Bearer) [A-Za-z0-9+/=._-]+',
                raw,
                re.IGNORECASE,
            ),
            "sensitive content blocked",
        )
        check(sanitize_value(data) == data, "sensitive content blocked")
        assert_no_sensitive_keys(data)

    def save(self, name, data):
        self.guard(data)
        write_json(self.path / (name + ".json"), data)

    def event(self, name, **values):
        self.guard(values)
        self.log.emit(name, "P1", values)
        self.save("events", self.log.events)


class Endpoint:
    def __init__(self, evidence, namespace=None):
        self.ev = evidence
        self.provider = namespace is not None
        if self.provider:
            check(re.fullmatch("[a-z][a-z0-9_-]*", namespace), "invalid namespace")
        self.base = f"{IRIS}/{namespace}/fhir/r4" if self.provider else PAYER
        self.name = "iris" if self.provider else "payer"
        self.client = TransportClient(
            TestSystem(self.name, self.name, self.base),
            send_request=self._send,
            timeout_seconds=60,
        )

    def _send(self, method, url, **kwargs):
        check(url.startswith(self.base + "/"), "origin blocked")
        if self.provider and self.ev.basic:
            kwargs["headers"]["Authorization"] = "Basic " + self.ev.basic
        with requests.Session() as session:
            session.trust_env = False
            return session.request(method, url, allow_redirects=False, **kwargs)

    def __call__(self, method, path, body=None, version_id=None):
        check(
            re.fullmatch(r"[A-Za-z0-9._/?&=,-]*", path)
            and not path.startswith("/")
            and ".." not in path
            and not urlsplit(path).netloc,
            "unsafe destination",
        )
        check(
            "?" not in path
            or re.fullmatch(
                r"\w+\?(patient=[\w.-]+&status=[a-z,-]+|practitioner=Practitioner/[\w.-]+)",
                path,
            ),
            "unsafe query",
        )
        mime = "application/fhir+json" if self.provider else "application/json"
        headers = {"Accept": mime, "Content-Type": mime}
        if version_id is not None:
            check(re.fullmatch(r"[\w.-]+", version_id), "invalid version")
            headers["If-Match"] = f'W/"{version_id}"'
        self.ev.guard([body, path])
        name = f"{self.ev.log.sequence + 1:03}-{self.name}"
        if body is not None:
            self.ev.save(name + "-request", body)
        result = self.client.request(
            method, path, headers=headers, body=body, correlation_id=self.ev.id
        )
        self.ev.event(
            "http",
            artifact=name,
            base=self.base,
            path=path,
            method=method,
            status=result.status_code,
            elapsed_ms=result.elapsed_ms,
            if_match=headers.get("If-Match"),
        )
        check(result.ok, "HTTP failure or redirect")
        data = result.json_body()
        self.ev.save(name + "-response", data)
        return data
