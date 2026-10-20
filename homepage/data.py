"""Загрузка объектов предметной области из JSON."""
from django.conf import settings
from django.http import Http404

from models import Achievement, Category, Confirmation, Student
from storage import load_data


def load_records(filename, model):
    return load_data(settings.BASE_DIR / "data" / filename, model)


def students():
    return load_records("students.json", Student)


def achievements():
    return load_records("achievements.json", Achievement)


def categories():
    return load_records("categories.json", Category)


def confirmations():
    return load_records("confirmations.json", Confirmation)


def achievement_rows(items=None):
    students_by_id = {item.id: item for item in students()}
    categories_by_id = {item.id: item for item in categories()}
    confirmations_by_id = {
        item.achievement_id: item for item in confirmations()
    }
    return [
        {
            "achievement": item,
            "student": students_by_id.get(item.student_id),
            "category": categories_by_id.get(item.category_id),
            "confirmation": confirmations_by_id.get(item.id),
        }
        for item in (achievements() if items is None else items)
    ]


def find_or_404(items, object_id):
    result = next((item for item in items if item.id == object_id), None)
    if result is None:
        raise Http404("Объект не найден")
    return result
