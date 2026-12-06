from unittest import TestCase
from unittest.mock import Mock

from tap_salesforce.salesforce.bulk2 import Bulk2
from tap_salesforce.salesforce.exceptions import TapSalesforceExceptionError


class TestBulk2ResultCursor(TestCase):
    def test_rejects_missing_or_repeated_locator(self):
        for locators in ((None,), ("",), ("first", "second", "first")):
            with self.subTest(locators=locators):
                sf = Mock(instance_url="https://example.salesforce.com", data_url="{}/services/data/v60.0/{}")
                sf.auth.rest_headers = {}
                sf._make_request.side_effect = [
                    Mock(headers={"Sforce-Locator": locator} if locator is not None else {}, content=b"csv")
                    for locator in locators
                ]

                with self.assertRaisesRegex(TapSalesforceExceptionError, "job-1.*Sforce-Locator"):
                    list(Bulk2(sf)._get_next_batch("job-1"))
                self.assertEqual(sf._make_request.call_count, len(locators))

    def test_null_locator_finishes_after_yielding_last_page(self):
        sf = Mock(instance_url="https://example.salesforce.com", data_url="{}/services/data/v60.0/{}")
        sf.auth.rest_headers = {}
        sf._make_request.side_effect = [
            Mock(headers={"Sforce-Locator": "first"}, content=b"page 1"),
            Mock(headers={"Sforce-Locator": "null"}, content=b"page 2"),
        ]

        self.assertEqual(list(Bulk2(sf)._get_next_batch("job-1")), [b"page 1", b"page 2"])
        first_call, second_call = sf._make_request.call_args_list
        self.assertNotIn("locator", first_call.kwargs["params"])
        self.assertEqual(second_call.kwargs["params"]["locator"], "first")
