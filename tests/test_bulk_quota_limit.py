from unittest.mock import Mock

import pytest

from tap_salesforce.salesforce.bulk import Bulk
from tap_salesforce.salesforce.exceptions import TapSalesforceQuotaExceededError


@pytest.mark.parametrize(("percent", "completed"), [(25, 25), (0, 0)])
def test_bulk_query_stops_at_per_run_limit(monkeypatch, percent, completed):
    sf = Mock(
        data_url="{}/{}",
        instance_url="https://example.invalid",
        quota_percent_total=100,
        quota_percent_per_run=percent,
        jobs_completed=completed,
    )
    sf._make_request.return_value.json.return_value = {"DailyBulkApiBatches": {"Max": 100, "Remaining": 75}}
    bulk = Bulk(sf)
    run_query = Mock(return_value=iter(()))
    monkeypatch.setattr(bulk, "_bulk_query", run_query)

    with pytest.raises(TapSalesforceQuotaExceededError, match="quota"):
        list(bulk.query({}, {}))

    run_query.assert_not_called()
    assert sf.jobs_completed == completed
