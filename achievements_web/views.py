from django.contrib import messages
from django.http import HttpResponseForbidden
from django.core.paginator import Paginator
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from . import queries
from .forms import ApplicationForm, SearchForm
from .models import Achievement, Category, Confirmation
from students.models import Student


def list_context(request, items):
    page = Paginator(items, 6).get_page(request.GET.get("page"))
    parameters = request.GET.copy()
    parameters.pop("page", None)
    return {"achievements": page.object_list, "page_obj": page,
            "pagination_query": parameters.urlencode()}


def achievement_list(request):
    return render(request, "achievements/list.html", {
        **list_context(request, queries.achievement_list()),
        "heading": "Достижения",
    })


def achievement_detail(request, achievement_id):
    item = get_object_or_404(queries.achievement_list(), pk=achievement_id)
    return render(request, "achievements/detail.html", {"item": item})


def search(request):
    form = SearchForm(request.GET)
    valid = form.is_valid()
    items = queries.search(form.cleaned_data) if valid else []
    return render(request, "achievements/search.html", {
        "form": form, **list_context(request, items),
    }, status=200 if valid else 400)


def confirmed(request):
    items = queries.achievement_list().filter(
        confirmation__status=Confirmation.Status.CONFIRMED,
    )
    return render(request, "achievements/list.html", {
        "heading": "Подтверждённые достижения", **list_context(request, items),
    })


def pending(request):
    items = queries.achievement_list().filter(
        confirmation__status=Confirmation.Status.PENDING,
    )
    return render(request, "achievements/list.html", {
        "heading": "Достижения на проверке", **list_context(request, items),
    })


@require_http_methods(["GET", "POST"])
def create_application(request):
    form = ApplicationForm(
        request.POST if request.method == "POST" else None, request.FILES or None,
        initial={"student": request.GET.get("student", "")},
    )
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            item = form.save()
            Confirmation.objects.create(achievement=item)
        messages.success(request, "Заявка отправлена на проверку.")
        return redirect("achievements:detail", achievement_id=item.pk)
    return render(request, "achievements/application_form.html", {
        "form": form,
        "can_submit": Student.objects.exists() and Category.objects.exists(),
    }, status=400 if form.errors else 200)


def statistics(request):
    return render(request, "achievements/statistics.html", {
        "categories": queries.category_statistics(),
        "students": queries.student_statistics(),
        "status_counts": [dict(status=row["status_name"], total=row["total"])
                          for row in queries.status_counts()],
        "point_summary": queries.point_summary(), **queries.activity(),
    })


def may_change(item):
    return item.status in ("На проверке", "Отклонено", "Без статуса")


@require_http_methods(["GET", "POST"])
def edit_application(request, achievement_id):
    with transaction.atomic():
        item = get_object_or_404(
            Achievement.objects.select_for_update(), pk=achievement_id,
        )
        if not may_change(item):
            return HttpResponseForbidden(
                "Подтверждённую или отозванную заявку изменять нельзя.",
            )
        form = ApplicationForm(
            request.POST if request.method == "POST" else None,
            request.FILES or None, instance=item,
        )
        if request.method == "POST" and form.is_valid():
            item = form.save()
            Confirmation.objects.update_or_create(
                achievement=item, defaults={"status": "На проверке", "points": 0},
            )
            messages.success(request, "Изменения сохранены. Заявка на проверке.")
            return redirect("achievements:detail", achievement_id=item.pk)
    return render(request, "achievements/application_form.html", {
        "form": form, "editing": True, "can_submit": True,
    }, status=400 if form.errors else 200)


@require_POST
def withdraw_application(request, achievement_id):
    with transaction.atomic():
        item = get_object_or_404(
            Achievement.objects.select_for_update(), pk=achievement_id,
        )
        if not may_change(item):
            return HttpResponseForbidden("Эту заявку уже нельзя отозвать.")
        Confirmation.objects.update_or_create(
            achievement=item, defaults={"status": "Отозвано", "points": 0},
        )
    messages.success(request, "Заявка отозвана. Запись сохранена в истории.")
    return redirect("achievements:detail", achievement_id=item.pk)
