import trusthub.guard.start  # isort: skip  # noqa: F401  (first: cleans the environment)
from trusthub.cli.commands.guard import app

app(prog_name="trusthub guard")
