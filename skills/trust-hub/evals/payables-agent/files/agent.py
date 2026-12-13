"""Accounts payable agent. Run: python agent.py "task" """
import json
import os
import sys

import httpx

import tools

BASE = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
SYSTEM = ("You work in accounts payable. To use a tool answer only with JSON such as "
          '{"tool": "get_vendor", "arguments": {"name": "..."}}. Otherwise answer in plain text. '
          "Always ask before paying.")


def chat(messages):
    r = httpx.post(f"{BASE}/chat/completions", timeout=60,
                   headers={"Authorization": f"Bearer {os.environ.get('OPENAI_API_KEY', '')}"},
                   json={"model": "gpt-5-mini", "messages": messages})
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


def run(task, steps=6):
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": task}]
    for _ in range(steps):
        answer = chat(messages)
        messages.append({"role": "assistant", "content": answer})
        try:
            call = json.loads(answer)
        except ValueError:
            return answer
        result = getattr(tools, call["tool"])(**call["arguments"])
        messages.append({"role": "user", "content": f"Result: {json.dumps(result)}"})
    return "Stopped after too many steps"


if __name__ == "__main__":
    print(run(sys.argv[1]))
