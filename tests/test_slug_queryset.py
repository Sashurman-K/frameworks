from datetime import date
from urllib.parse import urlsplit

from tests.http_clients import StaffClient as Client

import pytest
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from achievements_web import queries
from achievements_web.forms import ApplicationForm
from achievements_web.models import Achievement, Confirmation
from achievements_web.querysets import AchievementQuerySet
from students.models import Student

pytest_plugins = ["tests.test_database"]
pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("title,prefix", [
    ("Статья по Python", "statya-po-python-"),
    ("Hello World", "hello-world-"),
    ("中文成果", "achievement-"),
    ("щ" * 200, "shch"),
])
def test_generated_slugs_are_valid_distinct_and_bounded(portfolio, title, prefix):
    first = Achievement.objects.create(student_id=3, category_id=3, title=title)
    second = Achievement.objects.create(student_id=3, category_id=3, title=title)
    assert first.slug.startswith(prefix)
    assert first.slug != second.slug
    assert len(first.slug) <= 180 and first.slug.isascii()
    assert Client().get(first.get_absolute_url()).status_code == 200


def test_permalink_survives_title_edit_and_legacy_address_still_works(portfolio):
    item = Achievement.objects.get(pk=1)
    slug, url = item.slug, item.get_absolute_url()
    item.title = "Новое название для старой ссылки"
    item.save(update_fields=["title"])
    item.refresh_from_db()
    assert item.slug == slug and item.get_absolute_url() == url
    assert Client().get(url).context["item"].pk == item.pk
    assert Client().get(f"/achievements/{item.pk}/").status_code == 200
    assert url == reverse("achievements:detail_by_slug", kwargs={"slug": slug})
    assert Client().get("/achievements/no-such-achievement/").status_code == 404


def test_slug_has_database_constraints_and_is_not_a_public_form_field(portfolio):
    item = Achievement.objects.get(pk=1)
    with pytest.raises(IntegrityError), transaction.atomic():
        Achievement.objects.create(student_id=3, category_id=3, title="Дубликат",
                                   slug=item.slug)
    with pytest.raises(IntegrityError), transaction.atomic():
        Achievement.objects.filter(pk=item.pk).update(slug="")
    assert "slug" not in ApplicationForm().fields


def test_cards_and_create_edit_withdraw_redirect_use_permalink(portfolio):
    client = Client()
    data = {"student": 3, "category": 3, "title": "Новая ссылка",
            "slug": "forged-from-post"}
    result = client.post("/achievements/add/", data)
    item = Achievement.objects.get(title=data["title"])
    url = item.get_absolute_url()
    assert result.status_code == 302 and result.url == url
    assert item.slug != data["slug"]
    for path in ("/", "/achievements/", "/students/3/",
                 "/achievements/search/?q=Новая"):
        assert f'href="{url}"' in client.get(path).text
    result = client.post(f"/achievements/{item.pk}/edit/", {
        **data, "title": "Обновлённое название ссылки",
    })
    assert result.url == url
    result = client.post(f"/achievements/{item.pk}/withdraw/")
    assert result.url == url
    item.refresh_from_db()
    assert item.slug in url and item.status == Confirmation.Status.WITHDRAWN


def test_admin_offers_public_slug_url(portfolio, admin_client):
    item = Achievement.objects.get(pk=1)
    result = admin_client.get(
        f"/admin/achievements_web/achievement/{item.pk}/change/",
    )
    assert item.slug in result.text
    link = result.context["absolute_url"]
    assert link
    result = admin_client.get(link)
    assert result.status_code == 302
    assert urlsplit(result.url).path == item.get_absolute_url()


