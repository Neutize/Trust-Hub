#!/usr/bin/env python3
"""Trust Hub SDK — Two-Agent Secure Handshake Example.

Demonstrates the PQuAKE (Post-Quantum Authenticated Key Exchange) protocol:
1. Two agents perform a 4-step handshake
2. Derive shared session keys via ML-KEM + HKDF
3. Exchange encrypted messages over the secure channel
"""

from trusthub import DIDResolver, TrustAgent
from trusthub.transport.secure_mcp import perform_local_handshake


def main():
    # --- 1. Create agents ---
    print("Creating agents...")
    resolver = DIDResolver()
    alice = TrustAgent.create(org="acme", entity_type="agent", resolver=resolver)
    bob = TrustAgent.create(org="acme", entity_type="agent", resolver=resolver)
    print(f"  Alice: {alice.did[:50]}...")
    print(f"  Bob:   {bob.did[:50]}...")
    print()

    # --- 2. Perform PQuAKE handshake ---
    print("Performing PQuAKE handshake (ML-KEM-768, NIST Level 3)...")
    alice_session, bob_session = perform_local_handshake(
        alice, bob, security_level=3, resolver=resolver
    )
    assert alice_session.peer_verified and bob_session.peer_verified
    print(f"  Session ID: {alice_session.session_id}")
    print(f"  Encryption: AES-256-GCM with ML-KEM derived keys")
    print()

    # --- 3. Exchange encrypted messages ---
    messages = [
        (alice_session, bob_session, b"Hello Bob, I need access to the payment API"),
        (bob_session, alice_session, b"Access granted. Here is your token: PQ-TKN-9283"),
        (alice_session, bob_session, b'{"tool": "payment_api", "action": "transfer", "amount": 1000}'),
    ]

    print("Encrypted communication:")
    for sender, receiver, plaintext in messages:
        encrypted = sender.encrypt(plaintext)
        decrypted = receiver.decrypt(encrypted)

        assert decrypted == plaintext
        print(f"  [{sender.local_did[:30]}...] -> {plaintext.decode()}")
        print(f"    Encrypted size: {len(encrypted)} bytes (vs {len(plaintext)} plaintext)")

    # --- 4. Demonstrate security level 5 ---
    print()
    print("Performing PQuAKE handshake at NIST Level 5 (ML-KEM-1024)...")
    s1, s2 = perform_local_handshake(alice, bob, security_level=5, resolver=resolver)
    encrypted = s1.encrypt(b"Top secret data")
    decrypted = s2.decrypt(encrypted)
    print(f"  Level 5 handshake successful!")
    print(f"  Session ID: {s1.session_id}")
    print(f"  Decrypted:  {decrypted.decode()}")


if __name__ == "__main__":
    main()
