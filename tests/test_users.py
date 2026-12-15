import re

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core import mail
from django.core.management import call_command
from django.test import Client
from django.urls import resolve, reverse
from django.views.generic import (
    CreateView, DetailView, ListView, TemplateView, UpdateView,
)

from achievements_web.models import Achievement, Confirmation
from students.models import Student
from users.forms import ProfileForm

pytestmark = pytest.mark.django_db
PASSWORD = "Brand-new-test-password-82!"


def test_registration_creates_account_and_student_without_privileges(client):
    response = client.post(reverse("users:register"), {
        "username": "new-student", "name": "Новый Студент", "group": "ИТ-30",
        "email": "new@example.com", "password1": PASSWORD, "password2": PASSWORD,
        "is_staff": "on", "is_superuser": "on",
    })
    assert response.status_code == 302
    assert response.url == reverse("users:registration_done")
    user = get_user_model().objects.get(username="new-student")
    assert user.password != PASSWORD and user.check_password(PASSWORD)
    assert not user.is_staff and not user.is_superuser
    assert user.student.name == user.name and user.student.group == "ИТ-30"
    assert "Регистрация завершена" in client.get(response.url).text


@pytest.mark.parametrize("changes", [
    {"username": "anna"}, {"email": "ANNA@example.com"}, {"email": ""},
    {"password2": "mismatch"}, {"password1": "123", "password2": "123"},
    {"group": ""}, {"name": ""},
])
def test_invalid_registration_is_atomic(client, account, changes):
    count = Student.objects.count()
    response = client.post(reverse("users:register"), {
        "username": "new-user", "name": "Имя", "group": "Г-1",
        "email": "new@example.com", "password1": PASSWORD, "password2": PASSWORD,
        **changes,
    })
    assert response.status_code == 400
    assert get_user_model().objects.count() == 1
    assert Student.objects.count() == count


def test_login_next_logout_and_navigation(client, account):
    url = reverse("users:login")
    assert client.post(url, {"username": account.username,
                       "password": "wrong"}).status_code == 200
    response = client.post(url + "?next=/achievements/", {
        "username": account.username, "password": "Strong-test-pass-827!",
        "next": "/achievements/",
    })
    assert response.url == "/achievements/"
    assert "_auth_user_id" in client.session
    page = client.get("/").text
    assert account.name in page and 'action="/users/logout/"' in page
    assert client.get(reverse("users:logout")).status_code == 405
    assert client.post(reverse("users:logout")).url == "/"
    assert "_auth_user_id" not in client.session
    assert "Регистрация" in client.get("/").text


def test_login_rejects_external_redirect(client, account):
    response = client.post(reverse("users:login"), {
        "username": account.username, "password": "Strong-test-pass-827!",
        "next": "https://example.com/steal-session",
    })
    assert response.url == "/"


def test_profile_can_only_change_own_allowed_fields(
        signed_client, account, other_account):
    response = signed_client.post(reverse("users:profile_edit"), {
        "name": "Анна Новая", "email": "changed@example.com",
        "username": "forged", "is_staff": "on", "pk": other_account.pk,
    })
    assert response.status_code == 302
    account.refresh_from_db()
    other_account.refresh_from_db()
    assert account.name == "Анна Новая" and account.student.name == "Анна Новая"
    assert account.username == "anna" and not account.is_staff
    assert other_account.name == "Борис Петров"
    assert "username" not in ProfileForm(instance=account).fields
    assert signed_client.post(reverse("users:profile_edit"), {
        "name": account.name, "email": other_account.email,
    }).status_code == 400


def test_password_change_keeps_session(signed_client, account):
    response = signed_client.post(reverse("users:password_change"), {
        "old_password": "Strong-test-pass-827!", "new_password1": PASSWORD,
        "new_password2": PASSWORD,
    })
    assert response.url == reverse("users:password_change_done")
    account.refresh_from_db()
    assert account.check_password(PASSWORD)
    assert signed_client.get(reverse("users:profile")).status_code == 200


