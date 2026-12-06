from datetime import datetime, timezone
from unittest import TestCase
from unittest.mock import Mock, patch

import requests

from tap_salesforce.salesforce.rest import Rest


class TestRestErrorResponse(TestCase):
    def test_preserves_http_error_when_response_does_not_describe_timeout(self):
        rest = Rest(Mock(instance_url="https://example.salesforce.com"))
        for body in (None, b"<html>Bad Gateway</html>", b"[]", b"[null]"):
            with self.subTest(body=body):
                response = None
                if body is not None:
                    response = requests.Response()
                    response.status_code = 502
                    response._content = body
                original = requests.HTTPError("request failed", response=response)
                with (
                    patch.object(rest, "_sync_records", side_effect=original),
                    self.assertRaises(requests.HTTPError) as raised,
                ):
                    list(rest._query_recur("SELECT Id FROM Account", {"stream": "Account"}, "2022-01-01T00:00:00Z"))
                self.assertIs(raised.exception, original)

    def test_query_timeout_still_retries_with_a_smaller_range(self):
        rest = Rest(Mock(instance_url="https://example.salesforce.com"))
        response = requests.Response()
        response.status_code = 400
        response._content = b'[{"errorCode":"QUERY_TIMEOUT"}]'
        timeout = requests.HTTPError("query timed out", response=response)
        now = datetime(2022, 1, 1, 2, tzinfo=timezone.utc)
        with (
            patch("tap_salesforce.salesforce.rest.singer_utils.now", return_value=now),
            patch.object(rest, "_sync_records", side_effect=[timeout, [], []]) as sync,
        ):
            list(rest._query_recur("SELECT Id FROM Account", {"stream": "Account"}, "2022-01-01T00:00:00Z"))

        self.assertEqual(sync.call_count, 3)
        self.assertEqual(rest.sf._build_query_string.call_args_list[0].args[2], "2022-01-01T01:00:00.000000Z")
