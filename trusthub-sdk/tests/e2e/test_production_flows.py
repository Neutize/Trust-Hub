"""Production-style E2E tests — exercises every console endpoint
as a real customer would from the frontend.

Usage:
    # Against local gateway (default):
    pytest tests/e2e/test_production_flows.py -v

    # Against live Railway deployment:
    GATEWAY_URL=https://your-gateway.up.railway.app pytest tests/e2e/test_production_flows.py -v
"""

import os
import pytest
import httpx

GATEWAY_URL = os.environ.get("GATEWAY_URL", "http://localhost:8700")


@pytest.fixture(scope="module")
def client():
    """Shared HTTP client for all tests — mirrors how the console frontend calls the API."""
    with httpx.Client(base_url=GATEWAY_URL, timeout=30.0) as c:
        yield c


# ─── Health & Readiness ───────────────────────────────────────────────────────


class TestHealthChecks:
    """First thing any deployment pipeline checks."""

    def test_health(self, client):
        r = client.get("/health")
        assert r.status_code == 200
        data = r.json()
        assert data["status"] in ("ok", "healthy")

    def test_ready(self, client):
        r = client.get("/ready")
        assert r.status_code == 200


# ─── Identity Management ─────────────────────────────────────────────────────


class TestIdentityWorkflow:
    """Complete DID lifecycle: create → list → get → deactivate."""

    created_did: str = ""

    def test_01_create_did_agent(self, client):
        """Customer creates their first AI agent DID."""
        r = client.post("/console/identity/dids", json={
            "org": "e2e-corp",
            "entity_type": "agent",
            "security_level": 3,
            "capabilities": ["sign", "verify", "encrypt"],
        })
        assert r.status_code == 200, r.text
        data = r.json()
        assert "did" in data
        assert data["did"].startswith("did:trusthub:e2e-corp:")
        TestIdentityWorkflow.created_did = data["did"]

    def test_02_create_did_human(self, client):
        """Customer also registers a human operator."""
        r = client.post("/console/identity/dids", json={
            "org": "e2e-corp",
            "entity_type": "human",
            "security_level": 3,
            "capabilities": ["sign", "verify"],
        })
        assert r.status_code == 200

    def test_03_list_dids(self, client):
        """Console DID list page — filterable by org."""
        r = client.get("/console/identity/dids", params={"org": "e2e-corp"})
        assert r.status_code == 200
        data = r.json()
        # API returns {"dids": [...], "total": N}
        dids = data.get("dids", data) if isinstance(data, dict) else data
        assert len(dids) >= 2

    def test_04_list_dids_with_entity_type_filter(self, client):
        """Filter by entity_type on the DID list page."""
        r = client.get("/console/identity/dids", params={
            "org": "e2e-corp",
            "entity_type": "agent",
        })
        assert r.status_code == 200
        data = r.json()
        dids = data.get("dids", data) if isinstance(data, dict) else data
        assert len(dids) >= 1

    def test_05_get_did_document(self, client):
        """DID detail page — shows the full DID document."""
        did = TestIdentityWorkflow.created_did
        r = client.get(f"/console/identity/dids/{did}")
        assert r.status_code == 200
        doc = r.json()
        assert doc["id"] == did

    def test_06_identity_stats(self, client):
        """Dashboard overview card — identity stats."""
        r = client.get("/console/identity/stats")
        assert r.status_code == 200
        stats = r.json()
        # API returns {"total": N, "by_org": {...}}
        total = stats.get("total", stats.get("total_dids", 0))
        assert total >= 2

    def test_07_deactivate_did(self, client):
        """Customer deactivates a compromised agent from the detail page."""
        did = TestIdentityWorkflow.created_did
        r = client.put(f"/console/identity/dids/{did}/deactivate")
        assert r.status_code == 200


# ─── Organization Management ─────────────────────────────────────────────────


