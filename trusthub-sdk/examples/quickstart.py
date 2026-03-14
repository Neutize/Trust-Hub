#!/usr/bin/env python3
"""Trust Hub SDK — Quickstart Example.

Demonstrates the core workflow:
1. Create two TrustAgents with PQC identity
2. Sign and verify messages between them
3. Check the audit trail
"""

from trusthub import TrustAgent


def main():
    # --- 1. Create two agents ---
    print("Creating Alice (agent) and Bob (human)...")
    alice = TrustAgent.create(org="acme", entity_type="agent", capabilities=["tool:search"])
    bob = TrustAgent.create(org="acme", entity_type="human")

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
    # First, Bob needs to know Alice's DID document.
    # In production, this would come from a registry or direct exchange.
    bob._resolver.register(alice.did_document)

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
