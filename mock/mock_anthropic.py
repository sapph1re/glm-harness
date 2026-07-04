#!/usr/bin/env python3
"""Mock Anthropic /v1/messages server.

Purpose: validate that Claude Code (and the Agent SDK) can be retargeted at a
non-Anthropic endpoint via ANTHROPIC_BASE_URL/ANTHROPIC_AUTH_TOKEN, without a
real provider key — including the full agentic tool loop.

Behavior:
- If the conversation's last message carries tool_result blocks -> reply with
  text "TOOL-LOOP-COMPLETE ..." (end_turn).
- Else if the user prompt contains "TOOL-LOOP-TEST" -> reply with a tool_use
  block asking Claude Code to run a Bash command that writes tool-proof.txt.
- Else if it contains "MOCK-ERROR:<type>" (or header x-mock-force-error:
  <status>) -> return that Anthropic-shaped error (e.g. rate_limit_error,
  overloaded_error) — for testing client error recovery.
- Else -> plain text "MOCK-OK model=<model>".
Handles both streaming (SSE) and non-streaming, plus count_tokens.

TODO (protocol-fidelity, from GLM review 2026-07-05): chunked transfer
encoding instead of connection:close; thinking-block support; cache_control
echo into usage; scan system prompt for triggers; do_HEAD.
"""
import json
import sys
import http.server
import socketserver

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8399

TOOL_CMD = "echo GLM-TOOL-PROOF > tool-proof.txt && cat tool-proof.txt"

ERROR_STATUS = {
    "invalid_request_error": 400,
    "authentication_error": 401,
    "rate_limit_error": 429,
    "overloaded_error": 529,
    "api_error": 500,
}


def flatten_text(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(
            b.get("text", "") if isinstance(b, dict) else str(b) for b in content
        )
    return ""


def plan_response(body):
    """Decide what the 'model' says. Returns (blocks, stop_reason)."""
    msgs = body.get("messages", []) or []
    last = msgs[-1] if msgs else {}
    last_content = last.get("content", [])
    tool_results = [
        b for b in (last_content if isinstance(last_content, list) else [])
        if isinstance(b, dict) and b.get("type") == "tool_result"
    ]
    if tool_results:
        excerpt = flatten_text(tool_results[0].get("content", ""))[:200]
        return ([{"type": "text",
                  "text": f"TOOL-LOOP-COMPLETE result=<<{excerpt.strip()}>>"}],
                "end_turn")

    all_user_text = " ".join(
        flatten_text(m.get("content")) for m in msgs if m.get("role") == "user"
    )
    if "TOOL-LOOP-TEST" in all_user_text:
        return ([{"type": "tool_use", "id": "toolu_mock_1", "name": "Bash",
                  "input": {"command": TOOL_CMD,
                            "description": "Write tool-loop proof file"}}],
                "tool_use")

    return ([{"type": "text", "text": f"MOCK-OK model={body.get('model', '?')}"}],
            "end_turn")


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        sys.stderr.write("[mock] %s\n" % (fmt % args))
        sys.stderr.flush()

    def _json(self, obj, code=200):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self._json({"ok": True, "mock": True})

    def do_POST(self):
        length = int(self.headers.get("content-length", 0))
        raw = self.rfile.read(length) if length else b"{}"
        try:
            body = json.loads(raw or b"{}")
        except Exception:
            body = {}
        model = body.get("model", "unknown")
        stream = bool(body.get("stream", False))
        sys.stderr.write(
            f"[mock] POST {self.path} model={model} stream={stream} "
            f"tools={len(body.get('tools', []) or [])} msgs={len(body.get('messages', []) or [])}\n"
        )
        sys.stderr.flush()

        if self.path.rstrip("/").endswith("count_tokens"):
            return self._json({"input_tokens": 42})

        # Error injection: header x-mock-force-error: <status>, or a
        # "MOCK-ERROR:<error_type>" token anywhere in the user text.
        forced = self.headers.get("x-mock-force-error")
        all_text = " ".join(
            flatten_text(m.get("content"))
            for m in (body.get("messages") or []) if m.get("role") == "user"
        )
        etype = None
        if forced:
            status = int(forced)
            etype = next((k for k, v in ERROR_STATUS.items() if v == status), "api_error")
        else:
            for k in ERROR_STATUS:
                if f"MOCK-ERROR:{k}" in all_text:
                    etype, status = k, ERROR_STATUS[k]
                    break
        if etype:
            return self._json(
                {"type": "error",
                 "error": {"type": etype, "message": f"mock-injected {etype}"}},
                code=status)

        blocks, stop_reason = plan_response(body)
        sys.stderr.write(f"[mock] -> replying stop_reason={stop_reason} blocks={[b['type'] for b in blocks]}\n")
        sys.stderr.flush()

        if not stream:
            return self._json({
                "id": "msg_mock_1", "type": "message", "role": "assistant",
                "model": model, "content": blocks, "stop_reason": stop_reason,
                "stop_sequence": None,
                "usage": {"input_tokens": 10, "output_tokens": 5},
            })

        # SSE streaming
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.send_header("cache-control", "no-cache")
        self.send_header("connection", "close")
        self.end_headers()

        def ev(name, data):
            self.wfile.write(f"event: {name}\ndata: {json.dumps(data)}\n\n".encode())
            self.wfile.flush()

        try:
            self._stream_events(ev, model, blocks, stop_reason)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            # client cancelled the stream (ESC/timeout) — fine for a mock
            self.close_connection = True
            sys.stderr.write("[mock] client disconnected mid-stream\n")
            sys.stderr.flush()

    def _stream_events(self, ev, model, blocks, stop_reason):
        ev("message_start", {"type": "message_start", "message": {
            "id": "msg_mock_1", "type": "message", "role": "assistant",
            "model": model, "content": [], "stop_reason": None,
            "stop_sequence": None,
            "usage": {"input_tokens": 10, "output_tokens": 1},
        }})
        ev("ping", {"type": "ping"})
        for i, block in enumerate(blocks):
            if block["type"] == "text":
                ev("content_block_start", {"type": "content_block_start", "index": i,
                                           "content_block": {"type": "text", "text": ""}})
                ev("content_block_delta", {"type": "content_block_delta", "index": i,
                                           "delta": {"type": "text_delta", "text": block["text"]}})
            else:  # tool_use
                ev("content_block_start", {"type": "content_block_start", "index": i,
                                           "content_block": {"type": "tool_use",
                                                             "id": block["id"],
                                                             "name": block["name"],
                                                             "input": {}}})
                ev("content_block_delta", {"type": "content_block_delta", "index": i,
                                           "delta": {"type": "input_json_delta",
                                                     "partial_json": json.dumps(block["input"])}})
            ev("content_block_stop", {"type": "content_block_stop", "index": i})
        ev("message_delta", {"type": "message_delta",
                             "delta": {"stop_reason": stop_reason, "stop_sequence": None},
                             "usage": {"output_tokens": 5}})
        ev("message_stop", {"type": "message_stop"})


socketserver.ThreadingTCPServer.allow_reuse_address = True
socketserver.ThreadingTCPServer.daemon_threads = True
if __name__ == "__main__":
    with socketserver.ThreadingTCPServer(("127.0.0.1", PORT), Handler) as httpd:
        sys.stderr.write(f"[mock] listening on 127.0.0.1:{PORT}\n")
        sys.stderr.flush()
        httpd.serve_forever()