class TestOrganizationWorkflow:
    """Multi-org scenario: list orgs, view org DIDs, check stats, configure federation."""

    def test_01_list_organizations(self, client):
        """Sidebar org switcher in console."""
        r = client.get("/console/org")
        assert r.status_code == 200
        data = r.json()
        # API returns {"organizations": [...]}
        orgs = data.get("organizations", data) if isinstance(data, dict) else data
        org_ids = [o["org_id"] for o in orgs]
        assert "e2e-corp" in org_ids

    def test_02_org_dids(self, client):
        """Organization detail — list org members."""
        r = client.get("/console/org/e2e-corp/dids")
        assert r.status_code == 200
        data = r.json()
        # API returns {"org_id": "...", "dids": [...], "total": N}
        dids = data.get("dids", data) if isinstance(data, dict) else data
        assert isinstance(dids, list)

    def test_03_org_stats(self, client):
        """Organization stats dashboard."""
        r = client.get("/console/org/e2e-corp/stats")
        assert r.status_code == 200
        stats = r.json()
        assert "total_dids" in stats or "did_count" in stats or "total" in stats

    def test_04_get_federation_config(self, client):
        """Federation page — view current config."""
        r = client.get("/console/org/e2e-corp/federation")
        assert r.status_code == 200

    def test_05_set_federation_config(self, client):
        """Federation page — configure trusted organizations."""
        r = client.put("/console/org/e2e-corp/federation", json={
            "trusted_orgs": ["partner-bank", "regulator-gov"],
            "trust_mode": "explicit",
        })
        assert r.status_code == 200

    def test_06_verify_federation_saved(self, client):
        """Confirm federation config persisted."""
        r = client.get("/console/org/e2e-corp/federation")
        assert r.status_code == 200
        config = r.json()
        assert "partner-bank" in config.get("trusted_orgs", [])


# ─── Policy Engine ────────────────────────────────────────────────────────────


class TestPolicyWorkflow:
    """Full RBAC lifecycle: add rules, roles, bindings, test evaluation."""

    def test_01_add_policy_rule_allow(self, client):
        """Policy page — add an ALLOW rule for read access."""
        r = client.post("/console/policy/rules", json={
            "name": "e2e-allow-read",
            "subject": "did:trusthub:e2e-corp:*",
            "action": "read",
            "resource": "/api/data/*",
            "effect": "allow",
            "priority": 10,
        })
        assert r.status_code == 200, r.text

    def test_02_add_policy_rule_deny(self, client):
        """Policy page — add a DENY rule blocking admin access."""
        r = client.post("/console/policy/rules", json={
            "name": "e2e-deny-admin",
            "subject": "*",
            "action": "*",
            "resource": "/admin/*",
            "effect": "deny",
            "priority": 1,
        })
        assert r.status_code == 200, r.text

    def test_03_list_rules(self, client):
        """Policy rules table."""
        r = client.get("/console/policy/rules")
        assert r.status_code == 200
        data = r.json()
        rules = data.get("rules", data) if isinstance(data, dict) else data
        rule_names = [rl["name"] for rl in rules]
        assert "e2e-allow-read" in rule_names
        assert "e2e-deny-admin" in rule_names

    def test_04_add_role(self, client):
        """Roles page — create a role with capabilities."""
        r = client.post("/console/policy/roles", json={
            "name": "e2e-analyst",
            "capabilities": ["read", "query", "export"],
        })
        assert r.status_code == 200

    def test_05_list_roles(self, client):
        """Roles table."""
        r = client.get("/console/policy/roles")
        assert r.status_code == 200
        data = r.json()
        roles = data.get("roles", data) if isinstance(data, dict) else data
        role_names = [rl["name"] for rl in roles]
        assert "e2e-analyst" in role_names

    def test_06_add_binding(self, client):
        """Bindings page — bind role to subjects."""
        r = client.post("/console/policy/bindings", json={
            "role": "e2e-analyst",
            "subjects": ["did:trusthub:e2e-corp:agent1", "did:trusthub:e2e-corp:human1"],
        })
        assert r.status_code == 200

    def test_07_list_bindings(self, client):
        """Bindings table."""
        r = client.get("/console/policy/bindings")
        assert r.status_code == 200
        data = r.json()
        bindings = data.get("bindings", data) if isinstance(data, dict) else data
        assert isinstance(bindings, list)

    def test_08_test_policy_allow(self, client):
        """Policy tester page — simulate allowed request."""
        r = client.post("/console/policy/test", json={
            "agent_did": "did:trusthub:e2e-corp:agent1",
            "action": "read",
            "resource": "/api/data/reports",
        })
        assert r.status_code == 200

    def test_09_test_policy_deny(self, client):
        """Policy tester page — simulate denied request."""
        r = client.post("/console/policy/test", json={
            "agent_did": "did:trusthub:e2e-corp:agent1",
            "action": "delete",
            "resource": "/admin/users",
        })
        assert r.status_code == 200

    def test_10_export_policy(self, client):
        """Policy export (JSON download)."""
        r = client.get("/console/policy/export")
        assert r.status_code == 200

    def test_11_delete_rule(self, client):
        """Remove a policy rule."""
        r = client.delete("/console/policy/rules/e2e-deny-admin")
        assert r.status_code == 200

    def test_12_delete_role(self, client):
        """Remove a role."""
        r = client.delete("/console/policy/roles/e2e-analyst")
        assert r.status_code == 200


