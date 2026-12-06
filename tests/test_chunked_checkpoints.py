"""Check that Bulk API chunking state stays with its stream."""

import unittest
from unittest.mock import Mock, patch

from tap_salesforce.sync import sync_records


def catalog(name):
    return {
        "stream": name,
        "tap_stream_id": name,
        "metadata": [{"breadcrumb": [], "metadata": {"replication-key": "Updated"}}],
        "schema": {"type": "object", "properties": {"Updated": {"type": "string"}}},
    }


class ChunkedCheckpointTests(unittest.TestCase):
    def test_unchunked_stream_checkpoints_while_other_stream_is_chunked(self):
        salesforce = Mock(pk_chunking=False)
        salesforce.get_start_date.return_value = "2025-01-01T00:00:00Z"
        checkpoint = "2026-01-01T00:00:00Z"
        state = {"bookmarks": {"Chunked": {"JobID": "job", "BatchIDs": ["batch"]}}}

        def query(entry, state):
            if entry["stream"] == "Chunked":
                salesforce.pk_chunking = True
                sync_records(salesforce, catalog("Unchunked"), state, Mock(value=1), 1)
                yield {"Updated": checkpoint}
                self.assertNotIn("Updated", state["bookmarks"]["Chunked"])
            else:
                yield {"Updated": checkpoint}
                self.assertEqual(state["bookmarks"]["Unchunked"]["Updated"], checkpoint)

        salesforce.query.side_effect = query
        with patch("tap_salesforce.sync.singer.write_message"), patch("tap_salesforce.sync.singer.write_state"):
            sync_records(salesforce, catalog("Chunked"), state, Mock(value=1), 1)

        self.assertNotIn("JobID", state["bookmarks"]["Chunked"])
        self.assertNotIn("BatchIDs", state["bookmarks"]["Chunked"])
        self.assertTrue(state["bookmarks"]["Chunked"]["Updated"].startswith("2026-01-01"))

    def test_interrupted_chunked_stream_retains_resume_state(self):
        salesforce = Mock()
        salesforce.get_start_date.return_value = "2025-01-01T00:00:00Z"
        bookmark = {"JobID": "job", "BatchIDs": ["batch"], "Updated": "2025-01-01T00:00:00Z"}
        state = {"bookmarks": {"Chunked": bookmark}}

        def query():
            yield {"Updated": "2026-01-01T00:00:00Z"}
            raise RuntimeError("interrupted")

        salesforce.query.return_value = query()
        with patch("tap_salesforce.sync.singer.write_message"), self.assertRaisesRegex(RuntimeError, "interrupted"):
            sync_records(salesforce, catalog("Chunked"), state, Mock(value=1), 1)

        self.assertEqual(bookmark["JobID"], "job")
        self.assertEqual(bookmark["BatchIDs"], ["batch"])
        self.assertEqual(bookmark["Updated"], "2025-01-01T00:00:00Z")
        self.assertEqual(bookmark["JobHighestBookmarkSeen"], "2026-01-01T00:00:00.000000Z")
