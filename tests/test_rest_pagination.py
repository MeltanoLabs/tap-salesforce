from unittest import TestCase
from unittest.mock import Mock, call

from tap_salesforce.salesforce.rest import Rest


class TestRestPagination(TestCase):
    def test_continuation_requests_use_only_the_locator_url(self):
        instance = "https://example.salesforce.com"
        sf = Mock(instance_url=instance)
        first = {"records": [{"Id": "one"}], "nextRecordsUrl": "/services/data/v60.0/query/locator"}
        second = {"records": [{"Id": "two"}]}
        sf._make_request.side_effect = [
            Mock(**{"json.return_value": first}),
            Mock(**{"json.return_value": second}),
        ]
        url = f"{instance}/services/data/v60.0/queryAll"
        params = {"q": "SELECT Id FROM Account"}
        headers = {"Accept": "application/json"}

        records = list(Rest(sf)._sync_records(url, headers, params))

        self.assertEqual(records, [{"Id": "one"}, {"Id": "two"}])
        self.assertEqual(
            sf._make_request.call_args_list,
            [
                call("GET", url, headers=headers, params=params),
                call("GET", f"{instance}{first['nextRecordsUrl']}", headers=headers, params=None),
            ],
        )
