import os
import tempfile
import unittest

from fastapi.testclient import TestClient

from bari_pi.api import create_app


class OperatorConsoleSecurityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp.name, "console.db")
        self.app = create_app(f"sqlite:///{self.db_path}", "console-test-key")
        self.client = TestClient(self.app)
        self.client.__enter__()

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.tmp.cleanup()

    def test_console_shell_uses_local_assets_and_strict_security_headers(self):
        response = self.client.get("/console")
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/html", response.headers["content-type"])
        self.assertEqual(response.headers["cache-control"], "no-store")
        self.assertEqual(response.headers["referrer-policy"], "no-referrer")
        self.assertEqual(response.headers["x-content-type-options"], "nosniff")
        csp = response.headers["content-security-policy"]
        self.assertIn("default-src 'none'", csp)
        self.assertIn("script-src 'self'", csp)
        self.assertIn("connect-src 'self'", csp)
        self.assertIn("frame-ancestors 'none'", csp)
        self.assertIn('/console/assets/console.js', response.text)
        self.assertIn('/console/assets/console.css', response.text)
        self.assertNotIn("BARI_PI_API_KEY", response.text)

    def test_console_assets_are_local_and_do_not_persist_credentials(self):
        javascript = self.client.get("/console/assets/console.js")
        stylesheet = self.client.get("/console/assets/console.css")
        self.assertEqual(javascript.status_code, 200)
        self.assertEqual(stylesheet.status_code, 200)
        self.assertEqual(javascript.headers["cache-control"], "no-store")
        source = javascript.text.lower()
        self.assertNotIn("localstorage", source)
        self.assertNotIn("sessionstorage", source)
        self.assertNotIn("document.cookie", source)
        self.assertNotIn("innerhtml", source)
        self.assertNotIn("http://", source)
        self.assertNotIn("https://", source)
        self.assertIn('"x-api-key": apikey', source)

    def test_console_is_only_a_shell_and_data_api_remains_authenticated(self):
        page = self.client.get("/console")
        self.assertEqual(page.status_code, 200)
        unauthenticated = self.client.get("/v1/assets?limit=10")
        self.assertEqual(unauthenticated.status_code, 401)
        health = self.client.get("/health")
        self.assertEqual(health.status_code, 200)


if __name__ == "__main__":
    unittest.main()
