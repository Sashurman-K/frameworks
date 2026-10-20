"""HTTP-проверки веб-интерфейса на временных данных."""
import json
import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "student_portfolio.settings")

import django  # noqa: E402
import pytest  # noqa: E402
from django.test import Client, override_settings  # noqa: E402

django.setup()


@pytest.fixture
def client(tmp_path):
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
    with override_settings(BASE_DIR=tmp_path, ALLOWED_HOSTS=["testserver"]):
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
    for name in ("students", "achievements"):
        (tmp_path / "data" / f"{name}.json").write_text("[]")
    assert "Студентов пока нет" in client.get("/students/").text
    assert "Достижений пока нет" in client.get("/achievements/").text


def test_student_without_achievements(client, tmp_path):
    (tmp_path / "data" / "achievements.json").write_text("[]")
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
    response = client.get("/achievements/3/")
    assert status in response.text
    assert badge in response.text


def test_missing_optional_data(client, tmp_path):
    for name in ("categories", "confirmations"):
        (tmp_path / "data" / f"{name}.json").write_text("[]")
    response = client.get("/achievements/3/")
    assert response.status_code == 200
    assert "Без категории" in response.text
    assert "Без статуса" in response.text
    assert '<dd>0</dd>' in response.text
