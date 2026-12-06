"""Exercise untyped Salesforce values through Singer record output."""

import unittest
from unittest.mock import Mock, patch

from tap_salesforce.salesforce import Salesforce
from tap_salesforce.sync import resume_syncing_bulk_query, sync_records


class UntypedValueTests(unittest.TestCase):
    def test_sync_preserves_untyped_values_only_when_enabled(self):
        values = ["001234", "2435_23", "false", "", None]
        cases = [(False, [1234.0, 243523.0, False, None, None]), (True, values)]
        entry = {
            "stream": "AccountHistory",
            "tap_stream_id": "AccountHistory",
            "metadata": [],
            "schema": {"type": "object", "properties": {"OldValue": {}, "Id": {"type": "integer"}}},
        }
        for preserve, expected in cases:
            with self.subTest(preserve=preserve):
                with patch("tap_salesforce.salesforce.SalesforceAuth.from_credentials"):
                    sf = Salesforce(preserve_untyped_values=preserve)
                rows = [{"OldValue": value, "Id": "1"} for value in values]
                with patch.object(sf, "query", return_value=rows), patch(
                    "tap_salesforce.sync.singer.write_message"
                ) as write:
                    sync_records(sf, entry, {}, Mock(), 1000)

                records = [call[0][0].record for call in write.call_args_list if hasattr(call[0][0], "record")]
                self.assertEqual(records, [{"OldValue": value, "Id": 1} for value in expected])

    def test_resumed_bulk_query_preserves_untyped_values(self):
        entry = {
            "stream": "AccountHistory",
            "tap_stream_id": "AccountHistory",
            "metadata": [],
            "schema": {"type": "object", "properties": {"OldValue": {}}},
        }
        bookmark = {"BatchIDs": ["batch"], "JobHighestBookmarkSeen": "2026-10-01T00:00:00Z"}
        state = {"bookmarks": {"AccountHistory": bookmark}}
        with patch("tap_salesforce.salesforce.SalesforceAuth.from_credentials"):
            sf = Salesforce(preserve_untyped_values="true")
        with patch("tap_salesforce.sync.Bulk") as bulk, patch("tap_salesforce.sync.singer.write_message") as write:
            bulk.return_value.get_batch_results.return_value = [{"OldValue": "000123"}]
            resume_syncing_bulk_query(sf, entry, "job", state, Mock())

        self.assertEqual(write.call_args[0][0].record, {"OldValue": "000123"})
