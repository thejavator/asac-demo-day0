"""HTTP server skeleton (ARCHITECTURE.md, HTTP contract).

Scaffold only: every route answers a JSON 501 until the slices implement
the contract. No SQL here; persistence lives in store.py.
"""
from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import store


class Handler(BaseHTTPRequestHandler):
    db_path = ""  # overridden per server in make_server()

    def _not_implemented(self) -> None:
        body = json.dumps({"error": "not implemented"}).encode("utf-8")
        self.send_response(501)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    do_GET = do_POST = do_PATCH = do_DELETE = _not_implemented

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        sys.stderr.write("%s - %s\n" % (self.address_string(), format % args))


def make_server(host: str, port: int, db_path: str) -> ThreadingHTTPServer:
    store.init_db(db_path)
    handler = type("BoundHandler", (Handler,), {"db_path": db_path})
    return ThreadingHTTPServer((host, port), handler)
