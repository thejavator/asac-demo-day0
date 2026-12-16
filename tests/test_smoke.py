"""Scaffold smoke tests: layout, config, schema, startup. Not acceptance tests."""
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest

import support
from app import store
from app.config import load_config


class ConfigTest(unittest.TestCase):
    def test_defaults(self):
        c = load_config({})
        self.assertEqual((c.host, c.port, c.db_path), ("127.0.0.1", 8000, "todo.db"))

    def test_valid_ports(self):
        self.assertEqual(load_config({"TODO_PORT": "8080"}).port, 8080)
        self.assertEqual(load_config({"TODO_PORT": "0"}).port, 0)

    def test_invalid_ports(self):
        for raw in ("abc", "-1", "65536", "80.5", "0x50"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                load_config({"TODO_PORT": raw})

    def test_db_path_from_env(self):
        self.assertEqual(load_config({"TODO_DB_PATH": "/tmp/x.db"}).db_path, "/tmp/x.db")


class StoreSchemaTest(unittest.TestCase):
    def test_init_creates_tasks_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "t.db")
            store.init_db(path)
            store.init_db(path)  # idempotent
            conn = sqlite3.connect(path)
            try:
                cols = [r[1] for r in conn.execute("PRAGMA table_info(tasks)")]
            finally:
                conn.close()
            self.assertEqual(cols, ["id", "title", "done"])


class StartupTest(unittest.TestCase):
    def test_server_starts_on_ephemeral_port_with_isolated_db(self):
        server = support.ServerProcess()
        self.addCleanup(server.cleanup)
        server.start()
        self.assertGreater(server.port, 0)
        self.assertTrue(os.path.exists(server.db_path))

    def test_invalid_port_exits_2_without_stdout(self):
        env = dict(os.environ)
        env["TODO_PORT"] = "abc"
        proc = subprocess.run(
            [sys.executable, "-m", "app"], cwd=support.ROOT,
            capture_output=True, text=True, env=env, timeout=20,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(proc.stdout, "")


class StaticAssetsTest(unittest.TestCase):
    def test_index_has_dom_hooks(self):
        html = (support.ROOT / "app" / "static" / "index.html").read_text(encoding="utf-8")
        for hook in ('id="new-task-form"', 'id="new-task-title"', 'id="error"',
                     'role="alert"', 'id="task-list"', "/static/app.js"):
            self.assertIn(hook, html)
        self.assertNotIn("required", html)
        self.assertNotIn("maxlength", html)


if __name__ == "__main__":
    unittest.main()
