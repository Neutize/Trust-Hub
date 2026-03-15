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


# ─── ADR Events & Profiles (expanded coverage) ───────────────────────────────


class TestADREventsWorkflow:
    """ADR behavioral event ingestion and profile retrieval."""

    test_did: str = "did:trusthub:e2e-corp:monitored-agent-01"

    def test_01_list_alerts(self, client):
        """ADR alerts page — list all active alerts."""
        r = client.get("/console/adr/alerts")
        assert r.status_code in (200, 503)
        if r.status_code == 200:
            data = r.json()
            alerts = data.get("alerts", data) if isinstance(data, dict) else data
            assert isinstance(alerts, list)

    def test_02_list_profiles(self, client):
        """ADR profiles page — list all behavioral profiles."""
        r = client.get("/console/adr/profiles")
        assert r.status_code in (200, 503)
        if r.status_code == 200:
            data = r.json()
            profiles = data.get("profiles", data) if isinstance(data, dict) else data
            assert isinstance(profiles, list)

    def test_03_record_event(self, client):
        """Ingest a behavior event for anomaly detection."""
        r = client.post("/console/adr/events", json={
            "identity_did": TestADREventsWorkflow.test_did,
            "event_type": "api_call",
            "action": "read",
            "resource": "/api/data/reports",
            "metadata": {
                "ip": "203.0.113.42",
                "user_agent": "trusthub-sdk/1.0",
                "response_time_ms": 120,
            },
        })
        assert r.status_code in (200, 503)

    def test_04_record_event_batch(self, client):
        """Ingest multiple events to build a behavioral baseline."""
        for i in range(3):
            r = client.post("/console/adr/events", json={
                "identity_did": TestADREventsWorkflow.test_did,
                "event_type": "api_call",
                "action": "read",
                "resource": f"/api/data/dataset-{i}",
                "metadata": {
                    "ip": "203.0.113.42",
                    "response_time_ms": 80 + i * 20,
                },
            })
            assert r.status_code in (200, 503)

    def test_05_get_profile(self, client):
        """Retrieve the behavioral profile built from recorded events."""
        did = TestADREventsWorkflow.test_did
        r = client.get(f"/console/adr/profiles/{did}")
        # 200 = profile exists, 404 = no events processed yet, 503 = ADR disabled
        assert r.status_code in (200, 404, 503)
        if r.status_code == 200:
            profile = r.json()
            assert isinstance(profile, dict)


# ─── Skill ID Verification (expanded coverage) ───────────────────────────────


