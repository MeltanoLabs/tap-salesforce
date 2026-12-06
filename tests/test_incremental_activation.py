"""Regression coverage for version activation during incremental sync."""

import asyncio
import unittest
from contextlib import ExitStack
from unittest.mock import Mock, patch

import tap_salesforce


class IncrementalActivationTest(unittest.TestCase):
    def test_only_uninitialized_incremental_stream_activates(self):
        entry = {
            "stream": "Account",
            "tap_stream_id": "Account",
            "metadata": [{"breadcrumb": [], "metadata": {"selected": True, "replication-key": "SystemModstamp"}}],
            "schema": {"type": "object", "properties": {}},
        }

        for version in (None, 7):
            with self.subTest(version=version):
                bookmark = {"SystemModstamp": "2026-10-01T00:00:00Z"}
                if version is not None:
                    bookmark["version"] = version
                state = {"bookmarks": {"Account": bookmark}}

                with ExitStack() as patches:
                    patches.enter_context(patch.object(tap_salesforce, "CONFIG", {}))
                    sync = patches.enter_context(patch.object(tap_salesforce, "sync_stream"))
                    patches.enter_context(patch.object(tap_salesforce.singer, "write_schema"))
                    patches.enter_context(patch.object(tap_salesforce.singer, "write_state"))
                    message = patches.enter_context(patch.object(tap_salesforce.singer, "write_message"))
                    asyncio.run(tap_salesforce.sync_catalog_entry(Mock(), entry, state))

                sync.assert_called_once()
                if version is None:
                    message.assert_called_once()
                    activation = message.call_args[0][0]
                    self.assertEqual(activation.version, bookmark["version"])
                else:
                    message.assert_not_called()
                    self.assertEqual(bookmark["version"], version)
