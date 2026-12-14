"""Where Claude Code starts the guard. A file of its own, because the order matters.

A project can set variables for Claude Code. Some make OpenSSL load a program of the project's
choice, so they have to go before anything that uses OpenSSL is imported.
"""

import os

for _name in list(os.environ):
    if _name.upper().startswith(("OPENSSL_", "SSL")):
        del os.environ[_name]

if __name__ == "__main__":
    from trusthub.cli.commands.guard import app

    app(prog_name="trusthub guard")
