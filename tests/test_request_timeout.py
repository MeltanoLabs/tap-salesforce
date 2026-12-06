"""Verify the Salesforce HTTP request deadline without a live account."""

import unittest
from unittest.mock import Mock, patch

from requests.exceptions import ReadTimeout

from tap_salesforce.salesforce import Salesforce
from tap_salesforce.salesforce.bulk import Bulk
from tap_salesforce.sync import sync_stream


class RequestTimeoutTest(unittest.TestCase):
    def test_get_and_post_set_timeout(self):
        url = "https://example.invalid/services/data"
        with patch("tap_salesforce.salesforce.SalesforceAuth.from_credentials"):
            salesforce = Salesforce()
        salesforce.session = Mock()
        response = Mock(headers={}, status_code=200)
        salesforce.session.get.return_value = response
        salesforce.session.post.return_value = response

        self.assertIs(salesforce._make_request("GET", url, stream=True), response)
        self.assertIs(salesforce._make_request("POST", url, body="payload"), response)

        salesforce.session.get.assert_called_once_with(url, headers=None, stream=True, params=None, timeout=30)
        salesforce.session.post.assert_called_once_with(url, headers=None, data="payload", timeout=30)

    def test_sync_retains_timeout_without_an_http_response(self):
        timeout = ReadTimeout("read timed out")
        with patch("tap_salesforce.sync.sync_records", side_effect=timeout), self.assertRaisesRegex(
            Exception, "Error syncing Account: read timed out"
        ) as failure:
            sync_stream(Mock(), {"stream": "Account"}, {}, 1000)

        self.assertIs(failure.exception.__cause__, timeout)

    def test_bulk_job_lookup_propagates_timeout(self):
        timeout = ReadTimeout("read timed out")
        salesforce = Mock(instance_url="https://example.invalid")
        salesforce.auth.bulk_headers = {}
        salesforce._make_request.side_effect = timeout

        with self.assertRaises(ReadTimeout) as failure:
            Bulk(salesforce).job_exists("job")

        self.assertIs(failure.exception, timeout)
