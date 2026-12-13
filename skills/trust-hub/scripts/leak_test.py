"""Run an app against a fake AI model and fail if planted values are sent to it.

    python leak_test.py --plant "219-09-9999" --plant "Halden Marine" -- python app.py

The fake model speaks the OpenAI and Anthropic chat formats, including streaming, OpenAI's
responses format, and embeddings. It repeats the last message back, so restoring can be
checked as well. It needs only Python, listens on this computer and stores nothing unless
you pass --save.

Exit code: 0 nothing planted was sent, 1 something was, 2 the app sent nothing at all.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

requests: list[tuple[str, str]] = []


def text_of(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, dict):
        return text_of(content.get("text") or content.get("content") or "")
    return " ".join(map(text_of, content or []))


class FakeModel(BaseHTTPRequestHandler):
    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode("utf-8", "replace")
        requests.append((self.path, raw))
        try:
            body = json.loads(raw)
        except ValueError:
            body = {}
        if not isinstance(body, dict):
            body = {}
        turns = body.get("messages") or body.get("input") or ""
        last = turns[-1] if isinstance(turns, list) and turns else turns
        answer, model = text_of(last) or "ok", body.get("model", "fake")
        if self.path.endswith("/embeddings"):
            count = len(body["input"]) if isinstance(body.get("input"), list) else 1
            reply = {"object": "list", "model": model, "usage": {"prompt_tokens": 1, "total_tokens": 1},
                     "data": [{"object": "embedding", "index": i, "embedding": [0.0] * 8}
                              for i in range(count)]}
        elif self.path.endswith("/messages"):
            reply = {"id": "msg_fake", "type": "message", "role": "assistant", "model": model,
                     "content": [{"type": "text", "text": answer}], "stop_reason": "end_turn",
                     "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1}}
        elif self.path.endswith("/responses"):
            reply = {"id": "resp_fake", "object": "response", "created_at": 0, "status": "completed",
                     "model": model, "parallel_tool_calls": False, "tool_choice": "auto", "tools": [],
                     "output": [{"id": "msg_fake", "type": "message", "role": "assistant",
                                 "status": "completed", "content": [
                                     {"type": "output_text", "text": answer, "annotations": []}]}]}
        else:
            reply = {"id": "chat_fake", "object": "chat.completion", "created": 0, "model": model,
                     "choices": [{"index": 0, "finish_reason": "stop",
                                  "message": {"role": "assistant", "content": answer}}],
                     "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}}
        if body.get("stream"):
            self.send("text/event-stream", self.events(reply, answer))
        else:
            self.send("application/json", json.dumps(reply))

    def events(self, reply, answer):
        pieces = [answer[i:i + 7] for i in range(0, len(answer), 7)]  # splits codes on purpose
        if self.path.endswith("/messages"):
            start = {**reply, "content": [], "stop_reason": None}
            events = [{"type": "message_start", "message": start},
                      {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}},
                      *({"type": "content_block_delta", "index": 0,
                         "delta": {"type": "text_delta", "text": p}} for p in pieces),
                      {"type": "content_block_stop", "index": 0},
                      {"type": "message_delta", "delta": {"stop_reason": "end_turn", "stop_sequence": None},
                       "usage": {"output_tokens": 1}},
                      {"type": "message_stop"}]
            return "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events)
        if self.path.endswith("/responses"):
            events = [{"type": "response.output_text.delta", "delta": p, "item_id": "msg_fake",
                       "output_index": 0, "content_index": 0} for p in pieces]
            events.append({"type": "response.completed", "response": reply})
            return "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events)
        chunk = {"id": "chat_fake", "object": "chat.completion.chunk", "created": 0, "model": reply["model"]}
        choices = [{"index": 0, "delta": {"content": p}, "finish_reason": None} for p in pieces]
        choices.append({"index": 0, "delta": {}, "finish_reason": "stop"})
        return "".join(f"data: {json.dumps({**chunk, 'choices': [c]})}\n\n" for c in choices) + "data: [DONE]\n\n"

    def send(self, kind, text):
        data = text.encode()
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def variants(value: str) -> set[str]:
    """The value as planted, and without its spaces and dashes."""
    return {value.casefold(), re.sub(r"[\s.-]", "", value).casefold()}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--plant", action="append", required=True, help="an invented value that must not get out")
    parser.add_argument("--save", help="write every recorded request to this file")
    parser.add_argument("--timeout", type=float, default=300)
    parser.add_argument("command", nargs="+", help="after --, the command that runs the app")
    options = parser.parse_args()

    server = ThreadingHTTPServer(("127.0.0.1", 0), FakeModel)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    address = f"http://127.0.0.1:{server.server_port}"
    environment = {
        **os.environ,
        "OPENAI_BASE_URL": f"{address}/v1", "OPENAI_API_BASE": f"{address}/v1", "OPENAI_API_KEY": "fake",
        "ANTHROPIC_BASE_URL": address, "ANTHROPIC_API_KEY": "fake", "FAKE_MODEL_URL": address,
        "NO_PROXY": "127.0.0.1,localhost",
    }
    try:
        code = subprocess.run(options.command, env=environment, timeout=options.timeout).returncode
        print(f"\nThe app ended with code {code}")
    except subprocess.TimeoutExpired:
        print(f"\nThe app was stopped after {options.timeout:g} seconds")
    server.shutdown()

    if options.save:
        with open(options.save, "w", encoding="utf-8") as f:
            json.dump([{"path": p, "body": b} for p, b in requests], f, indent=1)
    if not requests:
        print("NOT TESTED: the app sent nothing to the fake model. Is its provider address fixed in code?")
        return 2
    leaks = 0
    for value in options.plant:
        for number, (path, raw) in enumerate(requests, 1):
            try:
                sent = json.dumps(json.loads(raw), ensure_ascii=False)
            except ValueError:
                sent = raw
            flat = re.sub(r"[\s.-]", "", sent).casefold()
            if any(v and (v in sent.casefold() or v in flat) for v in variants(value)):
                leaks += 1
                print(f"LEAK: {value!r} was sent in request {number} to {path}")
    print(f"{len(requests)} requests checked for {len(options.plant)} planted values: "
          + ("nothing got out" if not leaks else f"{leaks} leaks"))
    return 1 if leaks else 0


if __name__ == "__main__":
    sys.exit(main())
