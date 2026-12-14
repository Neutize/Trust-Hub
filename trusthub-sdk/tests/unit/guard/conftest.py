"""A real hosted gateway on a local port, with one customer and one agent key."""

from __future__ import annotations

import json
import socket
import threading
import time
import urllib.error
import urllib.request

import pytest
import uvicorn

from trusthub.gateway.hosted import create_hosted_gateway
from trusthub.guard.checkpoint import Checkpoint, Settings

AGENT = "did:trusthub:acme:laptop"


class Gateway:
    def __init__(self, url):
        self.url = url
        self.key = "svc"
        self.key = self.call("POST", "/console/billing/signup", {
            "org_id": "acme", "start_trial": True, "client_id": "acme"})["api_key"]
        self.agent_key = self.new_key(scope="check", identity_did=AGENT)
        self.settings = Settings(url, AGENT, self.agent_key)

    def call(self, method, path, body=None, key=None):
        request = urllib.request.Request(
            self.url + path, json.dumps(body).encode() if body is not None else None,
            {"Authorization": f"Bearer {key or self.key}", "Content-Type": "application/json"},
            method=method)
        with urllib.request.urlopen(request, timeout=10) as response:
            return json.load(response)

    def status(self, method, path, body=None, key=None):
        try:
            self.call(method, path, body, key)
            return 200
        except urllib.error.HTTPError as e:
            return e.code

    def new_key(self, **body):
        return self.call("POST", "/console/billing/keys", {"name": "k", **body})["api_key"]

    def rule(self, resource, action="*", effect="allow", priority=100):
        self.call("POST", "/console/policy/rules", {
            "name": f"{effect} {resource}", "subject": AGENT, "action": action,
            "resource": resource, "effect": effect, "priority": priority})

    def waiting(self):
        return self.call("GET", "/console/aarts/approvals")["waiting"]

    def vote(self, approve=True):
        [one] = self.waiting()
        self.call("POST", f"/console/aarts/approvals/{one['approval_id']}",
                  {"person": "Ana", "approve": approve})

    def checkpoint(self, wait=0.0):
        return Checkpoint(self.settings, wait)


@pytest.fixture
def gateway(tmp_path):
    app = create_hosted_gateway(service_token="svc", data_dir=tmp_path / "data")
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, port=port, log_level="error"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        assert thread.is_alive()
        time.sleep(0.01)
    yield Gateway(f"http://127.0.0.1:{port}")
    server.should_exit = True
    thread.join(10)
