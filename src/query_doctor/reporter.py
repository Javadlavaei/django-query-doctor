from __future__ import annotations

import json

from query_doctor.analyzer import QueryReport


def format_text_report(report: QueryReport, label: str = "") -> str:
    header = f"[query-doctor] {label + ' — ' if label else ''}{report.total_queries} queries in {report.total_ms:.1f}ms"
    if not report.issues:
        return f"{header} (ok)"
    lines = [header]
    for issue in report.issues:
        loc = f" @ {issue.callsite}" if issue.callsite else ""
        lines.append(f"  [{issue.kind.upper()}] {issue.count}x ({issue.total_ms:.1f}ms){loc}")
        lines.append(f"    {issue.hint}")
        if issue.sql_sample:
            snippet = issue.sql_sample[:140]
            lines.append(f"    SQL: {snippet}")
    return "\n".join(lines)


def format_json_report(report: QueryReport) -> str:
    return json.dumps(report.to_dict(), indent=2)
