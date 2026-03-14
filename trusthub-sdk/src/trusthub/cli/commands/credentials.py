"""CLI commands for W3C Verifiable Credential management."""

from __future__ import annotations

import json

import typer
from rich.console import Console
from rich.table import Table

from trusthub.constants import MLDSALevel

app = typer.Typer(no_args_is_help=True)
console = Console()


@app.command("issue")
def issue(
    issuer_org: str = typer.Option(..., help="Issuer organization"),
    subject_org: str = typer.Option(..., help="Subject organization"),
    credential_type: str = typer.Option("AgentCapability", help="Credential type"),
    claims: str = typer.Option("{}", help="JSON claims"),
    audit_path: str = typer.Option("audit.db", help="Audit DB path"),
):
    """Issue a W3C Verifiable Credential."""
    from pathlib import Path

    from trusthub.agent.trust_agent import TrustAgent
    from trusthub.credentials.issuer import CredentialIssuer
    from trusthub.crypto.signing import PQCSigner
    from trusthub.identity.resolver import DIDResolver

    resolver = DIDResolver()
    signer = PQCSigner(MLDSALevel.LEVEL_3)
    keypair = signer.generate_keypair()

    issuer = TrustAgent.create(
        org=issuer_org, entity_type="human", resolver=resolver,
        audit_path=Path(audit_path),
    )
    subject = TrustAgent.create(
        org=subject_org, entity_type="agent", resolver=resolver,
        audit_path=Path(audit_path),
    )

    ci = CredentialIssuer(signer=signer, keypair=keypair)
    cred = ci.issue(
        issuer_did=issuer.did,
        subject_did=subject.did,
        credential_types=["VerifiableCredential", credential_type],
        claims=json.loads(claims),
    )

    console.print(f"[green]Credential issued:[/green] {cred.id}")
    console.print(f"  Issuer:  {cred.issuer}")
    console.print(f"  Subject: {cred.credential_subject['id']}")
    console.print(f"  Type:    {', '.join(cred.type)}")


@app.command("verify")
def verify(
    credential_file: str = typer.Argument(..., help="JSON file containing credential"),
):
    """Verify a W3C Verifiable Credential from a JSON file."""
    from trusthub.credentials.models import W3CVerifiableCredential

    with open(credential_file) as f:
        data = json.load(f)

    cred = W3CVerifiableCredential(**data)
    if cred.proof:
        console.print(f"[green]Credential has proof[/green]")
        console.print(f"  Type:   {cred.proof.type}")
        console.print(f"  Method: {cred.proof.verification_method}")
    else:
        console.print(f"[yellow]Credential has no proof attached[/yellow]")

    console.print(f"  ID:      {cred.id}")
    console.print(f"  Status:  {cred.status}")


@app.command("list")
def list_creds(
    holder_did: str = typer.Option(None, help="Filter by holder DID"),
):
    """List credentials (placeholder — requires running gateway)."""
    console.print("[dim]Connect to a running gateway to list credentials.[/dim]")
    console.print("Use: trusthub console ledger list")