def test_password_reset_email_and_single_use_token(client, account, settings):
    settings.EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
    response = client.post(reverse("users:password_reset"), {"email": account.email})
    assert response.url == reverse("users:password_reset_done")
    assert len(mail.outbox) == 1 and mail.outbox[0].to == [account.email]
    path = re.search(r"http://testserver(/users/reset/[^\s]+)", mail.outbox[0].body)[1]
    redirect = client.get(path)
    assert redirect.status_code == 302
    assert client.get(redirect.url).context["validlink"]
    response = client.post(redirect.url, {
        "new_password1": PASSWORD, "new_password2": PASSWORD,
    })
    assert response.url == reverse("users:password_reset_complete")
    account.refresh_from_db()
    assert account.check_password(PASSWORD)
    assert not Client().get(path).context["validlink"]
    assert client.post(reverse("users:password_reset"), {
        "email": "unknown@example.com",
    }).status_code == 302
    assert len(mail.outbox) == 1


def test_file_email_backend_writes_reset_letter(client, account, settings, tmp_path):
    settings.EMAIL_BACKEND = "django.core.mail.backends.filebased.EmailBackend"
    settings.EMAIL_FILE_PATH = tmp_path / "sent_emails"
    response = client.post(reverse("users:password_reset"), {"email": account.email})
    assert response.status_code == 302
    letters = list(settings.EMAIL_FILE_PATH.glob("*.log"))
    assert len(letters) == 1
    assert account.email in letters[0].read_text(encoding="utf-8")


@pytest.mark.parametrize("url", [
    "/achievements/", "/achievements/add/", "/achievements/search/",
    "/achievements/1/", "/achievements/1/edit/", "/achievements/pending/",
    "/users/profile/", "/users/profile/edit/", "/students/add/",
    "/students/1/edit/", "/users/password/change/",
])
def test_anonymous_redirects_to_login(client, url):
    response = client.get(url)
    assert response.status_code == 302
    assert response.url == reverse("users:login") + "?next=" + url


def test_ownership_filters_all_entry_points(
        signed_client, achievement, other_achievement):
    for path in ["/", "/achievements/", "/achievements/pending/",
                 "/achievements/search/?q=",
                 f"/students/{other_achievement.student_id}/"]:
        response = signed_client.get(path)
        assert response.status_code == 200
        assert other_achievement.title not in response.text
    for path in [achievement.get_absolute_url(), f"/achievements/{achievement.pk}/"]:
        assert signed_client.get(path).status_code == 200
    for path in [other_achievement.get_absolute_url(),
                 f"/achievements/{other_achievement.pk}/",
                 f"/achievements/{other_achievement.pk}/edit/"]:
        assert signed_client.get(path).status_code == 404
    for path in [f"/achievements/{other_achievement.pk}/edit/",
                 f"/achievements/{other_achievement.pk}/withdraw/"]:
        assert signed_client.post(path, {"title": "Подмена"}).status_code == 404
    other_achievement.refresh_from_db()
    assert other_achievement.status == Confirmation.Status.PENDING


def test_new_application_owner_cannot_be_forged(
        signed_client, account, other_account, category):
    form = signed_client.get("/achievements/add/").context["form"]
    assert "student" not in form.fields
    response = signed_client.post("/achievements/add/", {
        "student": other_account.student.pk, "category": category.pk,
        "title": "Собственный результат", "points": 100, "status": "Подтверждено",
    })
    assert response.status_code == 302
    item = Achievement.objects.get(title="Собственный результат")
    assert item.student == account.student
    assert item.points == 0 and item.status == Confirmation.Status.PENDING
    assert "student" not in signed_client.get(
        "/achievements/search/").context["form"].fields
    assert signed_client.get("/achievements/search/?student=999").status_code == 200