# ─── Audit Trail ──────────────────────────────────────────────────────────────


class TestAuditWorkflow:
    """Audit log viewing: list, detail, verify chain, stats, export."""

    def test_01_list_audit_entries(self, client):
        """Audit page — paginated entries list."""
        r = client.get("/console/audit/entries", params={"limit": 20})
        assert r.status_code == 200
        data = r.json()
        # API returns {"entries": [...], "total": N}
        entries = data.get("entries", data) if isinstance(data, dict) else data
        assert isinstance(entries, list)

    def test_02_audit_entry_detail(self, client):
        """Click into a specific audit entry."""
        r = client.get("/console/audit/entries", params={"limit": 1})
        data = r.json()
        entries = data.get("entries", data) if isinstance(data, dict) else data
        if entries:
            entry_id = entries[0].get("entry_id", entries[0].get("id"))
            r2 = client.get(f"/console/audit/entries/{entry_id}")
            assert r2.status_code == 200

    def test_03_verify_audit_chain(self, client):
        """Chain integrity verification button."""
        r = client.get("/console/audit/verify")
        assert r.status_code == 200

    def test_04_audit_stats(self, client):
        """Audit stats dashboard."""
        r = client.get("/console/audit/stats")
        assert r.status_code == 200
        assert isinstance(r.json(), dict)

    def test_05_export_audit(self, client):
        """Audit export (JSON download)."""
        r = client.get("/console/audit/export", params={"limit": 50})
        assert r.status_code == 200


# ─── Trust Ledger ─────────────────────────────────────────────────────────────


class TestLedgerWorkflow:
    """Ledger browsing: entries, credentials, delegations, scores, proofs."""

    def test_01_list_ledger_entries(self, client):
        """Ledger page — browse all entries."""
        r = client.get("/console/ledger/entries", params={"limit": 20})
        assert r.status_code == 200
        data = r.json()
        # API returns {"entries": [...], "total": N}
        entries = data.get("entries", data) if isinstance(data, dict) else data
        assert isinstance(entries, list)

    def test_02_filter_ledger_by_type(self, client):
        """Ledger page filter dropdown — filter by entry type."""
        r = client.get("/console/ledger/entries", params={
            "entry_type": "trust_proof",
            "limit": 10,
        })
        assert r.status_code == 200

    def test_03_list_credentials(self, client):
        """Credentials page — list W3C VCs from ledger."""
        r = client.get("/console/ledger/credentials", params={"limit": 10})
        assert r.status_code == 200

    def test_04_list_delegations(self, client):
        """Delegations from ledger."""
        r = client.get("/console/ledger/delegations", params={"limit": 10})
        assert r.status_code == 200

    def test_05_compute_trust_score(self, client):
        """Trust score page — compute score for a DID."""
        r = client.get("/console/identity/dids", params={"org": "e2e-corp", "limit": 1})
        data = r.json()
        dids = data.get("dids", data) if isinstance(data, dict) else data
        if dids:
            did = dids[0].get("did", dids[0].get("id", ""))
            r2 = client.get(f"/console/ledger/scores/{did}")
            assert r2.status_code == 200
            score = r2.json()
            assert isinstance(score, dict)

    def test_06_verify_ledger_chain(self, client):
        """Ledger chain integrity verification."""
        r = client.get("/console/ledger/verify")
        assert r.status_code == 200

    def test_07_get_merkle_root(self, client):
        """Current Merkle root — shown on ledger dashboard."""
        r = client.get("/console/ledger/merkle-root")
        assert r.status_code == 200
        data = r.json()
        assert "root" in data or "merkle_root" in data

    def test_08_get_merkle_proof(self, client):
        """Merkle inclusion proof page."""
        r = client.get("/console/ledger/entries", params={"limit": 1})
        data = r.json()
        entries = data.get("entries", data) if isinstance(data, dict) else data
        if entries:
            entry_id = entries[0].get("entry_id", entries[0].get("id"))
            r2 = client.get(f"/console/ledger/proof/{entry_id}")
            assert r2.status_code == 200


