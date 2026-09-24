# django-query-doctor

Detect N+1, duplicate, and slow ORM queries in Django views and pytest suites.

## Install

```bash
pip install .
```

## Middleware (dev)

```python
MIDDLEWARE = [
    "query_doctor.middleware.QueryDoctorMiddleware",
    # ...
]

QUERY_DOCTOR = {
    "ENABLED": DEBUG,
    "N_PLUS_ONE_THRESHOLD": 3,
    "SLOW_QUERY_MS": 50.0,
    "MAX_QUERIES": 40,
    "ATTACH_HEADERS": True,
}
```

Example warning log:

```text
[query-doctor] GET /books/ — 5 queries in 12.4ms
  [N_PLUS_ONE] 4x (9.8ms) @ views.py:18 in book_list
    Repeated filter query on 'library_author' (4x). Consider prefetch_related() or select_related().
    SQL: SELECT "library_author"."id", "library_author"."name" FROM "library_author" WHERE "library_author"."id" = ? LIMIT ?
```

## Context Manager

```python
from query_doctor import diagnose_queries

with diagnose_queries(N_PLUS_ONE_THRESHOLD=3) as doctor:
    rows = [b.author.name for b in Book.objects.all()]

print(doctor.report().issues)
```

## Pytest Plugin

The package registers a `query_doctor` fixture automatically:

```python
def test_book_list_no_n_plus_one(query_doctor):
    with query_doctor.assert_no_n_plus_one():
        names = [b.author.name for b in Book.objects.select_related("author")]
    assert names

def test_book_list_budget(query_doctor):
    with query_doctor.assert_max_queries(3):
        list(Book.objects.select_related("author"))
```

## License

MIT
