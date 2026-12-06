from unittest import TestCase
from unittest.mock import Mock, patch

from tap_salesforce.salesforce import Salesforce
from tap_salesforce.salesforce.exceptions import TapSalesforceExceptionError


class TestDiscoveryResponses(TestCase):
    @patch("tap_salesforce.salesforce.SalesforceAuth.from_credentials")
    def test_retries_only_unavailable_describe(self, auth):
        auth.return_value.instance_url = "https://example.salesforce.com"
        auth.return_value.rest_headers = {}
        sf = Salesforce(credentials=None)
        available = {"statusCode": 200, "result": {"name": "Account"}}
        unavailable = {"statusCode": 503, "result": [{"errorCode": "SERVER_UNAVAILABLE"}]}
        recovered = {"name": "Contact"}
        responses = [
            Mock(**{"json.return_value": {"hasErrors": True, "results": [available, unavailable]}}),
            Mock(**{"json.return_value": recovered}),
        ]

        with patch.object(sf, "_make_request", side_effect=responses) as request:
            self.assertEqual(
                sf.describe(["Account", "Contact"]),
                [available, {"statusCode": 200, "result": recovered}],
            )
        self.assertEqual(request.call_count, 2)
        self.assertTrue(request.call_args.args[1].endswith("/sobjects/Contact/describe"))

    @patch("tap_salesforce.salesforce.SalesforceAuth.from_credentials")
    def test_reports_permanent_describe_error(self, auth):
        auth.return_value.instance_url = "https://example.salesforce.com"
        auth.return_value.rest_headers = {}
        sf = Salesforce(credentials=None)
        result = {"statusCode": 403, "result": [{"errorCode": "INSUFFICIENT_ACCESS"}]}
        response = Mock(**{"json.return_value": {"hasErrors": True, "results": [result]}})
        with (
            patch.object(sf, "_make_request", return_value=response) as request,
            self.assertRaisesRegex(TapSalesforceExceptionError, "Contact.*403"),
        ):
            sf.describe(["Contact"])
        self.assertEqual(request.call_count, 1)
