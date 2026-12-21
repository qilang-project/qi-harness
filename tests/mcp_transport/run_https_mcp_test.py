#!/usr/bin/env python3
"""E2E test for MCP HTTPS + Bearer/custom headers + MCP-Protocol-Version +
elicitation capability + nextCursor pagination + resources/templates/list."""
import http.server
import json
import os
import shutil
import socketserver
import ssl
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXPECTED_TOKEN = "secret-qi-mcp-token-2026"
EXPECTED_TENANT = "acme-cn"
SEEN = {
    "auth_ok": 0,
    "tenant_ok": 0,
    "proto_header_ok": 0,
    "elicitation_cap_ok": 0,
    "deleted": 0,
}


class MockHttpsMCPHandler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    def _send(self, code: int, body: bytes, headers=None):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        if headers:
            for k, v in headers.items():
                self.send_header(k, v)
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _check_headers(self) -> bool:
        if self.headers.get("Authorization") == f"Bearer {EXPECTED_TOKEN}":
            SEEN["auth_ok"] += 1
        else:
            self._send(401, b'{"error":"unauthorized"}')
            return False
        if self.headers.get("X-Tenant") == EXPECTED_TENANT:
            SEEN["tenant_ok"] += 1
        if self.headers.get("MCP-Protocol-Version") == "2025-06-18":
            SEEN["proto_header_ok"] += 1
        return True

    def do_DELETE(self):
        if not self._check_headers():
            return
        SEEN["deleted"] += 1
        self._send(200, b'{"closed":true}')

    def do_POST(self):
        if not self._check_headers():
            return
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8")
        req = json.loads(raw)
        method = req.get("method", "")
        req_id = req.get("id")
        params = req.get("params") or {}

        if req_id is None:
            # notification
            self._send(202, b"")
            return

        if method == "initialize":
            caps = params.get("capabilities") or {}
            if "elicitation" in caps and "sampling" in caps and "roots" in caps:
                SEEN["elicitation_cap_ok"] += 1
            resp = {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": "2025-06-18",
                    "capabilities": {"tools": {}, "resources": {}, "prompts": {}},
                    "serverInfo": {"name": "mock-https-mcp", "version": "1.0.0"},
                },
            }
            self._send(200, json.dumps(resp).encode("utf-8"), {"Mcp-Session-Id": "sess-https-1"})
            return

        cursor = params.get("cursor", "")

        if method == "tools/list":
            pages = {
                "": ([{"name": "t1", "description": "tool 1", "inputSchema": {"type": "object"}}], "p2"),
                "p2": ([{"name": "t2", "description": "tool 2", "inputSchema": {"type": "object"}}], "p3"),
                "p3": ([{"name": "t3", "description": "tool 3", "inputSchema": {"type": "object"}}], ""),
            }
            items, nxt = pages.get(cursor, ([], ""))
            res = {"tools": items}
            if nxt:
                res["nextCursor"] = nxt
            self._send(200, json.dumps({"jsonrpc": "2.0", "id": req_id, "result": res}).encode("utf-8"))
            return

        if method == "resources/list":
            pages = {
                "": ([{"uri": "doc://a", "name": "A"}], "r2"),
                "r2": ([{"uri": "doc://b", "name": "B"}], ""),
            }
            items, nxt = pages.get(cursor, ([], ""))
            res = {"resources": items}
            if nxt:
                res["nextCursor"] = nxt
            self._send(200, json.dumps({"jsonrpc": "2.0", "id": req_id, "result": res}).encode("utf-8"))
            return

        if method == "resources/templates/list":
            pages = {
                "": ([{"uriTemplate": "file:///{path}", "name": "File", "description": "Read file"}], "rt2"),
                "rt2": ([{"uriTemplate": "db://table/{id}", "name": "Row", "description": "Read row"}], ""),
            }
            items, nxt = pages.get(cursor, ([], ""))
            res = {"resourceTemplates": items}
            if nxt:
                res["nextCursor"] = nxt
            self._send(200, json.dumps({"jsonrpc": "2.0", "id": req_id, "result": res}).encode("utf-8"))
            return

        if method == "prompts/list":
            pages = {
                "": ([{"name": "p1", "description": "Prompt 1", "arguments": []}], "pm2"),
                "pm2": ([{"name": "p2", "description": "Prompt 2", "arguments": []}], ""),
            }
            items, nxt = pages.get(cursor, ([], ""))
            res = {"prompts": items}
            if nxt:
                res["nextCursor"] = nxt
            self._send(200, json.dumps({"jsonrpc": "2.0", "id": req_id, "result": res}).encode("utf-8"))
            return

        self._send(200, json.dumps({"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": "not found"}}).encode("utf-8"))


class ThreadedHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


def gen_ca_and_leaf_cert(tmp: Path):
    ca_cert = tmp / "ca.pem"
    ca_key = tmp / "ca.key"
    ca_cfg = tmp / "ca.cnf"
    ca_cfg.write_text(
        "[req]\ndistinguished_name=dn\nx509_extensions=v3_ca\nprompt=no\n"
        "[dn]\nCN=Qi Test CA\n"
        "[v3_ca]\nbasicConstraints=critical,CA:TRUE\nkeyUsage=critical,keyCertSign,cRLSign\n",
        encoding="utf-8",
    )
    subprocess.run(
        [
            "openssl", "req", "-x509", "-newkey", "rsa:2048",
            "-keyout", str(ca_key), "-out", str(ca_cert),
            "-days", "1", "-nodes", "-config", str(ca_cfg),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    leaf_key = tmp / "server.key"
    leaf_csr = tmp / "server.csr"
    leaf_cert = tmp / "server.pem"
    leaf_ext = tmp / "leaf.ext"
    leaf_ext.write_text(
        "basicConstraints=critical,CA:FALSE\n"
        "keyUsage=critical,digitalSignature,keyEncipherment\n"
        "extendedKeyUsage=serverAuth\n"
        "subjectAltName=DNS:localhost,IP:127.0.0.1\n",
        encoding="utf-8",
    )
    subprocess.run(
        [
            "openssl", "req", "-newkey", "rsa:2048", "-nodes",
            "-keyout", str(leaf_key), "-out", str(leaf_csr),
            "-subj", "/CN=localhost",
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    subprocess.run(
        [
            "openssl", "x509", "-req", "-in", str(leaf_csr),
            "-CA", str(ca_cert), "-CAkey", str(ca_key), "-CAcreateserial",
            "-out", str(leaf_cert), "-days", "1", "-extfile", str(leaf_ext),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return ca_cert, leaf_cert, leaf_key


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="qi_mcp_https_"))
    try:
        ca_cert, cert, key = gen_ca_and_leaf_cert(tmp)
        srv = ThreadedHTTPServer(("127.0.0.1", 0), MockHttpsMCPHandler)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(certfile=str(cert), keyfile=str(key))
        srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
        port = srv.server_address[1]
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()

        env = os.environ.copy()
        env["QI_TLS_CA_FILE"] = str(ca_cert)
        env["MCP_HTTPS_URL"] = f"https://127.0.0.1:{port}/mcp"
        env["MCP_TOKEN"] = EXPECTED_TOKEN
        env["MCP_TENANT"] = EXPECTED_TENANT

        qi_bin = env.get("QI_BIN", "qi")
        test_qi = ROOT / "tests/mcp_transport/mcp_https_e2e.qi"
        r = subprocess.run([qi_bin, "run", str(test_qi)], cwd=ROOT, env=env, capture_output=True, text=True, timeout=60)
        print(r.stdout)
        if r.stderr.strip():
            print(r.stderr, file=sys.stderr)
        srv.shutdown()

        if r.returncode != 0 or "FAIL " in r.stdout or "ALL_MCP_HTTPS_PASSED" not in r.stdout:
            return 1
        assert SEEN["auth_ok"] >= 5, f"auth_ok={SEEN['auth_ok']}"
        assert SEEN["tenant_ok"] >= 5, f"tenant_ok={SEEN['tenant_ok']}"
        assert SEEN["proto_header_ok"] >= 5, f"proto_header_ok={SEEN['proto_header_ok']}"
        assert SEEN["elicitation_cap_ok"] >= 1, f"elicitation_cap_ok={SEEN['elicitation_cap_ok']}"
        assert SEEN["deleted"] >= 1, f"deleted={SEEN['deleted']}"
        print(f"PASS server-side checks: {SEEN}")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
