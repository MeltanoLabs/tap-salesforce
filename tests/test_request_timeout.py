"""Verify the Salesforce HTTP request deadline without a live account."""

import unittest
from unittest.mock import Mock, patch

from tap_salesforce.salesforce import Salesforce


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
