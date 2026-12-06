import asyncio
from unittest.mock import Mock

from tap_salesforce import do_sync


def test_sync_can_run_twice_after_an_asyncio_run(monkeypatch):
    asyncio.run(asyncio.sleep(0))
    slices = []

    async def sync_entry(sf, entry, state):
        loop = asyncio.get_running_loop()
        result = await loop.run_in_executor(None, lambda: entry)
        slices.append((loop, result))

    monkeypatch.setattr("tap_salesforce.sync_catalog_entry", sync_entry)
    write_state = Mock()
    monkeypatch.setattr("tap_salesforce.singer.write_state", write_state)

    do_sync(Mock(), {"streams": ["Account"]}, {})
    do_sync(Mock(), {"streams": ["Contact"]}, {})

    assert [stream for _, stream in slices] == ["Account", "Contact"]
    assert slices[0][0] is not slices[1][0]
    assert all(loop.is_closed() for loop, _ in slices)
    assert write_state.call_count == 2
