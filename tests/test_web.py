"""HTTP-проверки веб-интерфейса на временных данных."""
import json
import os
import re

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "student_portfolio.settings")

import django  # noqa: E402
from tests.http_clients import StaffClient as Client  # noqa: E402

import pytest  # noqa: E402
from django.test import override_settings  # noqa: E402

django.setup()

from db.import_json import import_data  # noqa: E402


pytestmark = pytest.mark.django_db


def refresh_database(tmp_path):
    from achievements_web.management.commands import import_legacy
    from achievements_web.models import Achievement, Category
    from students.models import Student
    import_data(tmp_path / "data", tmp_path / "portfolio.sqlite3")
    Achievement.objects.all().delete()
    Student.objects.all().delete()
    Category.objects.all().delete()
    import_legacy.import_legacy(tmp_path / "portfolio.sqlite3")


@pytest.fixture
def client(tmp_path, db):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    records = {
        "students": [{"id": 7, "name": "<script>alert(1)</script>",
                      "group": "ТЕСТ-1"}],
        "categories": [{"id": 2, "name": "Наука"}],
        "achievements": [{"id": 3, "student_id": 7, "category_id": 2,
                          "title": "Публикация"}],
        "confirmations": [{"id": 4, "achievement_id": 3,
                           "status": "Подтверждено", "points": 15}],
    }
    for name, values in records.items():
        (data_dir / f"{name}.json").write_text(
            json.dumps(values, ensure_ascii=False), encoding="utf-8",
        )
    refresh_database(tmp_path)
    with override_settings(PORTFOLIO_DB=tmp_path / "portfolio.sqlite3",
                           ALLOWED_HOSTS=["testserver"]):
        yield Client()


@pytest.mark.parametrize("url", [
    "/", "/students/", "/students/7/",
    "/achievements/", "/achievements/3/",
])
def test_pages(client, url):
    response = client.get(url)
    assert response.status_code == 200
    assert '<nav aria-label="Основная навигация">' in response.text
    assert "<script>" not in response.text


def test_related_data(client):
    response = client.get("/achievements/3/")
    assert "Наука" in response.text
    assert "Подтверждено" in response.text
    assert "15" in response.text
    assert 'href="/students/7/"' in response.text
    assert "&lt;script&gt;" in response.text
    assert "Публикация" in client.get("/students/7/").text


@pytest.mark.parametrize("url", [
    "/missing/", "/students/999/", "/students/abc/",
    "/achievements/999/", "/achievements/abc/",
])
def test_custom_404(client, url):
    response = client.get(url)
    assert response.status_code == 404
    assert "Страница не найдена" in response.text
    assert "Вернуться на главную" in response.text


def test_empty_lists(client, tmp_path):
    for name in ("students", "achievements", "confirmations"):
        (tmp_path / "data" / f"{name}.json").write_text("[]")
    refresh_database(tmp_path)
    assert "Студентов пока нет" in client.get("/students/").text
    assert "Достижений пока нет" in client.get("/achievements/").text


def test_student_without_achievements(client, tmp_path):
    (tmp_path / "data" / "achievements.json").write_text("[]")
    (tmp_path / "data" / "confirmations.json").write_text("[]")
    refresh_database(tmp_path)
    assert "пока нет достижений" in client.get("/students/7/").text


def test_shared_layout_and_assets(client):
    response = client.get("/achievements/")
    assert '/static/homepage/css/style.css' in response.text
    assert '/static/homepage/js/main.js' in response.text
    assert '/static/homepage/img/emblem.svg' in response.text
    assert 'aria-current="page"' in response.text
    assert 'data-filter-input' in response.text


@pytest.mark.parametrize("status, badge", [
    ("Подтверждено", "badge-success"),
    ("Отклонено", "badge-danger"),
    ("На проверке", 'class="badge"'),
])
def test_confirmation_states(client, tmp_path, status, badge):
    path = tmp_path / "data" / "confirmations.json"
    values = json.loads(path.read_text(encoding="utf-8"))
    values[0]["status"] = status
    path.write_text(json.dumps(values), encoding="utf-8")
    refresh_database(tmp_path)
    response = client.get("/achievements/3/")
    assert status in response.text
    assert badge in response.text


def test_missing_optional_data(client, tmp_path):
    (tmp_path / "data" / "confirmations.json").write_text("[]")
    refresh_database(tmp_path)
    response = client.get("/achievements/3/")
    assert response.status_code == 200
    assert "Наука" in response.text
    assert "Без статуса" in response.text
    assert '<dd>0</dd>' in response.text


@pytest.mark.parametrize("url, active_url", [
    ("/", "/"),
    ("/students/7/", "/students/"),
    ("/achievements/", "/achievements/"),
    ("/achievements/3/", "/achievements/"),
    ("/achievements/confirmed/", "/achievements/"),
    ("/achievements/pending/", "/achievements/"),
    ("/achievements/add/", "/achievements/"),
    ("/achievements/search/?q=test", "/achievements/search/"),
    ("/achievements/statistics/", "/achievements/statistics/"),
])
def test_active_navigation_item(client, url, active_url):
    response = client.get(url)
    assert response.status_code == 200
    navigation = re.search(r"<nav\b.*?</nav>", response.text, re.DOTALL)[0]
    active_links = re.findall(
        r'href="([^"]+)" aria-current="page"', navigation,
    )
    assert active_links == [active_url]