def test_edit_withdraw_and_reapply(signed_client, achievement):
    data = {"title": achievement.title, "category": achievement.category_id,
            "achieved_on": achievement.achieved_on}
    assert signed_client.post(
        f"/achievements/{achievement.pk}/edit/", data).status_code == 302
    assert signed_client.post("/achievements/add/", data).status_code == 400
    assert signed_client.get(
        f"/achievements/{achievement.pk}/withdraw/").status_code == 405
    assert signed_client.post(
        f"/achievements/{achievement.pk}/withdraw/").status_code == 302
    assert signed_client.post("/achievements/add/", data).status_code == 302
    assert Achievement.objects.filter(student=achievement.student).count() == 2


def test_pagination_applies_after_owner_and_search_filters(
        signed_client, account, other_account, category):
    for student in [account.student, other_account.student]:
        for index in range(9):
            Achievement.objects.create(
                student=student, category=category, title=f"Доклад {index}",
            )
    response = signed_client.get("/achievements/search/", {
        "q": "Доклад", "category": category.pk, "sort": "title", "page": 2,
        "student": other_account.student.pk,
    })
    assert response.status_code == 200
    assert response.context["page_obj"].paginator.count == 9
    assert len(response.context["achievements"]) == 3
    assert all(item.student_id == account.student.pk
               for item in response.context["achievements"])
    assert "q=" in response.context["pagination_query"]
    assert "page=" not in response.context["pagination_query"]


def test_student_edit_access(signed_client, account, other_account):
    assert signed_client.get("/students/add/").status_code == 403
    assert signed_client.post(f"/students/{other_account.student.pk}/edit/", {
        "name": "Подмена", "group": "А",
    }).status_code == 404
    assert signed_client.post(f"/students/{account.student.pk}/edit/", {
        "name": "Анна Обновлённая", "group": "ИТ-99",
    }).status_code == 302
    account.refresh_from_db()
    assert account.name == "Анна Обновлённая"


def test_account_without_student_gets_form_error(client, django_user_model, category):
    user = django_user_model.objects.create_user("no-profile")
    client.force_login(user)
    response = client.post("/achievements/add/",
                           {"title": "Результат", "category": category.pk})
    assert response.status_code == 400
    assert not Achievement.objects.exists()


def test_staff_sees_legacy_records(admin_client, achievement, other_achievement):
    response = admin_client.get("/achievements/")
    assert achievement.title in response.text
    assert other_achievement.title in response.text


def test_public_directory_and_statistics_hide_private_cards(client, achievement):
    for url in ["/", "/students/", f"/students/{achievement.student_id}/",
                "/achievements/statistics/"]:
        response = client.get(url)
        assert response.status_code == 200
        assert achievement.get_absolute_url() not in response.text


def test_groups_and_custom_permission(account):
    call_command("setup_roles", username=account.username, verbosity=0)
    call_command("setup_roles", username=account.username, verbosity=0)
    user = get_user_model().objects.get(pk=account.pk)
    assert user.has_perm("achievements_web.review_achievement")
    assert Group.objects.filter(name="Проверяющие достижения").count() == 1
    assert not user.is_staff


def test_csrf_required_for_login_logout_and_registration(account):
    client = Client(enforce_csrf_checks=True)
    assert client.post(reverse("users:login"), {}).status_code == 403
    assert client.post(reverse("users:register"), {}).status_code == 403
    client.force_login(account)
    assert client.post(reverse("users:logout")).status_code == 403
    client.get(reverse("users:profile"))
    token = client.cookies["csrftoken"].value
    assert client.post(reverse("users:logout"), {
                       "csrfmiddlewaretoken": token}).status_code == 302


@pytest.mark.parametrize("name,base,kwargs", [
    ("homepage:index", TemplateView, {}),
    ("achievements:list", ListView, {}),
    ("achievements:detail", DetailView, {"achievement_id": 1}),
    ("achievements:add", CreateView, {}),
    ("achievements:edit", UpdateView, {"achievement_id": 1}),
    ("students:detail", DetailView, {"student_id": 1}),
])
def test_routes_use_generic_views(name, base, kwargs):
    assert issubclass(resolve(reverse(name, kwargs=kwargs)).func.view_class, base)
