"""Старые HTTP-сценарии выполняются с правами сотрудника после ПР14."""
from django.contrib.auth import get_user_model
from django.test import Client


class StaffClient(Client):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        user, _ = get_user_model().objects.get_or_create(
            username="legacy-test-staff",
            defaults={"name": "Тестовый сотрудник", "is_staff": True},
        )
        self.force_login(user)
