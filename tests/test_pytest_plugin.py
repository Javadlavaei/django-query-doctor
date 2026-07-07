import pytest

from tests.testapp.models import Book


def test_assert_no_n_plus_one_fails_on_lazy_fk(query_doctor):
    with pytest.raises(AssertionError, match="N\+1"):
        with query_doctor.assert_no_n_plus_one(threshold=3):
            _ = [b.author.name for b in Book.objects.all()]


def test_assert_no_n_plus_one_passes_with_select_related(query_doctor):
    with query_doctor.assert_no_n_plus_one(threshold=3):
        _ = [b.author.name for b in Book.objects.select_related("author").all()]


def test_assert_max_queries_enforces_limit(query_doctor):
    with pytest.raises(AssertionError, match="at most 2"):
        with query_doctor.assert_max_queries(2):
            _ = [b.author.name for b in Book.objects.all()]
