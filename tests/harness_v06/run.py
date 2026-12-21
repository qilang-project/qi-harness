#!/usr/bin/env python3
"""Deterministic mock-server E2E test for qi-harness v0.6 upgrades."""
import http.server
import json
import os
import shutil
import socketserver
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
accept_calls = 0


class MockLLMHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send_json(self, code: int, obj: dict):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        global accept_calls
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8")
        req = json.loads(raw)
        model = req.get("model", "")
        msgs = req.get("messages", [])
        tools = req.get("tools", [])
        stream = req.get("stream", False)

        def reply_text(text: str):
            self._send_json(200, {
                "id": "chatcmpl-mock",
                "object": "chat.completion",
                "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
            })

        def reply_tools(calls):
            self._send_json(200, {
                "id": "chatcmpl-mock",
                "object": "chat.completion",
                "choices": [{
                    "index": 0,
                    "message": {"role": "assistant", "content": "", "tool_calls": calls},
                    "finish_reason": "tool_calls",
                }],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
            })

        # Failover bad server check
        if model == "fail-500":
            self._send_json(500, {"error": {"message": "simulated upstream outage"}})
            return

        # 10. Streaming cancel (3 SSE chunks)
        if model == "stream-cancel" and stream:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            for chunk in ("chunk1", "chunk2", "chunk3"):
                ev = {"choices": [{"index": 0, "delta": {"content": chunk}}]}
                try:
                    self.wfile.write(f"data: {json.dumps(ev)}\n\n".encode("utf-8"))
                    self.wfile.flush()
                except BrokenPipeError:
                    return
            try:
                self.wfile.write(b"data: [DONE]\n\n")
                self.wfile.flush()
            except BrokenPipeError:
                pass
            return

        # 3. Tool output spill test
        if model == "spill-test":
            tool_msgs = [m for m in msgs if m.get("role") == "tool"]
            if not tool_msgs:
                reply_tools([{"id": "c1", "type": "function", "function": {"name": "big_dump", "arguments": "{}"}}])
            else:
                c = tool_msgs[-1].get("content", "")
                if "已落盘：" in c and "HEAD_MARKER_" in c and "_TAIL_MARKER" in c:
                    reply_text("SPILL_SEEN_PATH:" + c)
                else:
                    reply_text("NO_SPILL:" + str(len(c)))
            return

        # 4. Stuck detection
        if model == "stuck-test":
            reply_tools([{"id": "c_rep", "type": "function", "function": {"name": "ping", "arguments": "{\"x\":1}"}}])
            return

        # 5. Exhaustion graceful summary
        if model == "exhaust-test":
            if tools:
                n = len([m for m in msgs if m.get("role") == "tool"])
                reply_tools([{"id": f"c_{n}", "type": "function", "function": {"name": "ping", "arguments": json.dumps({"step": n})}}])
            else:
                reply_text("FINAL_SUMMARY_OK")
            return

        # 6. Approval gate deny
        if model == "approval-test":
            tool_msgs = [m for m in msgs if m.get("role") == "tool"]
            if not tool_msgs:
                reply_tools([{"id": "c_w", "type": "function", "function": {"name": "danger_write", "arguments": "{\"p\":\"/a\"}"}}])
            else:
                c = tool_msgs[-1].get("content", "")
                if "approval_denied" in c:
                    reply_text("SAW_DENIED")
                else:
                    reply_text("UNEXPECTED:" + c)
            return

        # 7. Acceptance sensor
        if model == "accept-test":
            accept_calls += 1
            if accept_calls == 1:
                reply_text("draft_missing_keyword")
            else:
                reply_text("revised VERIFIED_OK")
            return

        # 8. Subagent parallel fan-out
        if model == "parent-subagent":
            tool_msgs = [m for m in msgs if m.get("role") == "tool"]
            if not tool_msgs:
                reply_tools([
                    {"id": "sa", "type": "function", "function": {"name": "worker_a", "arguments": "{\"task\":\"do A\"}"}},
                    {"id": "sb", "type": "function", "function": {"name": "worker_b", "arguments": "{\"task\":\"do B\"}"}},
                ])
            else:
                joined = " | ".join(m.get("content", "") for m in tool_msgs)
                reply_text("MERGED:" + joined)
            return
        if model == "subagent-a":
            reply_text("SUB_A_DONE")
            return
        if model == "subagent-b":
            reply_text("SUB_B_DONE")
            return

        # 9. In-flight steer
        if model == "steer-test":
            tool_msgs = [m for m in msgs if m.get("role") == "tool"]
            if not tool_msgs:
                reply_tools([{"id": "cs", "type": "function", "function": {"name": "ping", "arguments": "{}"}}])
            else:
                all_user = " ".join(str(m.get("content", "")) for m in msgs if m.get("role") == "user")
                if "STEER_DIRECTIVE_42" in all_user:
                    reply_text("SAW_STEER_42")
                else:
                    reply_text("NO_STEER:" + all_user)
            return

        # 11. Router backup
        if model == "router-ok":
            reply_text("ROUTER_BACKUP_OK")
            return

        # 12. Split dynamic system prompt verification
        if model == "dyn-sys-test":
            sys_msgs = [m.get("content", "") for m in msgs if m.get("role") == "system"]
            sys_text = "\n".join(sys_msgs)
            if sys_text.startswith("STATIC_SYS_HEAD") and sys_text.endswith("DYNAMIC_SYS_TAIL"):
                reply_text("DYN_SYS_SPLIT_OK")
            else:
                reply_text("BAD_SYS:" + sys_text)
            return

        # 13. Tool panic isolation
        if model == "panic-tool-test":
            tool_msgs = [m for m in msgs if m.get("role") == "tool"]
            if not tool_msgs:
                reply_tools([
                    {"id": "p1", "type": "function", "function": {"name": "oob_tool", "arguments": "{}"}},
                    {"id": "p2", "type": "function", "function": {"name": "throw_tool", "arguments": "{}"}},
                ])
            else:
                joined = " || ".join(m.get("content", "") for m in tool_msgs)
                if joined.count("tool_panic") == 2 and "intentional_boom" in joined:
                    reply_text("PANIC_ISOLATED_OK")
                else:
                    reply_text("PANIC_UNEXPECTED:" + joined)
            return

        # 16. Read-only tool memoization & invalidation on write
        if model == "ro-cache-test":
            tool_msgs = [m for m in msgs if m.get("role") == "tool"]
            n = len(tool_msgs)
            if n == 0:
                reply_tools([{"id": "r1", "type": "function", "function": {"name": "ro_lookup", "arguments": "{\"k\":\"北京\"}"}}])
            elif n == 1:
                reply_tools([{"id": "r2", "type": "function", "function": {"name": "ro_lookup", "arguments": "{\"k\":\"北京\"}"}}])
            elif n == 2:
                reply_tools([{"id": "w1", "type": "function", "function": {"name": "rw_update", "arguments": "{\"k\":\"北京\"}"}}])
            elif n == 3:
                reply_tools([{"id": "r3", "type": "function", "function": {"name": "ro_lookup", "arguments": "{\"k\":\"北京\"}"}}])
            else:
                vals = "|".join(m.get("content", "") for m in tool_msgs)
                reply_text("RO_CACHE_SEQ:" + vals)
            return

        # 17. Streaming lifecycle parity (SSE tool call -> final SSE text)
        if model == "stream-lifecycle-test" and stream:
            tool_msgs = [m for m in msgs if m.get("role") == "tool"]
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            if not tool_msgs:
                ev1 = {"choices": [{"index": 0, "delta": {"tool_calls": [{"index": 0, "id": "sl1", "type": "function", "function": {"name": "ping", "arguments": "{\"a\":1}"}}]}}]}
                self.wfile.write(f"data: {json.dumps(ev1)}\n\n".encode("utf-8"))
                self.wfile.write(b"data: [DONE]\n\n")
            else:
                for tok in ("STREAM_", "LIFECYCLE_", "OK"):
                    ev = {"choices": [{"index": 0, "delta": {"content": tok}}]}
                    self.wfile.write(f"data: {json.dumps(ev)}\n\n".encode("utf-8"))
                self.wfile.write(b"data: [DONE]\n\n")
            self.wfile.flush()
            return

        # 18. Prompt caching usage + hit rate propagation (OpenAI prompt_tokens_details.cached_tokens)
        if model == "cache-metrics-test":
            self._send_json(200, {
                "id": "chatcmpl-cache",
                "object": "chat.completion",
                "choices": [{"index": 0, "message": {"role": "assistant", "content": "CACHE_METRICS_OK"}, "finish_reason": "stop"}],
                "usage": {
                    "prompt_tokens": 1000,
                    "completion_tokens": 50,
                    "total_tokens": 1050,
                    "prompt_tokens_details": {"cached_tokens": 800},
                },
            })
            return

        # 19. Tool hot-swap (clear old tool -> register annotated tool)
        if model == "tool-swap-test":
            tool_names = [t.get("function", {}).get("name", "") for t in tools]
            tool_msgs = [m for m in msgs if m.get("role") == "tool"]
            if "old_tool" in tool_names:
                reply_text("FAIL_STALE_OLD_TOOL:" + ",".join(tool_names))
            elif "ann_order" in tool_names and not tool_msgs:
                reply_tools([{"id": "ann1", "type": "function", "function": {"name": "ann_order", "arguments": "{\"订单号\":\"ORD-9\"}"}}])
            elif tool_msgs:
                reply_text("SWAP_AND_APPROVAL:" + tool_msgs[-1].get("content", ""))
            else:
                reply_text("TOOLS_SEEN:" + ",".join(tool_names))
            return

        # 20. Multi-candidate sampling (n=3) for majority vote + pass@k eval
        if model == "multi-choice-test":
            n = int(req.get("n", 1))
            candidates = ["wrong_answer", "42", "42"][:max(1, n)]
            choices = [
                {"index": i, "message": {"role": "assistant", "content": c}, "finish_reason": "stop"}
                for i, c in enumerate(candidates)
            ]
            self._send_json(200, {
                "id": "chatcmpl-multi",
                "object": "chat.completion",
                "choices": choices,
                "usage": {"prompt_tokens": 20, "completion_tokens": 15, "total_tokens": 35},
            })
            return

        reply_text("DEFAULT_OK")


class ThreadedHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


def main() -> int:
    srv = ThreadedHTTPServer(("127.0.0.1", 0), MockLLMHandler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()

    spill_dir = tempfile.mkdtemp(prefix="qi_v06_spill_")
    try:
        env = os.environ.copy()
        env["V06_BASE_URL"] = f"http://127.0.0.1:{port}/v1"
        env["V06_BAD_URL"] = f"http://127.0.0.1:{port}/v1"
        env["V06_SPILL_DIR"] = spill_dir

        test_qi = ROOT / "tests/harness_v06/v06_test.qi"
        r = subprocess.run(["qi", "run", str(test_qi)], cwd=ROOT, env=env, capture_output=True, text=True, timeout=60)
        print(r.stdout)
        if r.stderr.strip():
            print(r.stderr, file=sys.stderr)
        if r.returncode != 0:
            return r.returncode
        if "FAIL " in r.stdout or "ALL_V06_TESTS_PASSED" not in r.stdout:
            return 1
        spilled = list(Path(spill_dir).glob("spill_*.txt"))
        if not spilled:
            print("FAIL expected spill file on disk", file=sys.stderr)
            return 1
        data = spilled[0].read_text(encoding="utf-8")
        if not (data.startswith("HEAD_MARKER_") and data.endswith("_TAIL_MARKER")):
            print("FAIL spill file content mismatch", file=sys.stderr)
            return 1
        print(f"PASS spill file verified on disk ({len(data)} bytes)")
        return 0
    finally:
        srv.shutdown()
        shutil.rmtree(spill_dir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