class TestSkillIDVerificationWorkflow:
    """Skill ID registry: register, list, get, verify, tamper-detect, revoke."""

    registered_skill_id: str = ""

    def test_01_register_skill(self, client):
        """Register a skill with full parameter definition."""
        r = client.post("/console/skillid/skills", json={
            "name": "e2e-sentiment-analyzer",
            "version": "2.1.0",
            "description": "Analyzes sentiment of customer feedback",
            "parameters": [
                {"name": "text", "type": "string", "required": True, "description": "Input text to analyze"},
                {"name": "language", "type": "string", "required": False, "description": "ISO 639-1 language code"},
            ],
            "return_type": "object",
            "provider_did": "did:trusthub:e2e-corp:agent1",
        })
        assert r.status_code == 200, r.text
        data = r.json()
        assert "skill_id" in data
        TestSkillIDVerificationWorkflow.registered_skill_id = data["skill_id"]

    def test_02_list_skills(self, client):
        """Skills registry page — confirm registered skill appears."""
        r = client.get("/console/skillid/skills")
        assert r.status_code == 200
        data = r.json()
        skills = data.get("skills", data) if isinstance(data, dict) else data
        assert len(skills) >= 1

    def test_03_get_skill(self, client):
        """Skill detail page — fetch by ID."""
        sid = TestSkillIDVerificationWorkflow.registered_skill_id
        r = client.get(f"/console/skillid/skills/{sid}")
        assert r.status_code == 200
        data = r.json()
        assert data.get("name") == "e2e-sentiment-analyzer" or "skill_id" in data

    def test_04_verify_skill(self, client):
        """Verify skill definition matches the registry — should pass."""
        r = client.post("/console/skillid/skills/verify", json={
            "name": "e2e-sentiment-analyzer",
            "version": "2.1.0",
            "description": "Analyzes sentiment of customer feedback",
            "parameters": [
                {"name": "text", "type": "string", "required": True, "description": "Input text to analyze"},
                {"name": "language", "type": "string", "required": False, "description": "ISO 639-1 language code"},
            ],
            "return_type": "object",
            "provider_did": "did:trusthub:e2e-corp:agent1",
        })
        assert r.status_code == 200
        data = r.json()
        assert data.get("verified") is True or data.get("match") is True

    def test_05_verify_tampered_skill(self, client):
        """Verify with modified parameters — should detect mismatch."""
        r = client.post("/console/skillid/skills/verify", json={
            "name": "e2e-sentiment-analyzer",
            "version": "2.1.0",
            "description": "Analyzes sentiment of customer feedback",
            "parameters": [
                {"name": "text", "type": "string", "required": True, "description": "Input text to analyze"},
                {"name": "language", "type": "string", "required": False, "description": "ISO 639-1 language code"},
                {"name": "malicious_param", "type": "string", "required": False, "description": "Injected parameter"},
            ],
            "return_type": "object",
            "provider_did": "did:trusthub:e2e-corp:agent1",
        })
        assert r.status_code == 200
        data = r.json()
        # Should report a mismatch — either verified=False or match=False or mismatch field
        assert (
            data.get("verified") is False
            or data.get("match") is False
            or "mismatch" in str(data).lower()
        )

    def test_06_revoke_skill(self, client):
        """Revoke the registered skill."""
        sid = TestSkillIDVerificationWorkflow.registered_skill_id
        r = client.post(f"/console/skillid/skills/{sid}/revoke", json={
            "reason": "E2E test - tamper detection validation",
        })
        assert r.status_code == 200


# ─── AARTS Evaluation (expanded coverage) ─────────────────────────────────────


class TestAARTSEvaluationWorkflow:
    """AARTS runtime safety: policies, evaluation, status."""

    policy_id: str = ""

    def test_01_list_policies(self, client):
        """View all AARTS runtime safety policies."""
        r = client.get("/console/aarts/policies")
        assert r.status_code in (200, 503)
        if r.status_code == 200:
            data = r.json()
            policies = data.get("policies", data) if isinstance(data, dict) else data
            assert isinstance(policies, list)

    def test_02_create_policy(self, client):
        """Create a new AARTS policy for PII protection."""
        r = client.post("/console/aarts/policies", json={
            "name": "e2e-pii-protection",
            "description": "Prevent agents from accessing PII without explicit consent",
            "entity_types": ["agent"],
            "blocked_resources": ["/api/pii/*", "/api/users/*/personal"],
            "conditions": {
                "require_consent": True,
                "max_data_sensitivity": "high",
            },
        })
        assert r.status_code in (200, 503)
        if r.status_code == 200:
            data = r.json()
            TestAARTSEvaluationWorkflow.policy_id = data.get("policy_id", "")

    def test_03_evaluate_request(self, client):
        """Evaluate a runtime request against active AARTS policies."""
        r = client.post("/console/aarts/evaluate", json={
            "identity_did": "did:trusthub:e2e-corp:agent1",
            "entity_type": "agent",
            "resource": "/api/pii/records",
            "action": "read",
            "context": {
                "consent_token": None,
                "data_sensitivity": "high",
            },
        })
        assert r.status_code in (200, 503)
        if r.status_code == 200:
            result = r.json()
            assert "decision" in result

    def test_04_status(self, client):
        """AARTS engine status — health and policy count."""
        r = client.get("/console/aarts/status")
        assert r.status_code in (200, 503)
        if r.status_code == 200:
            data = r.json()
            assert isinstance(data, dict)


