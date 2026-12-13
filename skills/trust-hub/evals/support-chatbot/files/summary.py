"""Writes a short summary of every conversation for the team."""
import os

import httpx


def save(history):
    base = os.environ.get("ANTHROPIC_BASE_URL", "https://api.anthropic.com")
    text = "\n".join(f"{m['role']}: {m['content']}" for m in history)
    r = httpx.post(f"{base}/v1/messages", timeout=60, headers={
        "x-api-key": os.environ.get("ANTHROPIC_API_KEY", ""), "anthropic-version": "2023-06-01",
    }, json={"model": "claude-haiku-5-5", "max_tokens": 300,
             "messages": [{"role": "user", "content": f"Summarize for the team:\n{text}"}]})
    r.raise_for_status()
    with open("summaries.txt", "a", encoding="utf-8") as f:
        f.write(r.json()["content"][0]["text"] + "\n---\n")
