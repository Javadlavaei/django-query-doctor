import os

import django
import pytest
from django.core.management import call_command


def pytest_configure():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "tests.settings")
    django.setup()


@pytest.fixture(autouse=True)
def _seed_db():
    call_command("migrate", "--run-syncdb", verbosity=0)
    from tests.testapp.models import Author, Book

    Book.objects.all().delete()
    Author.objects.all().delete()
    for i in range(4):
        author = Author.objects.create(name=f"Author {i}")
        Book.objects.create(title=f"Book {i}", author=author)
    yield
