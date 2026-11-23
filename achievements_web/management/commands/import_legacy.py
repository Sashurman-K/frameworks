"""Однократный безопасный перенос базы ПР7; повтор не меняет данные."""
import sqlite3
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from achievements_web.models import Achievement, Category, Confirmation
from students.models import Student


def import_legacy(source):
    source = Path(source).resolve()
    if not source.is_file():
        raise CommandError(f"Исходная база не найдена: {source}")
    counts = {}
    try:
        connection = sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)
        connection.row_factory = sqlite3.Row
        with transaction.atomic():
            specs = [
                ("students", Student, {
                 "name": "name", "group": "student_group"}),
                ("categories", Category,
                 {"name": "name", "description": "description"}),
                ("achievements", Achievement, {
                    "student_id": "student_id", "category_id": "category_id",
                    "title": "title",
                }),
                ("confirmations", Confirmation, {
                    "achievement_id": "achievement_id", "status": "status",
                    "points": "points",
                }),
            ]
            for table, model, fields in specs:
                rows = connection.execute(f"SELECT * FROM {table}").fetchall()
                for row in rows:
                    defaults = {key: row[value]
                                for key, value in fields.items()}
                    obj, created = model.objects.get_or_create(
                        pk=row["id"], defaults=defaults,
                    )
                    if not created and any(getattr(obj, key) != value
                                           for key, value in defaults.items()):
                        raise CommandError(
                            f"Конфликт {table} id={obj.pk}; перенос отменён.",
                        )
                counts[table] = len(rows)
    except sqlite3.Error as error:
        raise CommandError(f"Ошибка исходной базы: {error}") from error
    finally:
        if "connection" in locals():
            connection.close()
    return counts


class Command(BaseCommand):
    help = "Перенести данные ПР7 в Django без изменения исходной SQLite-базы"

    def add_arguments(self, parser):
        parser.add_argument(
            "--source",
            type=Path,
            default=settings.PORTFOLIO_DB)

    def handle(self, *args, **options):
        for name, count in import_legacy(options["source"]).items():
            self.stdout.write(f"{name}: {count}")
        self.stdout.write(self.style.SUCCESS(
            "Перенос завершён; связи сохранены."))
