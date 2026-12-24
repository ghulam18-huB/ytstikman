import unittest
import logging
from io import StringIO
from urllib.error import HTTPError

from api_retry import retry_api_call


class TemporaryServerError(Exception):
    status_code = 503


class GeminiUnavailableError(Exception):
    status = "UNAVAILABLE"
    code = 503


class ApiRetryTests(unittest.TestCase):
    def test_retries_temporary_server_failure_every_five_minutes(self):
        attempts = []
        delays = []

        def request():
            attempts.append(True)
            if len(attempts) < 3:
                raise TemporaryServerError("service unavailable")
            return "ok"

        result = retry_api_call(
            request,
            "test API",
            sleep=delays.append,
            max_attempts=3,
        )

        self.assertEqual(result, "ok")
        self.assertEqual(len(attempts), 3)
        self.assertEqual(delays, [300, 300])

    def test_retries_gemini_503_when_status_is_text(self):
        attempts = []
        delays = []

        def request():
            attempts.append(True)
            if len(attempts) == 1:
                raise GeminiUnavailableError(
                    "503 UNAVAILABLE. This model is currently experiencing high demand."
                )
            return "ok"

        result = retry_api_call(
            request,
            "Gemini generation",
            sleep=delays.append,
            max_attempts=2,
        )
        self.assertEqual(result, "ok")
        self.assertEqual(len(attempts), 2)
        self.assertEqual(delays, [300])

    def test_does_not_retry_permanent_client_errors(self):
        attempts = []

        def request():
            attempts.append(True)
            raise ValueError("bad request")

        with self.assertRaisesRegex(ValueError, "bad request"):
            retry_api_call(request, "test API", sleep=lambda _: None)
        self.assertEqual(len(attempts), 1)

    def test_retries_http_503_but_fails_fast_on_http_401(self):
        attempts = []
        delays = []

        def service_request():
            attempts.append(True)
            if len(attempts) == 1:
                raise HTTPError("https://example.test", 503, "Unavailable", {}, None)
            return "available"

        self.assertEqual(
            retry_api_call(service_request, "service", sleep=delays.append, max_attempts=2),
            "available",
        )
        self.assertEqual(delays, [300])

        unauthorized = HTTPError("https://example.test", 401, "Unauthorized", {}, None)
        with self.assertRaises(HTTPError):
            retry_api_call(lambda: (_ for _ in ()).throw(unauthorized), "auth", sleep=delays.append)
        self.assertEqual(delays, [300])

    def test_retry_log_does_not_expose_exception_text(self):
        attempts = []
        output = StringIO()
        handler = logging.StreamHandler(output)
        logger = logging.getLogger("api_retry")
        logger.addHandler(handler)
        try:
            def request():
                attempts.append(True)
                if len(attempts) == 1:
                    raise ConnectionError("authorization token=private-value")
                return "ok"

            self.assertEqual(retry_api_call(request, "provider", sleep=lambda _: None), "ok")
        finally:
            logger.removeHandler(handler)
        self.assertNotIn("private-value", output.getvalue())

    def test_retries_wrapped_transport_failure(self):
        attempts = []
        delays = []

        def request():
            attempts.append(True)
            if len(attempts) == 1:
                try:
                    raise ConnectionError("temporarily offline")
                except ConnectionError as cause:
                    raise RuntimeError("credential transport failed") from cause
            return "ok"

        self.assertEqual(retry_api_call(request, "token refresh", sleep=delays.append), "ok")
        self.assertEqual(delays, [300])


if __name__ == "__main__":
    unittest.main()