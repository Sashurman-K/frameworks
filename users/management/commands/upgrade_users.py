"""Переход с auth.User на users.User без удаления SQLite и миграций."""
import sqlite3
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.db.migrations.recorder import MigrationRecorder


class Command(BaseCommand):
    help = "Сохранить старые аккаунты, сделать копию SQLite и применить миграции."

    def handle(self, *args, **options):
        if connection.vendor != "sqlite":
            raise CommandError("Команда перехода предназначена для SQLite.")
        tables = connection.introspection.table_names()
        if "auth_user" in tables:
            recorder = MigrationRecorder(connection)
            applied = recorder.applied_migrations()
            if ("users", "0001_initial") not in applied:
                required = {
                    "id", "password", "last_login", "is_superuser", "username",
                    "first_name", "last_name", "email", "is_staff", "is_active",
                    "date_joined",
                }
                with connection.cursor() as cursor:
                    columns = {
                        column.name for column in
                        connection.introspection.get_table_description(
                            cursor, "auth_user")
                    }
                    cursor.execute("PRAGMA foreign_key_check")
                    broken_links = cursor.fetchall()
                auth_ready = (
                    "auth", "0012_alter_user_first_name_max_length",
                ) in applied
                if (columns != required or broken_links or
                        not {"auth_user_groups",
                             "auth_user_user_permissions"} <= set(tables)
                        or not auth_ready):
                    raise CommandError("Структура старой базы отличается от ожидаемой. "
                                       "Автоматический переход остановлен.")
                directory = settings.BASE_DIR / "backups"
                directory.mkdir(exist_ok=True)
                backup = directory / (
                    f"before-users-{datetime.now():%Y%m%d-%H%M%S-%f}.sqlite3"
                )
                connection.ensure_connection()
                with sqlite3.connect(backup) as target:
                    connection.connection.backup(target)
                self.stdout.write(f"Резервная копия: {Path(backup).resolve()}")
                # Начальная модель повторяет уже существующую таблицу auth_user,
                # включая M2M. Поле name добавит отдельная обычная миграция.
                # Это также восстанавливает зависимость старой admin.0001_initial.
                with transaction.atomic():
                    recorder.record_applied("users", "0001_initial")
        call_command("migrate", verbosity=options["verbosity"])
        self.stdout.write(self.style.SUCCESS(
            "База обновлена; существующие данные сохранены."))
