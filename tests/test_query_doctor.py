from django.http import HttpResponse
from django.test import RequestFactory

from query_doctor import QueryRecord, analyze_queries, diagnose_queries
from query_doctor.middleware import QueryDoctorMiddleware
from query_doctor.normalizer import extract_table, fingerprint_sql
from query_doctor.reporter import format_text_report
from tests.testapp.models import Author, Book


def test_fingerprint_collapses_literals_and_in_clauses():
    a = fingerprint_sql("SELECT * FROM \"books\" WHERE \"id\" = 42 AND \"name\" = 'foo'")
    b = fingerprint_sql("SELECT * FROM \"books\" WHERE \"id\" = 99 AND \"name\" = 'bar'")
    assert a == b
    assert fingerprint_sql("SELECT * FROM t WHERE id IN (1, 2, 3)") == "SELECT * FROM t WHERE id IN (?)"
    assert extract_table('SELECT "id" FROM "testapp_author" WHERE "id" = 1') == "testapp_author"


def test_detects_real_orm_n_plus_one():
    with diagnose_queries(N_PLUS_ONE_THRESHOLD=3) as doctor:
        names = [book.author.name for book in Book.objects.all()]
    assert len(names) == 4
    report = doctor.report()
    assert report.has_n_plus_one
    n1 = next(i for i in report.issues if i.kind == "n_plus_one")
    assert n1.count == 4
    assert "select_related" in n1.hint


def test_select_related_clears_n_plus_one():
    with diagnose_queries(N_PLUS_ONE_THRESHOLD=3) as doctor:
        names = [book.author.name for book in Book.objects.select_related("author").all()]
    assert len(names) == 4
    report = doctor.report()
    assert not report.has_n_plus_one
    assert report.total_queries == 1


def test_detects_duplicate_and_slow_queries():
    records = [
        QueryRecord(sql="SELECT * FROM app_item WHERE id = 1", duration_ms=1.2, callsite="a.py:1"),
        QueryRecord(sql="SELECT * FROM app_item WHERE id = 1", duration_ms=0.8, callsite="a.py:2"),
        QueryRecord(sql="SELECT * FROM app_report", duration_ms=85.5, callsite="b.py:9"),
    ]
    report = analyze_queries(records, n_plus_one_threshold=3, slow_query_ms=50.0, max_queries=10)
    kinds = {i.kind for i in report.issues}
    assert "duplicate" in kinds
    assert "slow" in kinds
    rendered = format_text_report(report, label="GET /items/")
    assert "DUPLICATE" in rendered
    assert "SLOW" in rendered


def test_middleware_attaches_headers():
    rf = RequestFactory()
    req = rf.get("/authors/")

    def view(_request):
        list(Author.objects.all())
        return HttpResponse("ok")

    resp = QueryDoctorMiddleware(view)(req)
    assert resp["X-Query-Doctor-Count"] == "1"
    assert resp["X-Query-Doctor-Issues"] == "0"
