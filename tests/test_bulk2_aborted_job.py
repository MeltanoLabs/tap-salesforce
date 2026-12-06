from unittest import TestCase
from unittest.mock import Mock, patch

from tap_salesforce.salesforce.bulk2 import Bulk2
from tap_salesforce.salesforce.exceptions import TapSalesforceExceptionError


class TestBulk2AbortedJob(TestCase):
    def test_aborted_job_stops_polling(self):
        sf = Mock(instance_url="https://example.salesforce.com", data_url="{}/services/data/v60.0/{}")
        sf.auth.rest_headers = {}
        sf._make_request.return_value.json.return_value = {"state": "Aborted"}

        with (
            patch("tap_salesforce.salesforce.bulk2.time.sleep", side_effect=AssertionError("polled after abort")),
            self.assertRaisesRegex(TapSalesforceExceptionError, "job-1.*aborted"),
        ):
            Bulk2(sf)._wait_for_job("job-1")

        sf._make_request.assert_called_once()
