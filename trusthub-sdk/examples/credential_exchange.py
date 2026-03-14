"""Credential Exchange Example — W3C Verifiable Credential lifecycle.

Demonstrates issuing, holding, presenting, and verifying W3C VCs
using post-quantum cryptography.
"""

from pathlib import Path
from tempfile import mkdtemp

from trusthub.agent.trust_agent import TrustAgent
from trusthub.constants import MLDSALevel
from trusthub.credentials.holder import CredentialHolder
from trusthub.credentials.issuer import CredentialIssuer
from trusthub.credentials.verifier import CredentialVerifier
from trusthub.crypto.signing import PQCSigner
from trusthub.identity.resolver import DIDResolver


def main():
    tmp = Path(mkdtemp())
    resolver = DIDResolver()
    signer = PQCSigner(MLDSALevel.LEVEL_3)
    keypair = signer.generate_keypair()

    # Create agents
    issuer_agent = TrustAgent.create(
        org="acme", entity_type="human", resolver=resolver,
        audit_path=tmp / "audit.db",
    )
    holder_agent = TrustAgent.create(
        org="acme", entity_type="agent", resolver=resolver,
        audit_path=tmp / "audit.db",
    )

    print(f"Issuer DID: {issuer_agent.did}")
    print(f"Holder DID: {holder_agent.did}")

    # 1. Issue a credential
    ci = CredentialIssuer(signer=signer, keypair=keypair)
    credential = ci.issue(
        issuer_did=issuer_agent.did,
        subject_did=holder_agent.did,
        credential_types=["VerifiableCredential", "AgentCapability"],
        claims={"capability": "tool:search", "level": "advanced"},
    )
    print(f"\n[+] Issued credential: {credential.id}")
    print(f"    Types: {credential.type}")

    # 2. Holder stores the credential
    holder = CredentialHolder(holder_did=holder_agent.did)
    holder.store(credential)
    print(f"[+] Holder stored credential")

    # 3. Holder creates a presentation
    presentation = holder.create_presentation(
        credential_ids=[credential.id],
        signer=signer,
        keypair=keypair,
    )
    print(f"[+] Created presentation: {presentation.id}")
    print(f"    Credentials: {len(presentation.verifiable_credential)}")

    # 4. Verifier checks the credential
    verifier = CredentialVerifier(resolver=resolver, signer=signer)
    try:
        valid = verifier.verify(credential)
        print(f"\n[+] Credential verification: {'VALID' if valid else 'INVALID'}")
    except Exception as e:
        print(f"\n[-] Verification failed: {e}")

    # 5. Verify the presentation
    result = verifier.verify_presentation(presentation)
    print(f"[+] Presentation verification: {'VALID' if result['valid'] else 'INVALID'}")

    print("\nDone!")


if __name__ == "__main__":
    main()
