from __future__ import annotations

import logging

from asgiref.sync import iscoroutinefunction, markcoroutinefunction

from query_doctor.collector import QueryCollector
from query_doctor.conf import get_config
from query_doctor.reporter import format_text_report

logger = logging.getLogger("query_doctor")


class QueryDoctorMiddleware:
    sync_capable = True
    async_capable = True

    def __init__(self, get_response):
        self.get_response = get_response
        self._is_async = iscoroutinefunction(get_response)
        if self._is_async:
            markcoroutinefunction(self)

    def _should_skip(self, request, cfg: dict) -> bool:
        if not cfg["ENABLED"]:
            return True
        path = getattr(request, "path", "")
        return any(path.startswith(prefix) for prefix in cfg["IGNORE_PATHS"])

    def _finalize(self, request, response, collector: QueryCollector, cfg: dict) -> None:
        report = collector.report()
        if cfg["ATTACH_HEADERS"]:
            response["X-Query-Doctor-Count"] = str(report.total_queries)
            response["X-Query-Doctor-Time-Ms"] = f"{report.total_ms:.1f}"
            response["X-Query-Doctor-Issues"] = str(len(report.issues))
        if report.issues:
            label = f"{request.method} {request.path}"
            logger.warning(format_text_report(report, label=label))

    def __call__(self, request):
        cfg = get_config()
        if self._should_skip(request, cfg):
            return self.get_response(request)
        if self._is_async:
            return self._acall(request, cfg)
        with QueryCollector(config=cfg) as collector:
            response = self.get_response(request)
        self._finalize(request, response, collector, cfg)
        return response

    async def _acall(self, request, cfg: dict):
        with QueryCollector(config=cfg) as collector:
            response = await self.get_response(request)
        self._finalize(request, response, collector, cfg)
        return response
