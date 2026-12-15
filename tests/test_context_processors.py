import pytest
from django.core.management import call_command

pytestmark = pytest.mark.django_db


def test_common_context_is_rendered_on_different_pages(client, account):
    for url in ["/", "/students/", "/users/login/"]:
        response = client.get(url)
        assert response.context["portfolio_site_name"] == "Достижения студентов"
        assert response.context["portfolio_students_count"] == 1
        assert "Студентов: 1" in response.text
        assert not response.context["can_review_achievements"]
        assert "Проверка заявок" not in response.text


def test_review_navigation_requires_staff_and_permissions(client, account):
    call_command("setup_roles", username=account.username, verbosity=0)
    client.force_login(account)
    assert "Проверка заявок" not in client.get("/").text
    account.is_staff = True
    account.save(update_fields=["is_staff"])
    response = client.get("/")
    assert response.context["can_review_achievements"]
    assert "Проверка заявок" in response.text
    assert client.get("/admin/achievements_web/confirmation/").status_code == 200
