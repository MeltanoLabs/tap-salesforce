from unittest.mock import Mock

from tap_salesforce.salesforce.bulk import Bulk


def test_empty_bulk_result_list_yields_no_records():
    sf = Mock(instance_url="https://example.invalid")
    sf.auth.bulk_headers = {}
    sf._make_request.return_value.text = "<result-list/>"

    assert list(Bulk(sf).get_batch_results("job", "batch", {"stream": "Account"})) == []
    sf._make_request.assert_called_once()


def test_empty_bulk_result_file_does_not_skip_later_results():
    sf = Mock(instance_url="https://example.invalid")
    sf.auth.bulk_headers = {}
    sf._make_request.side_effect = [
        Mock(text="<result-list><result>empty</result><result>populated</result></result-list>"),
        Mock(iter_content=Mock(return_value=iter(()))),
        Mock(iter_content=Mock(return_value=iter(["Id,Name\n001,Example\n"]))),
    ]

    assert list(Bulk(sf).get_batch_results("job", "batch", {"stream": "Account"})) == [{"Id": "001", "Name": "Example"}]