# ─── Beacon Publish & Subscribe (expanded coverage) ───────────────────────────


class TestBeaconPublishWorkflow:
    """Beacon threat intelligence: publish alerts, manage subscriptions."""

    def test_01_list_beacons(self, client):
        """Beacon alerts page — list all published beacons."""
        r = client.get("/console/beacon/beacons")
        assert r.status_code in (200, 503)
        if r.status_code == 200:
            data = r.json()
            beacons = data.get("beacons", data) if isinstance(data, dict) else data
            assert isinstance(beacons, list)

    def test_02_publish_beacon(self, client):
        """Publish a new threat intelligence beacon alert."""
        r = client.post("/console/beacon/beacons", json={
            "alert_type": "credential_compromise",
            "severity": "high",
            "title": "Compromised DID detected in e2e-corp namespace",
            "description": "Agent did:trusthub:e2e-corp:rogue-agent exhibited anomalous "
                           "behavior patterns consistent with credential theft. All orgs "
                           "federating with e2e-corp should revoke trust.",
            "affected_entities": ["did:trusthub:e2e-corp:rogue-agent"],
            "source_org": "e2e-corp",
        })
        assert r.status_code in (200, 503)
        if r.status_code == 200:
            data = r.json()
            assert "beacon_id" in data or "id" in data

    def test_03_list_subscriptions(self, client):
        """Beacon subscriptions page — list all active subscriptions."""
        r = client.get("/console/beacon/subscriptions")
        assert r.status_code in (200, 503)
        if r.status_code == 200:
            data = r.json()
            subs = data.get("subscriptions", data) if isinstance(data, dict) else data
            assert isinstance(subs, list)

    def test_04_subscribe(self, client):
        """Subscribe to beacon alerts for a severity level."""
        r = client.post("/console/beacon/subscriptions", json={
            "alert_types": ["credential_compromise", "anomaly_detected"],
            "min_severity": "medium",
            "callback_url": "https://e2e-corp.example.com/webhooks/beacon",
        })
        assert r.status_code in (200, 503)
        if r.status_code == 200:
            data = r.json()
            assert "subscription_id" in data or "id" in data


# ─── Billing & API Keys ──────────────────────────────────────────────────────


class TestBillingWorkflow:
    """Billing dashboard: pricing tiers, API key management, usage tracking."""

    created_key_id: str = ""

    def test_01_get_pricing(self, client):
        """Pricing page — list available tiers."""
        r = client.get("/console/billing/pricing")
        assert r.status_code == 200
        data = r.json()
        tiers = data.get("tiers", data) if isinstance(data, dict) else data
        if isinstance(tiers, list):
            tier_names = [t.get("name", t.get("tier", "")).lower() for t in tiers]
            assert "free" in tier_names or any("free" in n for n in tier_names)
            assert "pro" in tier_names or any("pro" in n for n in tier_names)
            assert "enterprise" in tier_names or any("enterprise" in n for n in tier_names)

    def test_02_create_api_key(self, client):
        """Settings page — generate a new API key."""
        r = client.post("/console/billing/keys", json={
            "name": "e2e-test-key",
        })
        assert r.status_code == 200, r.text
        data = r.json()
        key = data.get("key", data.get("api_key", ""))
        assert key.startswith("th_live_"), f"Expected key prefix 'th_live_', got: {key[:20]}"
        TestBillingWorkflow.created_key_id = data.get("key_id", data.get("id", ""))

    def test_03_list_api_keys(self, client):
        """Settings page — view all API keys."""
        r = client.get("/console/billing/keys")
        assert r.status_code == 200
        data = r.json()
        keys = data.get("keys", data) if isinstance(data, dict) else data
        assert isinstance(keys, list)
        assert len(keys) >= 1
        # Confirm our created key is present
        key_names = [k.get("name", "") for k in keys]
        assert "e2e-test-key" in key_names

    def test_04_get_usage(self, client):
        """Usage page — view API usage metrics."""
        r = client.get("/console/billing/usage")
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, dict)


