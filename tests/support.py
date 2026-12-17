"""Test helpers: subprocess server with an isolated temporary database."""
import http.client
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class ServerProcess:
    """Runs `python3 -m app` on an ephemeral port with its own SQLite file."""

    def __init__(self, db_path=None, extra_env=None):
        self._tmp = None
        if db_path is None:
            self._tmp = tempfile.TemporaryDirectory()
            db_path = os.path.join(self._tmp.name, "todo.db")
        self.db_path = db_path
        self.extra_env = extra_env or {}
        self.proc = None
        self.port = None

    def start(self):
        env = dict(os.environ)
        env.update(TODO_DB_PATH=self.db_path, TODO_HOST="127.0.0.1", TODO_PORT="0")
        env.update(self.extra_env)
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "app"],
            cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        line = self.proc.stdout.readline().strip()
        prefix = "Listening on http://127.0.0.1:"
        if not line.startswith(prefix):
            self.stop()
            raise RuntimeError("unexpected startup output: %r" % line)
        self.port = int(line[len(prefix):])
        return self

    def stop(self):
        if self.proc is not None:
            self.proc.terminate()
            self.proc.wait(timeout=10)
            self.proc.stdout.close()
            self.proc.stderr.close()
            self.proc = None

    def cleanup(self):
        self.stop()
        if self._tmp is not None:
            self._tmp.cleanup()
            self._tmp = None

    def request(self, method, path, body=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            if isinstance(body, (bytes, type(None))):
                data = body
            else:
                data = json.dumps(body).encode()
            hdrs = dict(headers or {})
            if data is not None:
                hdrs.setdefault("Content-Type", "application/json")
            conn.request(method, path, body=data, headers=hdrs)
            resp = conn.getresponse()
            return resp.status, resp.getheaders(), resp.read()
        finally:
            conn.close()
