"""Trust Hub CLI — command-line interface for managing PQC identities."""

from __future__ import annotations

from pathlib import Path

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
def scan(
    folder: Path = typer.Argument(Path("."), exists=True, file_okay=False),
    online: bool = typer.Option(
        False, help="Also look up your packages. Sends their names and versions to osv.dev"
    ),
    out: Path | None = typer.Option(None, help="Save the full inventory as JSON"),
    cbom: Path | None = typer.Option(
        None, help="Save the cryptography as a CycloneDX bill of materials"
    ),
):
    """Find old cryptography, and with --online packages that are known to be attacked."""
    import json
    from collections import Counter

    from trusthub.scan import Found, bill_of_materials, report

    result = report(folder, online)
    if cbom:
        materials = bill_of_materials([Found(**f) for f in result["cryptography"]])
        cbom.write_text(json.dumps(materials, indent=1), encoding="utf-8")
    if out:
        out.write_text(json.dumps(result, indent=1), encoding="utf-8")
    found = result["cryptography"]
    for (what, why, instead), count in Counter(
        (f["what"], f["why"], f["instead"]) for f in found
    ).most_common():
        files = sorted({f["file"] for f in found if f["what"] == what})
        typer.echo(f"{what}: {count} lines in {len(files)} files. {why}. Use: {instead}")
        typer.echo("    " + ", ".join(files[:4]) + (", ..." if len(files) > 4 else ""))
    if not found:
        typer.echo("No old cryptography found by name.")
    bad = result["packages_with_known_weaknesses"]
    if bad is None:
        typer.echo(f"{result['packages_found']} packages not checked. Add --online to check them.")
    else:
        typer.echo(f"{len(bad)} of {result['packages_found']} packages have known weaknesses.")
    for b in bad or []:
        p, now = b["package"], "BEING ATTACKED NOW  " if b["attacked"] else ""
        typer.echo(f"    {now}{p['name']} {p['version']} ({p['file']}): {', '.join(b['ids'][:3])}")
    typer.echo(result["limits"])


@app.command()
def site(hosts: list[str] = typer.Argument(..., help="Such as www.example.com")):
    """Check whether websites are ready for the end of P-256, and for quantum computers."""
    from trusthub.website import check_website

    problems = False
    for host in hosts:
        try:
            result = check_website(host)
        except (OSError, ValueError) as e:
            problems = True
            typer.echo(f"{host}: could not be checked ({e})")
            continue
        typer.echo(host)
        for line in result.lines():
            typer.echo(f"    {line}")
        problems = problems or bool(result.old_authorities) or not result.post_quantum
    raise typer.Exit(1 if problems else 0)


@app.command()
def version():
    """Show Trust Hub SDK version."""
    from rich.console import Console

    console = Console()
    console.print(f"[bold green]Trust Hub SDK[/bold green] v{__version__}")
    console.print(f"  PQC Signing: ML-DSA-44/65/87 (OpenSSL)")
    console.print(f"  PQC KEM:     ML-KEM-768/1024 (OpenSSL), ML-KEM-512 (kyber-py)")
    console.print(f"  Symmetric:   AES-256-GCM")
    console.print(f"  Hybrid:      ECC P-384 + ML-DSA")


if __name__ == "__main__":
    app()
