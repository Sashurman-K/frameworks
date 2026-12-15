"""Проверка импорта, связей, SQL-отборов и расчёта статистики."""
import json
import os
import sqlite3

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "student_portfolio.settings")

import django  # noqa: E402
from tests.http_clients import StaffClient as Client  # noqa: E402

import pytest  # noqa: E402
from django.test import override_settings  # noqa: E402

django.setup()

from db import repository  # noqa: E402
from db.database import connect  # noqa: E402
from db.import_json import import_data  # noqa: E402


@pytest.fixture
def portfolio(tmp_path, db):
    directory = tmp_path / "data"
    directory.mkdir()
    records = {
        "students": [
            {"id": 1, "name": "Анна", "group": "Г-1"},
            {"id": 2, "name": "Борис", "group": "Г-2"},
            {"id": 3, "name": "Вера", "group": "Г-1"},
        ],
        "categories": [
            {"id": 1, "name": "Спорт"}, {"id": 2, "name": "Наука"},
            {"id": 3, "name": "Творчество"},
        ],
        "achievements": [
            {"id": 1, "student_id": 1, "category_id": 1, "title": "Забег"},
            {"id": 2, "student_id": 1, "category_id": 2, "title": "Доклад"},
            {"id": 3, "student_id": 2, "category_id": 1, "title": "Турнир"},
            {"id": 4, "student_id": 2, "category_id": 2, "title": "Статья"},
            {"id": 5, "student_id": 2, "category_id": 2,
             "title": "Рост 100%_!"},
        ],
        "confirmations": [
            {"id": 1, "achievement_id": 1,
             "status": "Подтверждено", "points": 10},
            {"id": 2, "achievement_id": 2,
             "status": "Подтверждено", "points": 20},
            {"id": 3, "achievement_id": 3,
             "status": "Отклонено", "points": 90},
            {"id": 4, "achievement_id": 4,
             "status": "На проверке", "points": 50},
        ],
    }
    for name, values in records.items():
        (directory / f"{name}.json").write_text(
            json.dumps(values, ensure_ascii=False), encoding="utf-8",
        )
    database = tmp_path / "portfolio.sqlite3"
    import_data(directory, database)
    from achievements_web.management.commands import import_legacy
    import_legacy.import_legacy(database)
    with override_settings(PORTFOLIO_DB=database,
                           ALLOWED_HOSTS=["testserver"]):
        yield directory, database


def test_import_is_repeatable_and_preserves_json(portfolio):
    directory, database = portfolio
    before = {
        path.name: path.read_bytes() for path in directory.glob("*.json")
    }
    assert import_data(directory, database) == {
        "students": 3, "categories": 3, "achievements": 5, "confirmations": 4,
    }
    with connect(database) as connection:
        integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
        assert integrity == "ok"
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
        count = connection.execute(
            "SELECT COUNT(*) FROM achievements",
        ).fetchone()[0]
        assert count == 5
    assert before == {
        path.name: path.read_bytes() for path in directory.glob("*.json")
    }


def test_foreign_keys_and_unique_confirmation(portfolio):
    _, database = portfolio
    with connect(database) as connection:
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO achievements VALUES (9, 999, 1, 'Bad', 'bad')",
            )
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO confirmations VALUES (9, 1, 'Подтверждено', 1)",
            )


def test_failed_import_rolls_back(portfolio):
    directory, database = portfolio
    path = directory / "confirmations.json"
    records = json.loads(path.read_text(encoding="utf-8"))
    records[0]["points"] = -1
    path.write_text(json.dumps(records), encoding="utf-8")
    with pytest.raises(sqlite3.IntegrityError):
        import_data(directory, database)
    assert repository.one("summary")["achievements_count"] == 5
    assert repository.one("achievement_detail", [1])["points"] == 10


@pytest.mark.parametrize("text, ids", [
    ("ЗАБЕГ", [1]), ("анна", [2, 1]), ("100%_!", [5]),
    ("' OR 1=1 --", []), ("нет совпадений", []),
])
def test_search_is_case_insensitive_and_literal(portfolio, text, ids):
    assert [row["id"] for row in repository.search(text)] == ids


def test_filters_and_pending_states(portfolio):
    assert [r["id"] for r in repository.students("Г-1")] == [1, 3]
    assert repository.students("' OR 1=1 --") == []
    assert [r["id"] for r in repository.search(category=2)] == [5, 4, 2]
    assert [r["id"] for r in repository.search(status="Без статуса")] == [5]
    pending = repository.select("pending_achievements")
    confirmed = repository.select("confirmed_achievements")
    assert [r["id"] for r in pending] == [4, 5]
    assert [r["id"] for r in confirmed] == [2, 1]


def test_statistics_include_zero_rows_and_only_confirmed_points(portfolio):
    categories = {
        row["id"]: row for row in repository.select("category_statistics")
    }
    assert categories[3]["achievements_count"] == 0
    assert categories[1]["total_points"] == 10
    assert categories[2]["total_points"] == 20
    students = {
        row["id"]: row for row in repository.select("student_statistics")
    }
    assert students[1]["total_points"] == 30
    assert students[2]["total_points"] == 0
    assert students[3]["achievements_count"] == 0
    assert repository.one("active_students_count")["total"] == 2
    assert [r["id"] for r in repository.select(
        "students_without_achievements",
    )] == [3]


def test_named_queries_all_execute(portfolio):
    parameters = {
        "students_by_group": ["Г-1"], "student_detail": [1],
        "achievement_detail": [1], "student_achievements": [1],
        "search_achievements": ["%", None, None, "", ""],
    }
    assert len(repository.queries()) == 16
    for name in repository.queries():
        rows = repository.select(name, parameters.get(name, ()))
        assert all(isinstance(row, sqlite3.Row) for row in rows)


@pytest.mark.parametrize("url", [
    "/", "/students/?group=Г-1", "/students/1/", "/achievements/",
    "/achievements/1/", "/achievements/search/?q=забег",
    "/achievements/confirmed/", "/achievements/pending/",
    "/achievements/statistics/", "/achievements/add/",
])
def test_database_pages(portfolio, url):
    assert Client().get(url).status_code == 200


@pytest.mark.parametrize("url", [
    "/achievements/search/?category=abc",
    "/achievements/search/?category=999",
    "/achievements/search/?status=wrong",
])
def test_invalid_search_parameters(portfolio, url):
    assert Client().get(url).status_code == 400


def test_web_reads_sqlite_without_json(portfolio):
    directory, _ = portfolio
    for path in directory.glob("*.json"):
        path.write_text("[]")
    response = Client().get("/achievements/search/?q=забег")
    assert "Забег" in response.text
    assert "Анна" in response.text


def test_application_inserts_both_records_or_neither(portfolio):
    _, database = portfolio
    with connect(database) as connection:
        connection.execute("""
            CREATE TRIGGER reject_confirmation BEFORE INSERT ON confirmations
            BEGIN SELECT RAISE(ABORT, 'Cannot create confirmation'); END
        """)
    with pytest.raises(sqlite3.IntegrityError):
        repository.create_application(1, 1, "Новая заявка")
    assert repository.one("summary")["achievements_count"] == 5


def test_invalid_application_relation_does_not_create_record(portfolio):
    with pytest.raises(ValueError):
        repository.create_application(999, 1, "Новая заявка")
    assert repository.one("summary")["achievements_count"] == 5
