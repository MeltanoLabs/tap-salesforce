from unittest import TestCase
from unittest.mock import patch

from tap_salesforce.salesforce import Salesforce
from tap_salesforce.salesforce.bulk import Bulk
from tap_salesforce.salesforce.bulk2 import Bulk2
from tap_salesforce.salesforce.rest import Rest


class TestApiVersion(TestCase):
    @patch("tap_salesforce.salesforce.SalesforceAuth.from_credentials")
    def test_versioned_endpoints(self, auth):
        auth.return_value.instance_url = "https://example.salesforce.com"

        for config, version in (({}, "60.0"), ({"api_version": "62.0"}, "62.0")):
            with self.subTest(config=config):
                sf = Salesforce(credentials=None, **config)
                root = sf.instance_url
                self.assertEqual(
                    sf.data_url.format(root, "sobjects"),
                    f"{root}/services/data/v{version}/sobjects",
                )
                self.assertEqual(
                    Bulk(sf).bulk_url.format(root, "job"),
                    f"{root}/services/async/{version}/job",
                )
                self.assertEqual(
                    Bulk2(sf).bulk_url.format(root),
                    f"{root}/services/data/v{version}/jobs/query",
                )
                rest = Rest(sf)
                with patch.object(rest, "_sync_records", return_value=iter(())) as sync:
                    list(rest._query_recur("SELECT Id FROM Account", {}, None))
                self.assertEqual(
                    sync.call_args.args[0],
                    f"{root}/services/data/v{version}/queryAll",
                )