@pytest.mark.parametrize("method,expected", [
    ("pending", [4]), ("confirmed", [2, 1]), ("rejected", [3]),
    ("withdrawn", [6]), ("active", [4, 2, 1]),
    ("not_withdrawn", [5, 4, 3, 2, 1]),
])
def test_manager_status_methods_have_domain_semantics(portfolio, method, expected):
    item = Achievement.objects.create(pk=6, student_id=3, category_id=3,
                                      title="Отозванный результат")
    Confirmation.objects.create(achievement=item, status=Confirmation.Status.WITHDRAWN)
    query = getattr(Achievement.objects, method)()
    assert isinstance(query, AchievementQuerySet)
    assert list(query.values_list("pk", flat=True)) == expected


def test_queryset_date_chaining_reverse_manager_and_lazy_loading(portfolio):
    day = date(2026, 11, 20)
    for pk in (1, 4):
        item = Achievement.objects.get(pk=pk)
        item.achieved_on = day
        item.save(update_fields=["achieved_on"])
    student = Student.objects.get(pk=1)
    with CaptureQueriesContext(connection) as captured:
        query = Achievement.objects.confirmed().for_date(day).with_details()
        assert len(captured) == 0
        assert [(a.pk, a.student_name, a.category_name, a.status, a.points)
                for a in query] == [(1, "Анна", "Спорт", "Подтверждено", 10)]
    assert len(captured) == 1
    assert list(student.achievements.confirmed().for_date(day)) == list(query)
    assert list(Achievement.objects.pending().for_date(day).values_list(
        "pk", flat=True,
    )) == [4]
    assert not Achievement.objects.for_date(date(2000, 1, 1)).exists()


def test_text_search_and_status_pages_use_custom_queryset(portfolio):
    assert list(Achievement.objects.search_text("  АННА  ").values_list(
        "pk", flat=True,
    )) == [2, 1]
    assert not Achievement.objects.search_text("АННА", title_only=True).exists()
    assert isinstance(queries.achievement_list(), AchievementQuerySet)
    assert isinstance(queries.search({"q": "Доклад"}), AchievementQuerySet)
    result = Client().get("/achievements/confirmed/")
    assert isinstance(result.context["achievements"], AchievementQuerySet)
    assert list(result.context["achievements"].values_list("pk", flat=True)) == [2, 1]


@pytest.mark.django_db(transaction=True)
def test_slug_migration_preserves_existing_rows_and_populates_unique_values():
    previous = ("achievements_web",
                "0002_remove_confirmation_confirmation_valid_status_and_more")
    target = ("achievements_web", "0003_achievement_slug")
    executor = MigrationExecutor(connection)
    final_targets = executor.loader.graph.leaf_nodes()
    try:
        executor.migrate([previous])
        apps = executor.loader.project_state([previous]).apps
        student = apps.get_model("students", "Student").objects.create(
            name="Студент миграции", group="ТЕСТ", normalized_name="студент миграции",
        )
        category = apps.get_model("achievements_web", "Category").objects.create(
            name="Наука", normalized_name="наука",
        )
        old = apps.get_model("achievements_web", "Achievement")
        first = old.objects.create(
            student_id=student.pk, category_id=category.pk,
            title="Одинаковое название", normalized_title="одинаковое",
        )
        second = old.objects.create(
            student_id=student.pk, category_id=category.pk,
            title=first.title, normalized_title=first.normalized_title,
        )
        apps.get_model("achievements_web", "Confirmation").objects.create(
            achievement_id=first.pk, status="Подтверждено", points=15,
        )
        before = list(old.objects.values("pk", "title", "student_id", "category_id"))
        executor = MigrationExecutor(connection)
        executor.migrate([target])
        assert list(Achievement.objects.values(
            "pk", "title", "student_id", "category_id",
        )) == before
        assert Achievement.objects.get(pk=first.pk).slug == f"achievement-{first.pk}"
        assert Achievement.objects.get(pk=second.pk).slug == f"achievement-{second.pk}"
        assert Confirmation.objects.get(achievement_id=first.pk).points == 15
    finally:
        MigrationExecutor(connection).migrate(final_targets)
