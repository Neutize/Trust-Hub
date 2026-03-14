"""CLI commands for key management."""

from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(no_args_is_help=True)
console = Console()


@app.command("list")
def list_keys():
    """List all stored keys (no secret material shown)."""
    from trusthub.keystore.store import KeyStore

    try:
        store = KeyStore()
        if not store.is_initialized:
            console.print("[yellow]Keystore not initialized. Run 'trusthub init' first.[/yellow]")
            return
        keys = store.list_keys()
        table = Table(title="Stored Keys")
        table.add_column("DID", style="cyan")
        table.add_column("Algorithm")
        table.add_column("Level")
        table.add_column("Status", style="green")
        for k in keys:
            table.add_row(k.did, k.algorithm, str(k.security_level), k.status)
        console.print(table)
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
