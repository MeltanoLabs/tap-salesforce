import asyncio
from unittest.mock import Mock

import pytest

from tap_salesforce import sync_catalog_entry
from tap_salesforce.salesforce import Salesforce


@pytest.mark.parametrize(("select_by_default", "fields"), [(False, ["Id"]), (True, ["Id", "Name"])])
def test_emitted_schema_matches_selected_query_fields(monkeypatch, select_by_default, fields):
    sf = Salesforce.__new__(Salesforce)
    sf.select_fields_by_default = select_by_default
    entry = {
        "stream": "Account",
        "tap_stream_id": "Account",
        "schema": {
            "type": "object",
            "properties": {"Id": {"type": "string"}, "Name": {"type": "string"}},
        },
        "metadata": [
            {"breadcrumb": [], "metadata": {"selected": True, "table-key-properties": ["Id"]}},
            {"breadcrumb": ["properties", "Id"], "metadata": {"inclusion": "automatic"}},
            {"breadcrumb": ["properties", "Name"], "metadata": {"inclusion": "available"}},
        ],
    }
    write_schema = Mock()
    monkeypatch.setattr("tap_salesforce.singer.write_schema", write_schema)
    monkeypatch.setattr("tap_salesforce.singer.write_state", Mock())
    monkeypatch.setattr("tap_salesforce.singer.write_message", Mock())
    monkeypatch.setattr("tap_salesforce.sync_stream", Mock())

    asyncio.run(sync_catalog_entry(sf, entry, {}))

    assert sf._build_query_string(entry, None) == f"SELECT {','.join(fields)} FROM Account"
    assert list(write_schema.call_args.args[1]["properties"]) == fields
