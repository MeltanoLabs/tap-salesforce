from unittest.mock import Mock

import pytest
from requests import Response

from tap_salesforce.salesforce.bulk import Bulk


@pytest.mark.parametrize(("declared_encoding", "payload_encoding"), [(None, "utf-8"), ("latin-1", "latin-1")])
def test_bulk_results_decode_csv(declared_encoding, payload_encoding):
    response = Response()
    response.encoding = declared_encoding
    response._content = 'Id,Name\r\n001,"Café\r\nsecond line"\r\n'.encode(payload_encoding)
    response._content_consumed = True
    sf = Mock(instance_url="https://example.invalid")
    sf.auth.bulk_headers = {}
    sf._make_request.side_effect = [
        Mock(text="<result-list><result>result-id</result></result-list>"),
        response,
    ]

    records = list(Bulk(sf).get_batch_results("job", "batch", {"stream": "Account"}))

    assert records == [{"Id": "001", "Name": "Café\r\nsecond line"}]
