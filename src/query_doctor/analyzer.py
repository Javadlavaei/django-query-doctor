from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from query_doctor.normalizer import extract_query_kind, extract_table, fingerprint_sql


@dataclass(frozen=True)
class QueryRecord:
    sql: str
    duration_ms: float
    callsite: str | None = None
    params_repr: str = ""

    @property
    def fingerprint(self) -> str:
        return fingerprint_sql(self.sql)

    @property
    def kind(self) -> str:
        return extract_query_kind(self.sql)


@dataclass(frozen=True)
class Issue:
    kind: str
    count: int
    total_ms: float
    sql_sample: str
    callsite: str | None
    hint: str

    def to_dict(self) -> dict[str, object]:
        return {
            "kind": self.kind,
            "count": self.count,
            "total_ms": round(self.total_ms, 2),
            "sql_sample": self.sql_sample,
            "callsite": self.callsite,
            "hint": self.hint,
        }


@dataclass
class QueryReport:
    total_queries: int
    total_ms: float
    issues: list[Issue] = field(default_factory=list)

    @property
    def has_n_plus_one(self) -> bool:
        return any(i.kind == "n_plus_one" for i in self.issues)

    def to_dict(self) -> dict[str, object]:
        return {
            "total_queries": self.total_queries,
            "total_ms": round(self.total_ms, 2),
            "issues": [i.to_dict() for i in self.issues],
        }


def _suggest_hint(sample_sql: str, count: int) -> str:
    table = extract_table(sample_sql)
    target = f" on '{table}'" if table else ""
    if "WHERE" in sample_sql.upper() and "LIMIT 1" in sample_sql.upper():
        return f"Repeated lookup{target} ({count}x). Consider select_related()."
    if "WHERE" in sample_sql.upper():
        return f"Repeated filter query{target} ({count}x). Consider prefetch_related() or select_related()."
    return f"Query{target} ran {count} times in the same scope."


def analyze_queries(
    records: list[QueryRecord],
    *,
    n_plus_one_threshold: int = 3,
    slow_query_ms: float = 50.0,
    max_queries: int | None = 40,
) -> QueryReport:
    total_ms = sum(r.duration_ms for r in records)
    issues: list[Issue] = []

    by_fp_callsite: dict[tuple[str, str | None], list[QueryRecord]] = defaultdict(list)
    by_exact: dict[tuple[str, str], list[QueryRecord]] = defaultdict(list)

    for rec in records:
        if rec.kind == "SELECT":
            by_fp_callsite[(rec.fingerprint, rec.callsite)].append(rec)
            by_exact[(rec.sql.strip(), rec.params_repr)].append(rec)
        if rec.duration_ms >= slow_query_ms:
            issues.append(
                Issue(
                    kind="slow",
                    count=1,
                    total_ms=rec.duration_ms,
                    sql_sample=rec.sql.strip(),
                    callsite=rec.callsite,
                    hint=f"Query took {rec.duration_ms:.1f}ms (threshold {slow_query_ms:.1f}ms).",
                )
            )

    flagged_n1_fps: set[tuple[str, str | None]] = set()
    for key, group in by_fp_callsite.items():
        if len(group) >= n_plus_one_threshold:
            flagged_n1_fps.add(key)
            issues.append(
                Issue(
                    kind="n_plus_one",
                    count=len(group),
                    total_ms=sum(g.duration_ms for g in group),
                    sql_sample=group[0].fingerprint,
                    callsite=key[1],
                    hint=_suggest_hint(group[0].sql, len(group)),
                )
            )

    for (_sql, _params), group in by_exact.items():
        if len(group) < 2:
            continue
        first = group[0]
        if (first.fingerprint, first.callsite) in flagged_n1_fps:
            continue
        issues.append(
            Issue(
                kind="duplicate",
                count=len(group),
                total_ms=sum(g.duration_ms for g in group),
                sql_sample=first.sql.strip(),
                callsite=first.callsite,
                hint=f"Exact query executed {len(group)} times. Reuse the queryset result or cache it.",
            )
        )

    if max_queries is not None and len(records) > max_queries:
        issues.append(
            Issue(
                kind="high_count",
                count=len(records),
                total_ms=total_ms,
                sql_sample="",
                callsite=None,
                hint=f"Total query count {len(records)} exceeded budget {max_queries}.",
            )
        )

    return QueryReport(total_queries=len(records), total_ms=total_ms, issues=issues)
