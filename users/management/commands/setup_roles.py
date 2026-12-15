from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = "Создать группу проверяющих; --username добавляет существующий аккаунт."

    def add_arguments(self, parser):
        parser.add_argument("--username")

    @transaction.atomic
    def handle(self, *args, **options):
        group, _ = Group.objects.get_or_create(name="Проверяющие достижения")
        permissions = Permission.objects.filter(
            content_type__app_label="achievements_web",
            codename__in=["review_achievement", "view_achievement",
                          "view_confirmation", "change_confirmation"],
        )
        if permissions.count() != 4:
            raise CommandError("Сначала примените миграции.")
        group.permissions.add(*permissions)
        if options["username"]:
            user = get_user_model().objects.filter(username=options["username"]).first()
            if user is None:
                raise CommandError("Указанный пользователь не найден.")
            user.groups.add(group)
        self.stdout.write(self.style.SUCCESS("Группа и разрешения настроены."))