def test_submit_application(client, tmp_path):
    from tests import orm_repository as repository

    before = (tmp_path / "data" / "achievements.json").read_bytes()
    response = client.post("/achievements/add/", {
        "student": 7, "category": 2, "title": "  Новая публикация  ",
        "status": "Подтверждено", "points": 999,
    })
    assert response.status_code == 302
    item = repository.select("achievements")[0]
    from achievements_web.models import Achievement
    assert response.url == Achievement.objects.get(pk=item["id"]).get_absolute_url()
    assert item["title"] == "Новая публикация"
    assert item["student_id"] == 7
    assert item["category_id"] == 2
    assert item["status"] == "На проверке"
    assert item["points"] == 0
    assert "Новая публикация" in client.get("/achievements/pending/").text
    confirmed = client.get("/achievements/confirmed/")
    assert "Новая публикация" not in confirmed.text
    assert "Новая публикация" in client.get(
        "/achievements/search/?q=НОВАЯ",
    ).text
    assert client.get(response.url).status_code == 200
    assert (tmp_path / "data" / "achievements.json").read_bytes() == before


@pytest.mark.parametrize("values", [
    {"student": 7, "category": 2, "title": "   "},
    {"student": 999, "category": 2, "title": "Заявка"},
    {"student": 7, "category": 999, "title": "Заявка"},
    {"student": 7, "category": 2, "title": "x" * 201},
    {},
])
def test_invalid_application(client, values):
    from tests import orm_repository as repository

    assert client.post("/achievements/add/", values).status_code == 400
    assert repository.one("summary")["achievements_count"] == 1


def test_application_csrf_protection(client):
    secure_client = Client(enforce_csrf_checks=True)
    values = {"student": 7, "category": 2, "title": "Заявка"}
    assert secure_client.post("/achievements/add/", values).status_code == 403
    response = secure_client.get("/achievements/add/")
    assert response.status_code == 200
    assert 'name="csrfmiddlewaretoken"' in response.text
    values["csrfmiddlewaretoken"] = secure_client.cookies["csrftoken"].value
    assert secure_client.post("/achievements/add/", values).status_code == 302


def test_student_application_link_and_initial_selection(client):
    response = client.get("/students/7/")
    assert '/achievements/add/?student=7' in response.text
    form = client.get("/achievements/add/?student=7")
    assert '<option value="7" selected>' in form.text


def test_application_requires_existing_student(client, tmp_path):
    for name in ("students", "achievements", "confirmations"):
        (tmp_path / "data" / f"{name}.json").write_text("[]")
    refresh_database(tmp_path)
    response = client.get("/achievements/add/")
    assert response.status_code == 200
    assert "должны быть студент и категория" in response.text
    assert 'class="application-form"' not in response.text


@pytest.mark.parametrize("url", [
    "/achievements/confirmations/", "/achievements/leaderboard/",
])
def test_removed_pages(client, url):
    assert client.get(url).status_code == 404


def test_application_filters_only(client):
    for url in ("/achievements/", "/achievements/confirmed/",
                "/achievements/pending/"):
        response = client.get(url)
        filters = re.search(
            r'<nav[^>]+aria-label="Фильтры заявок".*?</nav>',
            response.text, re.DOTALL,
        )[0]
        assert re.findall(r'href="([^"]+)"', filters) == [
            "/achievements/", "/achievements/confirmed/",
            "/achievements/pending/",
        ]
        assert filters.count('aria-current="page"') == 1
        assert '/achievements/add/' in response.text
        assert '/achievements/confirmations/' not in response.text
        assert '/achievements/leaderboard/' not in response.text


def test_add_student_and_submit_application(client):
    from tests import orm_repository as repository

    response = client.post("/students/add/", {
        "name": "  Петров Пётр Петрович  ", "group": "  ИВТ-101  ",
    })
    assert response.status_code == 302
    student_id = int(response.url.rstrip("/").split("/")[-1])
    student = repository.one("student_detail", [student_id])
    assert student["name"] == "Петров Пётр Петрович"
    assert student["group"] == "ИВТ-101"
    assert "Петров Пётр Петрович" in client.get(response.url).text
    assert "Петров Пётр Петрович" in client.get("/students/").text
    form = client.get(f"/achievements/add/?student={student_id}")
    assert f'<option value="{student_id}" selected>' in form.text
    application = client.post("/achievements/add/", {
        "student": student_id, "category": 2, "title": "Конференция",
    })
    assert application.status_code == 302
    assert "Петров Пётр Петрович" in client.get(application.url).text


@pytest.mark.parametrize("values", [
    {"name": " ", "group": "Г-1"}, {"name": "Иванов", "group": " "},
    {"name": "x" * 151, "group": "Г-1"},
    {"name": "Иванов", "group": "x" * 51}, {},
])
def test_invalid_student(client, values):
    from tests import orm_repository as repository

    assert client.post("/students/add/", values).status_code == 400
    assert repository.one("summary")["students_count"] == 1


def test_student_csrf_protection(client):
    secure_client = Client(enforce_csrf_checks=True)
    values = {"name": "Новый студент", "group": "Г-1"}
    assert secure_client.post("/students/add/", values).status_code == 403
    assert secure_client.get("/students/add/").status_code == 200
    values["csrfmiddlewaretoken"] = secure_client.cookies["csrftoken"].value
    assert secure_client.post("/students/add/", values).status_code == 302


def test_student_name_is_escaped(client):
    response = client.post("/students/add/", {
        "name": "<script>alert(1)</script>", "group": "Г-1",
    })
    profile = client.get(response.url)
    assert "<script>alert(1)</script>" not in profile.text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in profile.text
