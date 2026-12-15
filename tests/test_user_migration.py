"""Переход старой базы проверяется отдельным процессом на временном файле."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys


def run_script(root, database, code):
    environment = {**os.environ, "DJANGO_DB_PATH": str(database),
                   "DJANGO_SETTINGS_MODULE": "student_portfolio.settings",
                   "PYTHONIOENCODING": "utf-8"}
    result = subprocess.run(
        [sys.executable, "-c", code], cwd=root, env=environment,
        capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout


def test_upgrade_preserves_legacy_accounts_permissions_and_portfolio(tmp_path):
    root = Path(__file__).resolve().parents[1]
    database = tmp_path / "legacy.sqlite3"
    run_script(root, database, '''
import django
from django.conf import settings
settings.AUTH_USER_MODEL = "auth.User"
settings.INSTALLED_APPS = [
    a for a in settings.INSTALLED_APPS if not a.startswith("users.")]
django.setup()
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
targets = [("auth", "0012_alter_user_first_name_max_length"),
           ("admin", "0003_logentry_add_action_flag_choices"),
           ("achievements_web", "0003_achievement_slug"),
           ("sessions", "0001_initial")]
executor = MigrationExecutor(connection)
executor.migrate(targets)
apps = executor.loader.project_state(targets).apps
from django.contrib.auth import get_user_model
user = get_user_model().objects.create_superuser(
    "old-admin", "old@example.com", "Old-password-82!", first_name="Анна")
group = apps.get_model("auth", "Group").objects.create(name="Старая группа")
ct = apps.get_model("contenttypes", "ContentType").objects.create(
    app_label="auth", model="user")
permission = apps.get_model("auth", "Permission").objects.create(
    content_type=ct, codename="change_user", name="Can change user")
user.groups.add(group.pk)
user.user_permissions.add(permission.pk)
apps.get_model("admin", "LogEntry").objects.create(
    user_id=user.pk, content_type_id=ct.pk, object_id=str(user.pk),
    object_repr="Старый пользователь", action_flag=1, change_message="created")
student = apps.get_model("students", "Student").objects.create(
    name="Старый студент", normalized_name="старый студент", group="ИТ-1")
category = apps.get_model("achievements_web", "Category").objects.create(
    name="Наука", normalized_name="наука")
item = apps.get_model("achievements_web", "Achievement").objects.create(
    student=student, category=category, title="Старое достижение",
    normalized_title="старое достижение", slug="old-achievement")
apps.get_model("achievements_web", "Confirmation").objects.create(
    achievement=item, status="Подтверждено", points=10)
''')
    with sqlite3.connect(database) as source:
        old_password = source.execute("SELECT password FROM auth_user").fetchone()[0]
    backup_dir = tmp_path / "backups"
    # BASE_DIR меняется лишь для места резервных копий этого теста.
    code = f'''
from pathlib import Path
import django
django.setup()
from django.conf import settings
settings.BASE_DIR = Path({str(tmp_path)!r})
from django.core.management import call_command
call_command("upgrade_users", verbosity=0)
call_command("upgrade_users", verbosity=0)
'''
    run_script(root, database, code)
    assert len(list(backup_dir.glob("*.sqlite3"))) == 1
    with sqlite3.connect(database) as source:
        assert source.execute("PRAGMA foreign_key_check").fetchall() == []
        assert source.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert source.execute("SELECT password, name FROM auth_user").fetchone() == (
            old_password, "Анна")
        assert source.execute(
            "SELECT COUNT(*) FROM auth_user_groups").fetchone()[0] == 1
        assert source.execute(
            "SELECT COUNT(*) FROM auth_user_user_permissions").fetchone()[0] == 1
        assert source.execute(
            "SELECT COUNT(*) FROM django_admin_log").fetchone()[0] == 1
        row = source.execute(
            "SELECT app_label FROM django_content_type WHERE model='user'",
        ).fetchone()
        assert row[0] == "users"
        row = source.execute(
            "SELECT slug FROM achievements_web_achievement",
        ).fetchone()
        assert row[0] == "old-achievement"
        assert source.execute(
            "SELECT points FROM achievements_web_confirmation").fetchone()[0] == 10
    output = run_script(root, database, '''
import json, django
django.setup()
from django.contrib.auth import authenticate
from django.core.management import call_command
user = authenticate(username="old-admin", password="Old-password-82!")
print(json.dumps({"authenticated": bool(user), "staff": user.is_staff}))
call_command("makemigrations", check=True, dry_run=True, verbosity=0)
''')
    assert json.loads(output.splitlines()[0]) == {"authenticated": True, "staff": True}
