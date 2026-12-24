import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from youtube_oauth import run_oauth_flow, set_env_value


class YouTubeOAuthTests(unittest.TestCase):
    def test_manual_flow_uses_loopback_redirect_and_fetches_authorization(self):
        class FakeFlow:
            redirect_uri = None
            credentials = object()

            def authorization_url(self, **kwargs):
                self.authorization_options = kwargs
                return "https://accounts.google.test/authorize", "state"

            def fetch_token(self, **kwargs):
                self.authorization_response = kwargs["authorization_response"]

        flow = FakeFlow()
        redirect_url = "http://localhost/?code=one-time-code&state=state"
        with patch("builtins.input", return_value=redirect_url), patch("builtins.print"):
            credentials = run_oauth_flow(flow, manual=True)

        self.assertEqual(flow.redirect_uri, "http://localhost")
        self.assertEqual(flow.authorization_options, {"access_type": "offline", "prompt": "consent"})
        self.assertEqual(flow.authorization_response, redirect_url)
        self.assertIs(credentials, flow.credentials)

    def test_updates_duplicate_key_once_and_preserves_other_values(self):
        with tempfile.TemporaryDirectory() as directory:
            env_file = Path(directory) / ".env"
            env_file.write_text(
                "OTHER=value\nYOUTUBE_REFRESH_TOKEN=old\nYOUTUBE_REFRESH_TOKEN=stale\n",
                encoding="utf-8",
            )

            set_env_value(env_file, "YOUTUBE_REFRESH_TOKEN", "new")

            self.assertEqual(
                env_file.read_text(encoding="utf-8").splitlines(),
                ["OTHER=value", "YOUTUBE_REFRESH_TOKEN=new"],
            )
            self.assertEqual(env_file.stat().st_mode & 0o777, 0o600)


if __name__ == "__main__":
    unittest.main()
