"""ПР9: семантика ORM, перенос, пагинация и число запросов."""
import hashlib

from tests.http_clients import StaffClient as Client

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.db.models.deletion import ProtectedError
from django.test.utils import CaptureQueriesContext

from achievements_web import queries
from achievements_web.management.commands import import_legacy
from achievements_web.models import Achievement, Category, Confirmation
from students.models import Student
pytest_plugins = ["tests.test_database"]

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("data,ids", [
    ({"q": "ЗАБЕГ"}, [1]), ({"q": "АННА"}, [2, 1]),
    ({"q": "100%_!"}, [5]), ({"q": "' OR 1=1 --"}, []),
    ({"q": "наука", "title_only": True}, []),
    ({"category": 2, "student": 1}, [2]),
    ({"status": "Без статуса"}, [5]),
    ({"exclude_rejected": True}, [5, 4, 2, 1]),
    ({"sort": "newest"}, [5, 4, 3, 2, 1]),
])
def test_orm_search(portfolio, data, ids):
    assert list(queries.search(data).values_list("pk", flat=True)) == ids


def test_import_repeatable_readonly_and_conflict_rolls_back(portfolio):
    _, source = portfolio
    before = hashlib.sha256(source.read_bytes()).hexdigest()
    assert import_legacy.import_legacy(source)["achievements"] == 5
    assert Achievement.objects.count() == 5
    item = Achievement.objects.get(pk=5)
    item.title = "Локальная правка"
    item.save()
    with pytest.raises(CommandError, match="Конфликт"):
        import_legacy.import_legacy(source)
    assert Achievement.objects.get(pk=5).title == "Локальная правка"
    assert hashlib.sha256(source.read_bytes()).hexdigest() == before


def test_orm_statistics(portfolio):
    categories = {row.pk: row for row in queries.category_statistics()}
    assert categories[3].total == 0
    assert categories[1].total_points == 10
    students = {row.pk: row for row in queries.student_statistics()}
    assert students[1].total_points == 30
    assert students[2].total_points == 0
    assert students[3].total == 0
    assert queries.point_summary() == {
        "average": 15.0, "minimum": 10, "maximum": 20,
    }
    assert queries.activity() == {
        "active_students_count": 2, "no_achievements_count": 1,
    }


def test_relations_protect_and_cascade(portfolio):
    with pytest.raises(ProtectedError):
        Student.objects.get(pk=1).delete()
    with pytest.raises(ProtectedError):
        Category.objects.get(pk=1).delete()
    Achievement.objects.get(pk=1).delete()
    assert not Confirmation.objects.filter(achievement_id=1).exists()


def test_orm_crud_and_related_names(portfolio):
    item = Achievement.objects.create(
        student_id=3, category_id=3, title="Эскиз")
    assert Student.objects.get(pk=3).achievements.get().pk == item.pk
    item.title = "Новый эскиз"
    item.save(update_fields=["title"])
    assert queries.search({"q": "НОВЫЙ ЭСКИЗ"}).get().pk == item.pk
    item.delete()
    assert not queries.search({"q": "НОВЫЙ ЭСКИЗ"}).exists()


def test_no_n_plus_one(portfolio):
    with CaptureQueriesContext(connection) as captured:
        for item in queries.achievement_list():
            _ = (
                item.student_name,
                item.category_name,
                item.status,
                item.points)
    assert len(captured) == 1


def test_pagination_preserves_filters(portfolio):
    for n in range(14):
        Achievement.objects.create(student_id=1, category_id=1,
                                   title=f"Забег номер {n}")
    response = Client().get("/achievements/search/", {
        "q": "забег", "category": 1, "sort": "title", "page": 2,
    })
    assert response.status_code == 200
    assert response.context["page_obj"].number == 2
    assert len(response.context["achievements"]) == 6
    assert "category=1" in response.context["pagination_query"]
    assert "page=" not in response.context["pagination_query"]
    assert Client().get("/achievements/?page=wrong").status_code == 200
    assert Client().get("/achievements/?page=999").status_code == 200
    response = Client().get("/achievements/search/?sort=__class__")
    assert response.status_code == 400


def test_migrations_are_current():
    call_command("makemigrations", check=True, dry_run=True, verbosity=0)
