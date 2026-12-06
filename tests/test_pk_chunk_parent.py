import pytest

from tap_salesforce.salesforce.bulk import find_parent


@pytest.mark.parametrize(
    ("stream", "parent"),
    [
        ("HistoryArchive__History", "HistoryArchive__c"),
        ("FieldHistoryArchive__FieldHistory", "FieldHistoryArchive__c"),
        ("CleanInfoArchiveCleanInfo", "CleanInfoArchive"),
        ("AccountHistory", "Account"),
    ],
)
def test_find_pk_chunk_parent_removes_only_the_trailing_suffix(stream, parent):
    assert find_parent(stream) == parent