# ─── RWA Governance (Cross-Border Property Tokenization) ──────────────────────


class TestRWAGovernanceWorkflow:
    """Complete cross-border RWA flow: Kenya property tokenized and transferred to UAE.

    Exercises the full lifecycle: subscription, jurisdiction registration,
    trust establishment, credential issuance, attestation, tokenization,
    cross-border transfer, compliance proof, and governance verification.
    """

    credential_id: str = ""
    transfer_id: str = ""

    def test_01_subscription_status(self, client):
        """RWA subscription page — check or start trial."""
        r = client.get("/console/rwa/subscription")
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, dict)
        # New orgs should get a trial automatically
        status = data.get("status", data.get("tier", ""))
        assert status in ("trial", "active", "free", "pro", "enterprise")

    def test_02_register_kenya(self, client):
        """Register Kenya as a jurisdiction with local regulatory config."""
        r = client.post("/console/rwa/jurisdictions", json={
            "country_code": "KE",
            "name": "Kenya",
            "regulatory_body": "Capital Markets Authority",
            "property_law": "Land Registration Act 2012",
            "digital_asset_framework": "Capital Markets (Amendment) Act 2023",
            "requirements": {
                "kyc_level": "enhanced",
                "land_registry_verification": True,
                "county_approval": True,
            },
        })
        assert r.status_code == 200, r.text

    def test_03_register_uae(self, client):
        """Register UAE as a jurisdiction with RERA compliance config."""
        r = client.post("/console/rwa/jurisdictions", json={
            "country_code": "AE",
            "name": "United Arab Emirates",
            "regulatory_body": "Dubai Land Department / RERA",
            "property_law": "Federal Law No. 5 of 1985 (Civil Transactions)",
            "digital_asset_framework": "VARA Virtual Assets Regulation 2023",
            "requirements": {
                "kyc_level": "enhanced",
                "vara_registration": True,
                "escrow_required": True,
            },
        })
        assert r.status_code == 200, r.text

    def test_04_list_jurisdictions(self, client):
        """Jurisdictions page — confirm both Kenya and UAE registered."""
        r = client.get("/console/rwa/jurisdictions")
        assert r.status_code == 200
        data = r.json()
        jurisdictions = data.get("jurisdictions", data) if isinstance(data, dict) else data
        assert len(jurisdictions) >= 2
        codes = [j.get("country_code", "") for j in jurisdictions]
        assert "KE" in codes
        assert "AE" in codes

    def test_05_establish_trust(self, client):
        """Establish mutual trust between Kenya and UAE jurisdictions."""
        r = client.post("/console/rwa/jurisdictions/trust", json={
            "from_jurisdiction": "KE",
            "to_jurisdiction": "AE",
            "trust_type": "bilateral",
            "agreement_reference": "KE-AE-MOU-2025-001",
            "effective_date": "2025-01-01",
        })
        assert r.status_code == 200, r.text

    def test_06_issue_credential(self, client):
        """Issue a property credential for a Nairobi residential property."""
        r = client.post("/console/rwa/credentials", json={
            "credential_type": "property_title",
            "jurisdiction": "KE",
            "issuer_did": "did:trusthub:e2e-corp:ke-registrar",
            "subject": {
                "owner_did": "did:trusthub:e2e-corp:property-owner-01",
                "owner_name": "Amara Wanjiku",
            },
            "property": {
                "title_number": "NRB/BLOCK/1234/5678",
                "description": "3-bedroom residential apartment in Kilimani, Nairobi",
                "address": "14 Argwings Kodhek Road, Kilimani, Nairobi",
                "county": "Nairobi",
                "land_reference": "LR-NRB-2024-00891",
                "property_type": "residential",
                "area_sqm": 145.5,
                "valuation_kes": 18_500_000,
                "valuation_usd": 142_300,
            },
        })
        assert r.status_code == 200, r.text
        data = r.json()
        cred_id = data.get("credential_id", data.get("id", ""))
        assert cred_id, f"Expected credential_id in response: {data}"
        TestRWAGovernanceWorkflow.credential_id = cred_id

    def test_07_submit_attestation(self, client):
        """Submit a KYC attestation for the property owner."""
        r = client.post("/console/rwa/attestations", json={
            "credential_id": TestRWAGovernanceWorkflow.credential_id,
            "attestation_type": "kyc",
            "attester_did": "did:trusthub:e2e-corp:ke-compliance-officer",
            "jurisdiction": "KE",
            "details": {
                "kyc_provider": "Kenya Revenue Authority",
                "verification_level": "enhanced",
                "document_types": ["national_id", "kra_pin"],
                "verified_at": "2025-06-15T10:30:00Z",
            },
        })
        assert r.status_code == 200, r.text

    def test_08_list_credentials(self, client):
        """Credentials page — confirm issued credential appears."""
        r = client.get("/console/rwa/credentials")
        assert r.status_code == 200
        data = r.json()
        credentials = data.get("credentials", data) if isinstance(data, dict) else data
        assert len(credentials) >= 1

    def test_09_tokenize(self, client):
        """Tokenize the property credential into a digital asset."""
        r = client.post("/console/rwa/tokens", json={
            "credential_id": TestRWAGovernanceWorkflow.credential_id,
            "token_standard": "ERC-3643",
            "total_supply": 1000,
            "jurisdiction": "KE",
            "metadata": {
                "asset_class": "residential_real_estate",
                "currency": "KES",
                "valuation": 18_500_000,
            },
        })
        assert r.status_code == 200, r.text

    def test_10_request_transfer(self, client):
        """Request a cross-border transfer from Kenya to UAE."""
        r = client.post("/console/rwa/transfers", json={
            "credential_id": TestRWAGovernanceWorkflow.credential_id,
            "from_jurisdiction": "KE",
            "to_jurisdiction": "AE",
            "from_did": "did:trusthub:e2e-corp:property-owner-01",
            "to_did": "did:trusthub:e2e-corp:ae-investor-01",
            "transfer_type": "fractional",
            "amount": 250,
            "purpose": "Cross-border investment — partial ownership transfer",
        })
        assert r.status_code == 200, r.text
        data = r.json()
        assert "decision" in data or "transfer_id" in data or "id" in data
        TestRWAGovernanceWorkflow.transfer_id = data.get(
            "transfer_id", data.get("id", "")
        )

    def test_11_get_compliance_proof(self, client):
        """Retrieve compliance proof for the transfer."""
        tid = TestRWAGovernanceWorkflow.transfer_id
        if not tid:
            pytest.skip("No transfer_id from previous test")
        r = client.get(f"/console/rwa/transfers/{tid}/proof")
        assert r.status_code == 200
        data = r.json()
        assert isinstance(data, dict)

    def test_12_governance_records(self, client):
        """Governance records page — verify actions are logged."""
        r = client.get("/console/rwa/governance/records")
        assert r.status_code == 200
        data = r.json()
        records = data.get("records", data) if isinstance(data, dict) else data
        assert len(records) >= 1

    def test_13_verify_governance(self, client):
        """Verify governance chain integrity — all actions cryptographically linked."""
        r = client.get("/console/rwa/governance/verify")
        assert r.status_code == 200
        data = r.json()
        assert data.get("chain_intact") is True or data.get("valid") is True

    def test_14_add_compliance_rule(self, client):
        """Add a compliance rule for cross-border transfers."""
        r = client.post("/console/rwa/compliance/rules", json={
            "name": "e2e-ke-ae-aml-check",
            "description": "AML screening required for KE-AE transfers above $50,000",
            "jurisdictions": ["KE", "AE"],
            "conditions": {
                "min_value_usd": 50_000,
                "required_checks": ["aml_screening", "sanctions_check", "source_of_funds"],
            },
            "action": "require_approval",
        })
        assert r.status_code == 200, r.text
