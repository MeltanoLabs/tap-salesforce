import json

import pytest

from tap_salesforce.sync import fix_record_anytype


@pytest.mark.parametrize("value", ["NaN", "Infinity", "-inf", "1e999"])
def test_untyped_history_strings_do_not_become_nonfinite_json(value):
    schema = {"properties": {"OldValue": {}, "NewValue": {}}}
    record = fix_record_anytype({"OldValue": value, "NewValue": "1.25"}, schema)

    assert json.loads(json.dumps(record, allow_nan=False)) == {"OldValue": value, "NewValue": 1.25}
