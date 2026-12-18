import contextlib
import io
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import speedtest


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path != "/__down":
            self.send_error(404)
            return
        size = int(parse_qs(parsed.query)["bytes"][0])
        data = b"x" * size
        self.send_response(200)
        self.send_header("Content-Length", str(size))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.path != "/__up":
            self.send_error(404)
            return
        size = int(self.headers["Content-Length"])
        self.rfile.read(size)
        self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *_):
        pass


class NetPulseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def test_speed_math(self):
        self.assertEqual(speedtest.mbps(1_000_000, 1), 8)

    def test_json_workflow(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            status = speedtest.main([
                "--server", self.url, "--download-mb", "1", "--upload-mb", "1",
                "--samples", "2", "--json"
            ])
        result = json.loads(output.getvalue())
        self.assertEqual(status, 0)
        self.assertEqual(result["download_bytes"], 1_000_000)
        self.assertEqual(result["upload_bytes"], 1_000_000)
        self.assertGreater(result["download_mbps"], 0)
        self.assertGreater(result["upload_mbps"], 0)
        self.assertGreaterEqual(result["jitter_ms"], 0)

    def test_invalid_limit(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
            speedtest.main(["--download-mb", "101"])
        self.assertEqual(error.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
