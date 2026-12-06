from unittest.mock import Mock

import pytest
from requests import Response

from tap_salesforce.salesforce import REST_API_TYPE, Salesforce
from tap_salesforce.salesforce.credentials import PasswordCredentials
from tap_salesforce.salesforce.exceptions import TapSalesforceQuotaExceededError


def test_rest_quota_counts_successful_requests_without_limit_header(monkeypatch):
    sf = Salesforce(
        credentials=PasswordCredentials("test-user", "test-password", "test-token"),
        api_type=REST_API_TYPE,
        quota_percent_per_run=2,
    )
    headerless = Response()
    headerless.status_code = 200
    metered = Response()
    metered.status_code = 200
    metered.headers["Sforce-Limit-Info"] = "api-usage=3/100"
    monkeypatch.setattr(sf.session, "get", Mock(side_effect=[headerless, metered, metered]))
    url = "https://example.invalid/services/data/v60.0/queryAll"

    assert sf._make_request("GET", url) is headerless
    assert sf._make_request("GET", url) is metered

    with pytest.raises(TapSalesforceQuotaExceededError, match="has made 3 REST requests"):
        sf._make_request("GET", url)
