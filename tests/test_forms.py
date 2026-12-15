"""ПР11: валидация, ModelForm, редактирование, отзыв и медиа."""
from datetime import timedelta
from io import BytesIO
from pathlib import Path

from tests.http_clients import StaffClient as Client

import pytest
from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone

from achievements_web.forms import ApplicationForm
from achievements_web.models import Achievement, Confirmation
from students.models import Student

pytest_plugins = ["tests.test_database"]
pytestmark = pytest.mark.django_db


@pytest.fixture
def data(portfolio):
    return {"student": 3, "category": 3, "title": "Новая олимпиада",
            "achieved_on": timezone.localdate().isoformat(),
            "description": "Призовое место"}


def png_file():
    buffer = BytesIO()
    Image.new("RGB", (64, 64), "green").save(buffer, "PNG")
    return SimpleUploadedFile("diploma.png", buffer.getvalue(), "image/png")


def test_create_edit_preserves_pk_and_ignores_privileged_fields(data):
    client = Client()
    result = client.post("/achievements/add/", {
        **data, "status": "Подтверждено", "points": 999,
    })
    assert result.status_code == 302
    item = Achievement.objects.get(title=data["title"])
    assert item.status == "На проверке" and item.points == 0
    pk = item.pk
    assert client.get(f"/achievements/{pk}/edit/").status_code == 200
    result = client.post(f"/achievements/{pk}/edit/", {
        **data, "title": "  Обновлённая   олимпиада  ",
    })
    assert result.status_code == 302
    item.refresh_from_db()
    assert item.pk == pk and item.title == "Обновлённая олимпиада"
    assert item.status == "На проверке"


def test_future_date_and_duplicates_including_edit(data):
    client = Client()
    result = client.post("/achievements/add/", {
        **data, "achieved_on": (timezone.localdate() + timedelta(days=1)),
    })
    assert result.status_code == 400
    assert "Дата достижения не может быть в будущем" in result.text
    assert not Achievement.objects.filter(title=data["title"]).exists()
    assert client.post("/achievements/add/", data).status_code == 302
    item = Achievement.objects.get(title=data["title"])
    assert client.post("/achievements/add/", data).status_code == 400
    # Собственная запись не считается дубликатом при редактировании.
    assert client.post(f"/achievements/{item.pk}/edit/", data).status_code == 302
    other = Achievement.objects.create(student_id=3, category_id=3,
                                       title="Другое достижение")
    Confirmation.objects.create(achievement=other)
    result = client.post(f"/achievements/{other.pk}/edit/", data)
    assert result.status_code == 400
    other.refresh_from_db()
    assert other.title == "Другое достижение"


def test_withdraw_only_post_and_no_points(data):
    client = Client()
    client.post("/achievements/add/", data)
    item = Achievement.objects.get(title=data["title"])
    url = f"/achievements/{item.pk}/withdraw/"
    assert client.get(url).status_code == 405
    item.refresh_from_db()
    assert item.status == "На проверке"
    assert client.post(url).status_code == 302
    item.refresh_from_db()
    assert item.status == "Отозвано" and item.points == 0
    assert client.get(f"/achievements/{item.pk}/edit/").status_code == 403
    assert client.post(url).status_code == 403
    assert "Отозвано" in client.get(f"/achievements/{item.pk}/").text


def test_confirmed_cannot_be_changed_or_withdrawn(data):
    client = Client()
    before = Achievement.objects.get(pk=1).title
    assert client.post("/achievements/1/edit/", data).status_code == 403
    assert client.post("/achievements/1/withdraw/").status_code == 403
    assert Achievement.objects.get(pk=1).title == before
    assert Confirmation.objects.get(achievement_id=1).points == 10


def test_image_upload_preview_replace_and_remove(data, tmp_path):
    with override_settings(MEDIA_ROOT=tmp_path / "media"):
        client = Client()
        result = client.post("/achievements/add/", {**data, "image": png_file()})
        assert result.status_code == 302
        item = Achievement.objects.get(title=data["title"])
        assert Path(item.image.path).is_file()
        assert '<img src="/media/diplomas/' in client.get(result.url).text
        assert client.post(f"/achievements/{item.pk}/edit/", {
            **data, "image-clear": "on",
        }).status_code == 302
        item.refresh_from_db()
        assert not item.image


def test_fake_and_large_images_rejected(data):
    form = ApplicationForm(data, {"image": SimpleUploadedFile(
        "fake.png", b"not an image", "image/png",
    )})
    assert not form.is_valid() and "image" in form.errors
    large = png_file()
    large.size = 6 * 1024 * 1024
    form = ApplicationForm(data, {"image": large})
    assert not form.is_valid() and "image" in form.errors


def test_date_filter_and_invalid_range(data):
    client = Client()
    client.post("/achievements/add/", data)
    result = client.get("/achievements/search/", {
        "date_from": data["achieved_on"], "date_to": data["achieved_on"],
        "student": 3, "sort": "title",
    })
    assert result.status_code == 200 and data["title"] in result.text
    assert "Забег" not in result.text
    result = client.get("/achievements/search/", {
        "date_from": "2026-11-20", "date_to": "2026-11-01",
    })
    assert result.status_code == 400
    assert "Дата начала периода" in result.text


def test_csrf_for_edit_withdraw_and_404(data):
    client = Client(enforce_csrf_checks=True)
    assert client.post("/achievements/4/edit/", data).status_code == 403
    assert client.post("/achievements/4/withdraw/").status_code == 403
    assert client.get("/achievements/999/edit/").status_code == 404
    assert client.post("/achievements/999/withdraw/").status_code == 403
    client.get("/achievements/4/edit/")
    token = client.cookies["csrftoken"].value
    assert client.post("/achievements/4/withdraw/", {
        "csrfmiddlewaretoken": token,
    }).status_code == 302
    assert client.post("/achievements/999/withdraw/", {
        "csrfmiddlewaretoken": token,
    }).status_code == 404


def test_student_modelform_edit_updates_search(data):
    client = Client()
    result = client.post("/students/1/edit/", {
        "name": "  Анна   Петрова  ", "group": "Г-10",
    })
    assert result.status_code == 302
    assert Student.objects.get(pk=1).name == "Анна Петрова"
    assert "Забег" in client.get("/achievements/search/?q=ПЕТРОВА").text
