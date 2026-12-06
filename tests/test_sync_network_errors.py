from unittest.mock import Mock

import pytest
from requests import Response, Timeout
from requests.exceptions import HTTPError

from tap_salesforce.sync import sync_stream


@pytest.mark.parametrize("with_response", [False, True])
def test_sync_stream_preserves_request_error(monkeypatch, with_response):
    if with_response:
        response = Response()
        response.status_code = 503
        response._content = b"service unavailable"
        error = HTTPError("query failed", response=response)
    else:
        error = Timeout("query timed out")
    monkeypatch.setattr("tap_salesforce.sync.sync_records", Mock(side_effect=error))

    with pytest.raises(Exception, match=f"Error syncing Account: {error}") as raised:
        sync_stream(Mock(), {"stream": "Account"}, {}, 1000)

    assert raised.value.__cause__ is error
    if with_response:
        assert "service unavailable" in str(raised.value)
