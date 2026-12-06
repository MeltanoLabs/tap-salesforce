"""Verify fallback from expired resumable Salesforce jobs."""

import asyncio
import unittest
from contextlib import ExitStack
from unittest.mock import Mock, patch

import tap_salesforce


class ExpiredBulkJobTests(unittest.TestCase):
    def test_expired_job_restarts_from_committed_bookmark(self):
        entry = {
            "stream": "Account",
            "tap_stream_id": "Account",
            "metadata": [{"breadcrumb": [], "metadata": {"selected": True, "replication-key": "SystemModstamp"}}],
            "schema": {"type": "object", "properties": {}},
        }
        committed = "2025-01-01T00:00:00Z"
        bookmark = {
            "version": 7,
            "SystemModstamp": committed,
            "JobID": "expired",
            "BatchIDs": ["batch"],
            "JobHighestBookmarkSeen": "2026-01-01T00:00:00Z",
        }
        state = {"bookmarks": {"Account": bookmark}}
        salesforce = Mock()

        def fresh_sync(sf, catalog, state, threshold):
            self.assertIs(sf, salesforce)
            self.assertIs(catalog, entry)
            self.assertEqual(state["bookmarks"]["Account"], {"version": 7, "SystemModstamp": committed})

        with ExitStack() as patches:
            bulk = patches.enter_context(patch("tap_salesforce.sync.Bulk"))
            bulk.return_value.job_exists.return_value = False
            patches.enter_context(patch.object(tap_salesforce.singer, "write_schema"))
            patches.enter_context(patch.object(tap_salesforce.singer, "write_state"))
            patches.enter_context(patch.object(tap_salesforce.singer, "write_message"))
            sync = patches.enter_context(patch.object(tap_salesforce, "sync_stream", side_effect=fresh_sync))
            asyncio.run(tap_salesforce.sync_catalog_entry(salesforce, entry, state))

        bulk.return_value.job_exists.assert_called_once_with("expired")
        sync.assert_called_once()

    def test_existing_job_resumes_without_starting_another_query(self):
        entry = {
            "stream": "Account",
            "tap_stream_id": "Account",
            "metadata": [{"breadcrumb": [], "metadata": {"selected": True, "replication-key": "SystemModstamp"}}],
            "schema": {"type": "object", "properties": {}},
        }
        highest = "2026-01-01T00:00:00.000000Z"
        state = {
            "bookmarks": {
                "Account": {"version": 7, "JobID": "active", "BatchIDs": [], "JobHighestBookmarkSeen": highest}
            }
        }
        with ExitStack() as patches:
            bulk = patches.enter_context(patch("tap_salesforce.sync.Bulk"))
            bulk.return_value.job_exists.return_value = True
            patches.enter_context(patch.object(tap_salesforce.singer, "write_schema"))
            patches.enter_context(patch.object(tap_salesforce.singer, "write_state"))
            sync = patches.enter_context(patch.object(tap_salesforce, "sync_stream"))
            asyncio.run(tap_salesforce.sync_catalog_entry(Mock(), entry, state))

        sync.assert_not_called()
        self.assertEqual(state["bookmarks"]["Account"], {"version": 7, "SystemModstamp": highest})
