import asyncio
from unittest.mock import Mock

import pytest

from tap_salesforce import CONFIG, sync_catalog_entry


@pytest.mark.parametrize("threshold", [0, -1, 1.5, True, "invalid"])
def test_invalid_checkpoint_interval_fails_before_emitting_state(monkeypatch, threshold):
    monkeypatch.setitem(CONFIG, "state_message_threshold", threshold)
    entry = {
        "stream": "Account",
        "tap_stream_id": "Account",
        "schema": {"type": "object", "properties": {}},
        "metadata": [{"breadcrumb": [], "metadata": {"selected": True, "replication-key": "SystemModstamp"}}],
    }
    write_state = Mock()
    sync_stream = Mock()
    monkeypatch.setattr("tap_salesforce.singer.write_state", write_state)
    monkeypatch.setattr("tap_salesforce.singer.write_schema", Mock())
    monkeypatch.setattr("tap_salesforce.singer.write_message", Mock())
    monkeypatch.setattr("tap_salesforce.sync_stream", sync_stream)

    with pytest.raises(ValueError, match="state_message_threshold must be a positive integer"):
        asyncio.run(sync_catalog_entry(Mock(), entry, {}))

    write_state.assert_not_called()
    sync_stream.assert_not_called()
