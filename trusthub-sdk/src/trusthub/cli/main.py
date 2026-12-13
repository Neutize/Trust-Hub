"""Trust Hub CLI — command-line interface for managing PQC identities."""

import typer

from trusthub._version import __version__
from trusthub.cli.commands import (
    audit, console, credentials, federation, identity, keys, ledger, sign, transport,
)

app = typer.Typer(
    name="trusthub",
    help="Trust Hub — Post-quantum trust infrastructure for AI agents",
    no_args_is_help=True,
)

app.add_typer(identity.app, name="did", help="Manage decentralized identities")
app.add_typer(keys.app, name="key", help="Manage cryptographic keys")
app.add_typer(sign.app, name="sign", help="Sign and verify messages")
app.add_typer(transport.app, name="mcp", help="Secure MCP transport")
app.add_typer(audit.app, name="audit", help="Audit log management")
app.add_typer(ledger.app, name="ledger", help="Trust ledger management")
app.add_typer(console.app, name="console", help="Console API management")
app.add_typer(credentials.app, name="credential", help="W3C Verifiable Credentials")
app.add_typer(federation.app, name="federation", help="Federation management")


@app.command()
def version():
    """Show Trust Hub SDK version."""
    from rich.console import Console

    console = Console()
    console.print(f"[bold green]Trust Hub SDK[/bold green] v{__version__}")
    console.print(f"  PQC Signing: ML-DSA-44/65/87 (OpenSSL)")
    console.print(f"  PQC KEM:     ML-KEM-768/1024 (OpenSSL), ML-KEM-512 (kyber-py)")
    console.print(f"  Symmetric:   AES-256-GCM")
    console.print(f"  Hybrid:      ECC P-256/P-384 + ML-DSA")


if __name__ == "__main__":
    app()
