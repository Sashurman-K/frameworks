import pytest
from django.contrib.auth import get_user_model
from django.test import Client

from achievements_web.models import Confirmation

pytest_plugins = ["tests.test_database"]
pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("url", [
    "/admin/", "/admin/students/student/",
    "/admin/achievements_web/category/",
    "/admin/achievements_web/achievement/",
    "/admin/achievements_web/confirmation/",
    "/admin/students/student/1/change/",
    "/admin/achievements_web/category/1/change/",
    "/admin/achievements_web/achievement/1/change/",
])
def test_admin_pages(portfolio, admin_client, url):
    assert admin_client.get(url).status_code == 200


def test_admin_requires_staff(portfolio):
    assert Client().get("/admin/").status_code == 302
    user = get_user_model().objects.create_user("student", password="test")
    client = Client()
    client.force_login(user)
    assert client.get("/admin/").status_code == 302


def test_admin_search_filter_and_validation(portfolio, admin_client):
    result = admin_client.get(
        "/admin/achievements_web/achievement/", {"q": "зАбЕг"},
    )
    assert "Забег" in result.text
    assert "Доклад" not in result.text
    result = admin_client.get(
        "/admin/achievements_web/confirmation/", {"status__exact": "На проверке"},
    )
    assert result.status_code == 200
    result = admin_client.post(
        "/admin/achievements_web/confirmation/1/change/",
        {"achievement": 1, "status": "На проверке", "points": 10, "_save": "1"},
    )
    assert result.status_code == 200
    assert "Баллы начисляются" in result.text
    assert Confirmation.objects.get(pk=1).status == "Подтверждено"
    result = admin_client.post(
        "/admin/achievements_web/confirmation/1/change/",
        {"achievement": 1, "status": "Подтверждено", "points": 25, "_save": "1"},
    )
    assert result.status_code == 302
    assert Confirmation.objects.get(pk=1).points == 25
