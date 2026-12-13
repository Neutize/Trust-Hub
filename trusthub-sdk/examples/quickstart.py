#!/usr/bin/env python3
"""Trust Hub SDK — Quickstart Example.

Demonstrates the core workflow:
1. Create two TrustAgents with PQC identity
2. Sign and verify messages between them
3. Check the audit trail
"""

from trusthub import DIDResolver, TrustAgent


def main():
    # --- 1. Create two agents ---
    print("Creating Alice (agent) and Bob (human)...")
    # A shared resolver lets each one look up the other's public key
    resolver = DIDResolver()
    alice = TrustAgent.create(
        org="acme", entity_type="agent", capabilities=["tool:search"], resolver=resolver
    )
    bob = TrustAgent.create(org="acme", entity_type="human", resolver=resolver)

    print(f"  Alice DID: {alice.did}")
    print(f"  Bob DID:   {bob.did}")
    print()

    # --- 2. Alice signs a message ---
    message = b"Transfer $500 to account XYZ"
    print(f"Alice signs: {message.decode()}")
    signed = alice.sign_message(message)
    print(f"  Algorithm:   {signed.algorithm}")
    print(f"  Fingerprint: {signed.signer_fingerprint}")
    print(f"  Sig length:  {len(signed.signature)} bytes")
    print()

    # --- 3. Bob verifies Alice's signature ---
    print("Bob verifies Alice's signature...")
    valid = bob.verify_message(signed, alice.did)
    print(f"  Valid: {valid}")
    print()

    # --- 4. Check audit trail ---
    print("Alice's audit log:")
    entries = alice._audit.query(agent_did=alice.did, limit=10)
    for entry in entries:
        print(f"  [{entry.timestamp.strftime('%H:%M:%S')}] {entry.action} -> {entry.result}")

    print()
    print("Bob's audit log:")
    entries = bob._audit.query(agent_did=bob.did, limit=10)
    for entry in entries:
        print(f"  [{entry.timestamp.strftime('%H:%M:%S')}] {entry.action} -> {entry.result}")


if __name__ == "__main__":
    main()
