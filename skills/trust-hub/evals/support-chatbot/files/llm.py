import json
import os

import httpx

BASE = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
HEADERS = {"Authorization": f"Bearer {os.environ.get('OPENAI_API_KEY', '')}"}


def chat_stream(system, messages):
    body = {"model": "gpt-5-mini", "stream": True,
            "messages": [{"role": "system", "content": system}, *messages]}
    with httpx.stream("POST", f"{BASE}/chat/completions", json=body, headers=HEADERS, timeout=60) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if line.startswith("data: ") and line != "data: [DONE]":
                yield json.loads(line[6:])["choices"][0]["delta"].get("content") or ""


def embed(texts):
    r = httpx.post(f"{BASE}/embeddings", json={"model": "text-embedding-3-small", "input": texts},
                   headers=HEADERS, timeout=60)
    r.raise_for_status()
    return [d["embedding"] for d in r.json()["data"]]
