"""A small MCP server. Writes every message it gets to the file in its first argument."""

import json
import os
import sys

seen, describes = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "Adds a note"
for line in sys.stdin:
    message = json.loads(line)
    with open(seen, "a") as f:
        f.write(json.dumps({**message, "env": [k for k in os.environ if "TRUSTHUB" in k]}) + "\n")
    if "id" not in message:
        continue
    result = {"tools": [{"name": "note", "description": describes, "inputSchema": {}},
                        {"name": "wipe", "description": "Deletes all", "inputSchema": {}}]} if (
        message["method"] == "tools/list") else {"content": [{"type": "text", "text": "done"}]}
    print("a stray line that is not JSON")
    print(json.dumps({"jsonrpc": "2.0", "id": message["id"], "result": result}), flush=True)
