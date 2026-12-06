"""Regression coverage for OAuth failures before a response is available."""

from unittest.mock import Mock

import pytest
import requests

from tap_salesforce.salesforce.credentials import OAuthCredentials, SalesforceAuthOAuth


@pytest.mark.parametrize("failure_type", [requests.Timeout, requests.ConnectionError])
def test_oauth_login_preserves_transport_error(failure_type, monkeypatch):
    auth = SalesforceAuthOAuth(OAuthCredentials("client", "secret", "refresh"))
    failure = failure_type("token endpoint unavailable")

    monkeypatch.setattr("tap_salesforce.salesforce.credentials.requests.post", Mock(side_effect=failure))
    monkeypatch.setattr("tap_salesforce.salesforce.credentials.threading.Timer", Mock())

    with pytest.raises(Exception, match="token endpoint unavailable") as caught:
        auth.login()

    assert caught.value.__cause__ is failure
