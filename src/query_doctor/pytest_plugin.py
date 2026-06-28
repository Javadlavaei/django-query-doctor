from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

import pytest

from query_doctor.collector import QueryCollector


class QueryDoctorHelper:
    @contextmanager
    def assert_no_n_plus_one(self, *, threshold: int = 3) -> Iterator[QueryCollector]:
        collector = QueryCollector(config={"N_PLUS_ONE_THRESHOLD": threshold})
        with collector:
            yield collector
        report = collector.report()
        n1_issues = [i for i in report.issues if i.kind == "n_plus_one"]
        if n1_issues:
            details = "; ".join(f"{i.count}x {i.sql_sample} ({i.hint})" for i in n1_issues)
            raise AssertionError(f"Detected N+1 query pattern: {details}")

    @contextmanager
    def assert_max_queries(self, limit: int) -> Iterator[QueryCollector]:
        collector = QueryCollector(config={"MAX_QUERIES": limit})
        with collector:
            yield collector
        count = len(collector.records)
        if count > limit:
            raise AssertionError(f"Expected at most {limit} queries, executed {count}")


@pytest.fixture
def query_doctor() -> QueryDoctorHelper:
    return QueryDoctorHelper()
