from __future__ import annotations

import time
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Self

from django.db import connection

from query_doctor.analyzer import QueryRecord, QueryReport, analyze_queries
from query_doctor.conf import get_config
from query_doctor.stack import capture_callsite


class QueryCollector:
    def __init__(self, *, db_connection=None, config: dict | None = None):
        self._conn = db_connection or connection
        self._cfg = get_config(config)
        self.records: list[QueryRecord] = []
        self._wrapper_cm = None

    def _execute_wrapper(self, execute, sql, params, many, context):
        start = time.perf_counter()
        try:
            return execute(sql, params, many, context)
        finally:
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            self.records.append(
                QueryRecord(
                    sql=sql,
                    duration_ms=elapsed_ms,
                    callsite=capture_callsite(),
                    params_repr=repr(params),
                )
            )

    def __enter__(self) -> Self:
        self._wrapper_cm = self._conn.execute_wrapper(self._execute_wrapper)
        self._wrapper_cm.__enter__()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._wrapper_cm is not None:
            self._wrapper_cm.__exit__(exc_type, exc, tb)
            self._wrapper_cm = None

    def report(self) -> QueryReport:
        return analyze_queries(
            self.records,
            n_plus_one_threshold=self._cfg["N_PLUS_ONE_THRESHOLD"],
            slow_query_ms=self._cfg["SLOW_QUERY_MS"],
            max_queries=self._cfg["MAX_QUERIES"],
        )


@contextmanager
def diagnose_queries(**config_overrides) -> Iterator[QueryCollector]:
    collector = QueryCollector(config=config_overrides)
    with collector:
        yield collector
