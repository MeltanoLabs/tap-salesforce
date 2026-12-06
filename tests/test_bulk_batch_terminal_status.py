from unittest.mock import Mock

import pytest

from tap_salesforce.salesforce.bulk import Bulk
from tap_salesforce.salesforce.exceptions import TapSalesforceExceptionError


@pytest.mark.parametrize(
    ("status", "message"),
    [
        ({"state": "Not Processed", "stateMessage": "Batch was not processed"}, "Batch was not processed"),
        ({"state": "Failed"}, "Failed"),
    ],
)
def test_bulk_query_reports_terminal_status_without_fetching_results(monkeypatch, status, message):
    bulk = Bulk(Mock())
    monkeypatch.setattr(bulk, "_create_job", Mock(return_value="job"))
    monkeypatch.setattr(bulk, "_add_batch", Mock(return_value="batch"))
    monkeypatch.setattr(bulk, "_close_job", Mock())
    monkeypatch.setattr(bulk, "_get_batch", Mock(return_value=status))
    get_results = Mock(return_value=[])
    monkeypatch.setattr(bulk, "get_batch_results", get_results)

    with pytest.raises(TapSalesforceExceptionError, match=message):
        list(bulk._bulk_query({"stream": "Account"}, {}))

    get_results.assert_not_called()