# ─── ADR (Agent Detection & Response) ────────────────────────────────────────


class TestADRWorkflow:
    """ADR dashboard: stats, alerts, profiles, quarantine, incidents."""

    def test_01_adr_stats(self, client):
        """ADR dashboard overview stats."""
        r = client.get("/console/adr/stats")
        assert r.status_code in (200, 503)
        if r.status_code == 200:
            assert isinstance(r.json(), dict)

    def test_02_adr_alerts(self, client):
        """ADR alerts list."""
        r = client.get("/console/adr/alerts", params={"limit": 20})
        assert r.status_code in (200, 503)

    def test_03_adr_quarantine_list(self, client):
        """View quarantined identities."""
        r = client.get("/console/adr/quarantine")
        assert r.status_code in (200, 503)

    def test_04_adr_quarantine_identity(self, client):
        """Manually quarantine an identity from the console."""
        r = client.post("/console/adr/quarantine", json={
            "identity_did": "did:trusthub:e2e-corp:suspicious-agent",
            "reason": "E2E test - suspicious behavior detected",
        })
        assert r.status_code in (200, 503)

    def test_05_adr_unquarantine(self, client):
        """Remove from quarantine after investigation."""
        r = client.delete("/console/adr/quarantine/did:trusthub:e2e-corp:suspicious-agent")
        assert r.status_code in (200, 503)

    def test_06_adr_profile(self, client):
        """View behavioral profile for a DID — 404 is valid for new DID."""
        r = client.get("/console/adr/profile/did:trusthub:e2e-corp:agent1")
        # 200 = has profile, 404 = no events yet (valid), 503 = ADR disabled
        assert r.status_code in (200, 404, 503)

    def test_07_adr_incidents(self, client):
        """List incident records."""
        r = client.get("/console/adr/incidents", params={"limit": 10})
        assert r.status_code in (200, 503)


# ─── Skill ID Registry ───────────────────────────────────────────────────────


class TestSkillIDWorkflow:
    """Skill registry: register, lookup, verify, revoke."""

    registered_skill_id: str = ""

    def test_01_register_skill(self, client):
        """Register a new tool/skill in the registry."""
        r = client.post("/console/skillid/skills", json={
            "name": "e2e-data-fetcher",
            "version": "1.0.0",
            "description": "Fetches data from approved APIs",
            "parameters": [
                {"name": "url", "type": "string", "required": True, "description": "API endpoint"},
                {"name": "method", "type": "string", "required": False, "description": "HTTP method"},
            ],
            "return_type": "object",
            "provider_did": "did:trusthub:e2e-corp:agent1",
        })
        assert r.status_code == 200, r.text
        data = r.json()
        assert "skill_id" in data
        TestSkillIDWorkflow.registered_skill_id = data["skill_id"]

    def test_02_list_skills(self, client):
        """Skills registry page — list all registered skills (including revoked)."""
        r = client.get("/console/skillid/skills", params={"include_revoked": True})
        assert r.status_code == 200
        data = r.json()
        # API returns {"skills": [...], "total": N}
        skills = data.get("skills", data) if isinstance(data, dict) else data
        assert len(skills) >= 1

    def test_03_lookup_skill_by_id(self, client):
        """Skill detail page."""
        sid = TestSkillIDWorkflow.registered_skill_id
        r = client.get(f"/console/skillid/skills/{sid}")
        assert r.status_code == 200

    def test_04_lookup_by_name(self, client):
        """Search skills by name (slopsquatting detection)."""
        r = client.get("/console/skillid/skills/by-name/e2e-data-fetcher")
        assert r.status_code == 200
        data = r.json()
        # API returns {"skills": [...], "total": N}
        skills = data.get("skills", data) if isinstance(data, dict) else data
        assert len(skills) >= 1

    def test_05_verify_skill(self, client):
        """Verify a skill definition matches the registry (dry-run)."""
        r = client.post("/console/skillid/skills/verify", json={
            "name": "e2e-data-fetcher",
            "version": "1.0.0",
            "description": "Fetches data from approved APIs",
            "parameters": [
                {"name": "url", "type": "string", "required": True, "description": "API endpoint"},
                {"name": "method", "type": "string", "required": False, "description": "HTTP method"},
            ],
            "return_type": "object",
            "provider_did": "did:trusthub:e2e-corp:agent1",
        })
        assert r.status_code == 200

    def test_06_revoke_skill(self, client):
        """Revoke a compromised skill from the registry."""
        sid = TestSkillIDWorkflow.registered_skill_id
        r = client.post(f"/console/skillid/skills/{sid}/revoke", json={
            "reason": "E2E test - skill compromised",
        })
        assert r.status_code == 200


