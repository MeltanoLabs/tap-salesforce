from unittest.mock import Mock

import pytest
from requests import Response
from requests.exceptions import HTTPError, Timeout

from tap_salesforce.salesforce.bulk import Bulk


def make_bulk(error):
    sf = Mock(instance_url="https://example.invalid")
    sf.auth.bulk_headers = {}
    sf._make_request.side_effect = error
    return Bulk(sf)


def error_response(content_type, body):
    response = Response()
    response.status_code = 400
    if content_type is not None:
        response.headers["Content-Type"] = content_type
    response._content = body
    return HTTPError("Job lookup failed", response=response)


@pytest.mark.parametrize(
    "error",
    [
        Timeout("Job lookup timed out"),
        error_response(None, b"service unavailable"),
        error_response("application/json", b"not json"),
        error_response("application/json", b'{"message":"service unavailable"}'),
    ],
)
def test_bulk_job_probe_preserves_request_error(error):
    with pytest.raises(type(error)) as raised:
        make_bulk(error).job_exists("job")

    assert raised.value is error


def test_bulk_job_probe_recognizes_invalid_job_with_json_charset():
    error = error_response("application/json; charset=UTF-8", b'{"exceptionCode":"InvalidJob"}')

    assert make_bulk(error).job_exists("job") is False
