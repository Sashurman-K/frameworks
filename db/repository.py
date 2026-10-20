"""Именованные SQL-запросы для веб-интерфейса."""
import re
from functools import lru_cache

from django.conf import settings

from .database import ROOT_DIR, connect


@lru_cache(maxsize=1)
def queries():
    text = (ROOT_DIR / "sql" / "queries.sql").read_text(encoding="utf-8")
    parts = re.split(r"^-- name: ([a-z_]+)\s*$", text, flags=re.MULTILINE)
    return dict(zip(parts[1::2], parts[2::2]))


def select(name, parameters=()):
    with connect(settings.PORTFOLIO_DB, read_only=True) as connection:
        return connection.execute(queries()[name], parameters).fetchall()


def one(name, parameters=()):
    rows = select(name, parameters)
    return rows[0] if rows else None


def students(group=""):
    if group:
        return select("students_by_group", [group])
    return select("students")


def search(text="", category=None, status=""):
    escaped = text.casefold().replace("!", "!!")
    escaped = escaped.replace("%", "!%").replace("_", "!_")
    return select("search_achievements", [
        f"%{escaped}%", category, category, status, status,
    ])


def create_application(student_id, category_id, title):
    with connect(settings.PORTFOLIO_DB) as connection:
        student = connection.execute(
            "SELECT name FROM students WHERE id = ?", [student_id],
        ).fetchone()
        category = connection.execute(
            "SELECT name FROM categories WHERE id = ?", [category_id],
        ).fetchone()
        if student is None or category is None:
            raise ValueError("Студент или категория больше недоступны.")
        search_text = " ".join([
            title, student["name"], category["name"],
        ]).casefold()
        cursor = connection.execute(
            "INSERT INTO achievements "
            "(student_id, category_id, title, search_text) "
            "VALUES (?, ?, ?, ?)",
            [student_id, category_id, title, search_text],
        )
        achievement_id = cursor.lastrowid
        connection.execute(
            "INSERT INTO confirmations (achievement_id, status, points) "
            "VALUES (?, ?, ?)", [achievement_id, "На проверке", 0],
        )
    return achievement_id


def create_student(name, group):
    with connect(settings.PORTFOLIO_DB) as connection:
        cursor = connection.execute(
            "INSERT INTO students (name, student_group) VALUES (?, ?)",
            [name, group],
        )
        return cursor.lastrowid