# ─── AARTS (Runtime Safety) ──────────────────────────────────────────────────


class TestAARTSWorkflow:
    """AARTS security engine: policies, check requests."""

    policy_id: str = ""

    def test_01_add_aarts_policy(self, client):
        """Add a runtime safety policy."""
        r = client.post("/console/aarts/policies", json={
            "name": "e2e-block-admin",
            "description": "Block agent access to admin endpoints",
            "entity_types": ["agent"],
            "blocked_resources": ["/admin/*", "/internal/*"],
        })
        assert r.status_code in (200, 503)
        if r.status_code == 200:
            data = r.json()
            TestAARTSWorkflow.policy_id = data.get("policy_id", "")

    def test_02_list_aarts_policies(self, client):
        """View all AARTS policies."""
        r = client.get("/console/aarts/policies")
        assert r.status_code in (200, 503)
        if r.status_code == 200:
            data = r.json()
            # API returns {"policies": [...], "total": N}
            policies = data.get("policies", data) if isinstance(data, dict) else data
            assert isinstance(policies, list)

    def test_03_check_request_allow(self, client):
        """Test AARTS check — should allow normal data access."""
        r = client.post("/console/aarts/check", json={
            "identity_did": "did:trusthub:e2e-corp:agent1",
            "entity_type": "agent",
            "resource": "/api/data/reports",
            "action": "read",
        })
        assert r.status_code in (200, 503)
        if r.status_code == 200:
            result = r.json()
            assert result.get("decision") == "allow"

    def test_04_check_request_deny(self, client):
        """Test AARTS check — should deny admin access."""
        r = client.post("/console/aarts/check", json={
            "identity_did": "did:trusthub:e2e-corp:agent1",
            "entity_type": "agent",
            "resource": "/admin/users",
            "action": "delete",
        })
        assert r.status_code in (200, 503)
        if r.status_code == 200:
            result = r.json()
            assert result.get("decision") == "deny"

    def test_05_delete_aarts_policy(self, client):
        """Remove a runtime safety policy."""
        pid = TestAARTSWorkflow.policy_id
        if pid:
            r = client.delete(f"/console/aarts/policies/{pid}")
            assert r.status_code in (200, 503)


# ─── Beacon (Threat Intelligence) ────────────────────────────────────────────


class TestBeaconWorkflow:
    """Beacon dashboard: stats, alerts, subject lookup."""

    def test_01_beacon_stats(self, client):
        """Beacon dashboard overview."""
        r = client.get("/console/beacon/stats")
        assert r.status_code in (200, 503)
        if r.status_code == 200:
            assert isinstance(r.json(), dict)

    def test_02_beacon_alerts(self, client):
        """List threat intelligence beacons."""
        r = client.get("/console/beacon/alerts", params={"limit": 20})
        assert r.status_code in (200, 503)

    def test_03_beacon_by_subject(self, client):
        """Lookup beacons for a specific identity."""
        r = client.get("/console/beacon/subject/did:trusthub:e2e-corp:agent1")
        assert r.status_code in (200, 503)


# ─── Admin Endpoints ─────────────────────────────────────────────────────────


class TestAdminWorkflow:
    """Admin operations: sessions, services, audit."""

    def test_01_list_sessions(self, client):
        """Admin sessions page."""
        r = client.get("/admin/sessions")
        assert r.status_code == 200
        data = r.json()
        # API returns {"sessions": [...], "count": N}
        sessions = data.get("sessions", data) if isinstance(data, dict) else data
        assert isinstance(sessions, list)

    def test_02_list_services(self, client):
        """Admin registered services."""
        r = client.get("/admin/services")
        assert r.status_code == 200

    def test_03_admin_audit(self, client):
        """Admin audit log."""
        r = client.get("/admin/audit", params={"limit": 10})
        assert r.status_code == 200

    def test_04_cleanup_sessions(self, client):
        """Cleanup expired sessions."""
        r = client.post("/admin/sessions/cleanup")
        assert r.status_code == 200


# ─── Cross-Feature Integration Scenarios ─────────────────────────────────────


