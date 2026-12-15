from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    name = models.CharField("Имя для отображения", max_length=150)

    REQUIRED_FIELDS = ["email", "name"]

    class Meta:
        # Сохраняем существующие аккаунты, пароли и связи администратора.
        db_table = "auth_user"
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    def __str__(self):
        return self.name or self.username
