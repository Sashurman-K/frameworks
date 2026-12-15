"""Общие данные ПР15: независимые аккаунты и их личные достижения."""
import pytest
from django.test import Client
from django.utils import timezone

from achievements_web.models import Achievement, Category, Confirmation
from students.models import Student


@pytest.fixture
def account(django_user_model):
    user = django_user_model.objects.create_user(
        "anna", email="anna@example.com", name="Анна Иванова",
        password="Strong-test-pass-827!",
    )
    Student.objects.create(user=user, name=user.name, group="ИТ-21")
    return user


@pytest.fixture
def other_account(django_user_model):
    user = django_user_model.objects.create_user(
        "boris", email="boris@example.com", name="Борис Петров",
        password="Another-test-pass-732!",
    )
    Student.objects.create(user=user, name=user.name, group="ИТ-22")
    return user


@pytest.fixture
def signed_client(account):
    client = Client()
    client.force_login(account)
    return client


@pytest.fixture
def category(db):
    return Category.objects.create(name="Наука")


@pytest.fixture
def achievement(account, category):
    item = Achievement.objects.create(
        student=account.student, category=category, title="Научная конференция",
        achieved_on=timezone.localdate(),
    )
    Confirmation.objects.create(achievement=item)
    return item


@pytest.fixture
def other_achievement(other_account, category):
    item = Achievement.objects.create(
        student=other_account.student, category=category, title="Чужая олимпиада",
        achieved_on=timezone.localdate(),
    )
    Confirmation.objects.create(achievement=item)
    return item
