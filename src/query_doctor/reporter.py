from __future__ import annotations

import json

from query_doctor.analyzer import QueryReport


def format_text_report(report: QueryReport, label: str = "", *, color: bool = False) -> str:
    header = f"[query-doctor] {label + ' — ' if label else ''}{report.total_queries} queries in {report.total_ms:.1f}ms"
    if not report.issues:
        return f"{header} (ok)"
    lines = [header]
    colors = {"n_plus_one": "\033[31m", "slow": "\033[33m", "duplicate": "\033[36m"}
    reset = "\033[0m"
    for issue in report.issues:
        loc = f" @ {issue.callsite}" if issue.callsite else ""
        tag = f"[{issue.kind.upper()}]"
        if color and issue.kind in colors:
            tag = f"{colors[issue.kind]}{tag}{reset}"
        lines.append(f"  {tag} {issue.count}x ({issue.total_ms:.1f}ms){loc}")
        lines.append(f"    {issue.hint}")
        if issue.sql_sample:
            lines.append(f"    SQL: {issue.sql_sample[:140]}")
    return "\n".join(lines)


def format_json_report(report: QueryReport) -> str:
    return json.dumps(report.to_dict(), indent=2)