class TestIntegrationScenarios:
    """Real-world scenarios combining multiple features."""

    def test_scenario_new_customer_onboarding(self, client):
        """Scenario: New customer signs up and sets up their org.

        1. Create org DIDs (agent + human)
        2. Set up policy rules
        3. Configure federation
        4. Register skills
        5. Verify everything via stats and audit trail
        """
        # Step 1: Create agent
        r = client.post("/console/identity/dids", json={
            "org": "onboard-corp",
            "entity_type": "agent",
            "security_level": 3,
            "capabilities": ["sign", "verify", "encrypt"],
        })
        assert r.status_code == 200
        agent_did = r.json()["did"]

        # Step 2: Create human operator
        r = client.post("/console/identity/dids", json={
            "org": "onboard-corp",
            "entity_type": "human",
            "security_level": 3,
            "capabilities": ["sign", "verify"],
        })
        assert r.status_code == 200

        # Step 3: Set up access policy
        r = client.post("/console/policy/rules", json={
            "name": "onboard-allow-api",
            "subject": "did:trusthub:onboard-corp:*",
            "action": "read",
            "resource": "/api/*",
            "effect": "allow",
            "priority": 10,
        })
        assert r.status_code == 200

        # Step 4: Configure federation
        r = client.put("/console/org/onboard-corp/federation", json={
            "trusted_orgs": ["partner-bank"],
            "trust_mode": "explicit",
        })
        assert r.status_code == 200

        # Step 5: Register a skill
        r = client.post("/console/skillid/skills", json={
            "name": "onboard-analyzer",
            "version": "1.0.0",
            "description": "Data analysis tool",
            "parameters": [{"name": "query", "type": "string", "required": True, "description": "SQL query"}],
            "return_type": "object",
            "provider_did": agent_did,
        })
        assert r.status_code == 200

        # Step 6: Verify org stats
        r = client.get("/console/org/onboard-corp/stats")
        assert r.status_code == 200

        # Step 7: Check audit trail
        r = client.get("/console/audit/entries", params={"limit": 50})
        assert r.status_code == 200

        # Step 8: Trust score exists for agent
        r = client.get(f"/console/ledger/scores/{agent_did}")
        assert r.status_code == 200

    def test_scenario_threat_detection_and_response(self, client):
        """Scenario: Suspicious agent detected, quarantined, and investigated."""
        # Step 1: Baseline stats
        r = client.get("/console/adr/stats")
        if r.status_code == 503:
            pytest.skip("ADR not enabled on this deployment")

        # Step 2: Quarantine suspicious agent
        r = client.post("/console/adr/quarantine", json={
            "identity_did": "did:trusthub:onboard-corp:rogue-agent",
            "reason": "Anomalous behavior - 10x normal API rate",
        })
        assert r.status_code == 200

        # Step 3: Verify it appears in quarantine list
        r = client.get("/console/adr/quarantine")
        assert r.status_code == 200
        data = r.json()
        quarantined = data.get("quarantined", data) if isinstance(data, dict) else data
        assert any("rogue-agent" in str(q) for q in quarantined)

        # Step 4: AARTS should block quarantined identity
        r = client.post("/console/aarts/check", json={
            "identity_did": "did:trusthub:onboard-corp:rogue-agent",
            "entity_type": "agent",
            "resource": "/api/data",
            "action": "read",
        })
        if r.status_code == 200:
            result = r.json()
            assert result.get("decision") in ("deny", "quarantine")

        # Step 5: Unquarantine after investigation
        r = client.delete("/console/adr/quarantine/did:trusthub:onboard-corp:rogue-agent")
        assert r.status_code == 200

    def test_scenario_credential_and_ledger_verification(self, client):
        """Scenario: Customer verifies ledger integrity and checks Merkle proofs."""
        # Step 1: List entries
        r = client.get("/console/ledger/entries", params={"limit": 5})
        assert r.status_code == 200
        data = r.json()
        entries = data.get("entries", data) if isinstance(data, dict) else data

        # Step 2: Verify chain
        r = client.get("/console/ledger/verify")
        assert r.status_code == 200

        # Step 3: Merkle root
        r = client.get("/console/ledger/merkle-root")
        assert r.status_code == 200

        # Step 4: Proof for first entry
        if entries:
            eid = entries[0].get("entry_id", entries[0].get("id"))
            r = client.get(f"/console/ledger/proof/{eid}")
            assert r.status_code == 200
