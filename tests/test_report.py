import json
import tempfile
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import star_report as report


class FakeGitHub(BaseHTTPRequestHandler):
    models = {"owner/repo-a": 10, "owner/repo-b": 25}

    def log_message(self, *args):
        pass

    def do_GET(self):
        repo = self.path.removeprefix("/repos/")
        if repo in self.models:
            body = json.dumps({"stargazers_count": self.models[repo],
                               "pushed_at": "2026-12-21T00:00:00Z"}).encode()
            self.send_response(200)
        else:
            body = json.dumps({"message": "Not Found"}).encode()
            self.send_response(404)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class TestReport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeGitHub)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.thread = Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_fetch_and_delta(self):
        with tempfile.TemporaryDirectory() as tmp:
            state_path = f"{tmp}/state.json"
            first = report.fetch_repo("owner/repo-a", "t", 5, api_base=self.base)
            self.assertEqual(first["stargazers_count"], 10)
            report.save_state(state_path, {"owner/repo-a": {"stars": 8}})
            state = report.load_state(state_path)
            delta = first["stargazers_count"] - state["owner/repo-a"]["stars"]
            self.assertEqual(delta, 2)
            self.assertEqual(report.format_delta(delta), "+2")

    def test_missing_repo(self):
        data = report.fetch_repo("owner/nope", "t", 5, api_base=self.base)
        self.assertIn("error", data)


if __name__ == "__main__":
    unittest.main()
