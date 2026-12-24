from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import tempfile
import threading
import unittest

from claimcheck.cli import main as cli_main
from claimcheck.verifier import verify_url


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/broken":
            html = "<html><body><div style='width:2000px'>Wide</div><script>throw new Error('boom')</script></body></html>"
        else:
            html = "<html><body><h1>Checkout Ready</h1><button class='pay'>Pay</button></body></html>"
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(html.encode("utf-8"))

    def log_message(self, format, *args):
        return


class ClaimCheckTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), _Handler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_passing_page_with_screenshots(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = verify_url(
                f"http://127.0.0.1:{self.port}/",
                claim="Checkout button renders cleanly",
                expect_text=["Checkout Ready"],
                expect_selector=["button.pay"],
                screenshots_dir=Path(tmp),
            )
            self.assertTrue(report.passed, report.to_dict())
            if report.engine == "playwright":
                self.assertEqual(len(report.screenshots), 2)

    def test_broken_page_catches_overflow_and_error(self):
        report = verify_url(
            f"http://127.0.0.1:{self.port}/broken",
            claim="Fixed mobile layout and JS errors",
        )
        if report.engine == "playwright":
            self.assertFalse(report.passed)
            failed = {c.name for c in report.checks if not c.passed}
            self.assertIn("overflow_mobile", failed)
            self.assertIn("page_errors", failed)

    def test_http_only_and_cli_exit_codes(self):
        ok_code = cli_main([f"http://127.0.0.1:{self.port}/", "--http-only", "--expect-text", "Checkout Ready"])
        fail_code = cli_main([f"http://127.0.0.1:{self.port}/", "--http-only", "--expect-text", "Missing Text"])
        self.assertEqual(ok_code, 0)
        self.assertEqual(fail_code, 2)


if __name__ == "__main__":
    unittest.main()
