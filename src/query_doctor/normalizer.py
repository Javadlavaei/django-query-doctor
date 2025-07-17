from __future__ import annotations

import re

STRING_RE = re.compile(r"'(?:''|[^'])*'")
NUMBER_RE = re.compile(r"\b\d+(?:\.\d+)?\b")
IN_LIST_RE = re.compile(r"\bIN\s*\([^)]+\)", re.IGNORECASE)
WHITESPACE_RE = re.compile(r"\s+")
FROM_TABLE_RE = re.compile(r'\bFROM\s+[`"]?([A-Za-z0-9_.]+)[`"]?', re.IGNORECASE)


def fingerprint_sql(sql: str) -> str:
    text = STRING_RE.sub("?", sql)
    text = NUMBER_RE.sub("?", text)
    text = IN_LIST_RE.sub("IN (?)", text)
    text = text.replace("%s", "?")
    return WHITESPACE_RE.sub(" ", text).strip()


def extract_query_kind(sql: str) -> str:
    stripped = sql.lstrip()
    if not stripped:
        return "OTHER"
    token = stripped.split(None, 1)[0].upper()
    if token in {"SELECT", "INSERT", "UPDATE", "DELETE"}:
        return token
    return "OTHER"


def extract_table(sql: str) -> str | None:
    match = FROM_TABLE_RE.search(sql)
    if not match:
        return None
    return match.group(1)
