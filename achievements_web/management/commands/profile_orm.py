"""Измерение N+1 на временных объектах с обязательным откатом."""
from django.core.management.base import BaseCommand
from django.db import connection, transaction
from django.test.utils import CaptureQueriesContext

from achievements_web.models import Achievement, Category, Confirmation
from achievements_web.queries import achievement_list
from students.models import Student


class Command(BaseCommand):
    help = "Сравнить SQL-запросы при выводе 1 и 20 связанных достижений"

    def handle(self, *args, **options):
        with transaction.atomic():
            student = Student.objects.create(name="Проверка ORM", group="ТЕСТ")
            category = Category.objects.create(name="Проверка ORM")
            for n in range(20):
                item = Achievement.objects.create(
                    student=student, category=category, title=f"Проверка {n}",
                )
                Confirmation.objects.create(achievement=item)
            for count in (1, 20):
                for optimized in (False, True):
                    items = (achievement_list() if optimized
                             else Achievement.objects.all())
                    items = items.filter(student=student)[:count]
                    with CaptureQueriesContext(connection) as captured:
                        for item in items:
                            _ = (item.student_name, item.category_name,
                                 item.status, item.points)
                    self.stdout.write(
                        f"rows={count} optimized={optimized} "
                        f"queries={len(captured)}",
                    )
                    if count == 1 and optimized:
                        self.stdout.write(captured[0]["sql"])
            transaction.set_rollback(True)
        self.stdout.write("Temporary data rolled back.")
