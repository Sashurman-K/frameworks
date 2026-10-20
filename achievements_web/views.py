import sqlite3

from django.shortcuts import redirect, render
from django.http import Http404
from django.views.decorators.http import require_http_methods

from db import repository

from .forms import ApplicationForm, SearchForm


def achievement_list(request):
    return render(request, "achievements/list.html", {
        "achievements": repository.select("achievements"),
        "heading": "Достижения",
    })


def achievement_detail(request, achievement_id):
    item = repository.one("achievement_detail", [achievement_id])
    if item is None:
        raise Http404("Достижение не найдено")
    return render(request, "achievements/detail.html", {"item": item})


def search(request):
    form = SearchForm(request.GET)
    valid = form.is_valid()
    items = repository.search(
        form.cleaned_data["q"], form.cleaned_data["category"],
        form.cleaned_data["status"],
    ) if valid else []
    return render(request, "achievements/search.html", {
        "form": form, "achievements": items,
    }, status=200 if valid else 400)


def confirmed(request):
    return render(request, "achievements/list.html", {
        "heading": "Подтверждённые достижения",
        "achievements": repository.select("confirmed_achievements"),
    })


def pending(request):
    return render(request, "achievements/list.html", {
        "heading": "Достижения на проверке",
        "achievements": repository.select("pending_achievements"),
    })


@require_http_methods(["GET", "POST"])
def create_application(request):
    form = ApplicationForm(
        request.POST if request.method == "POST" else None,
        initial={"student": request.GET.get("student", "")},
    )
    if request.method == "POST" and form.is_valid():
        try:
            achievement_id = repository.create_application(
                form.cleaned_data["student"], form.cleaned_data["category"],
                form.cleaned_data["title"],
            )
        except (ValueError, sqlite3.IntegrityError):
            form.add_error(None, "Не удалось сохранить заявку. "
                           "Проверьте выбранного студента и категорию.")
        else:
            return redirect(
                "achievements:detail", achievement_id=achievement_id,
            )
    return render(request, "achievements/application_form.html", {
        "form": form,
        "can_submit": len(form.fields["student"].choices) > 1
        and len(form.fields["category"].choices) > 1,
    }, status=400 if form.errors else 200)


def statistics(request):
    return render(request, "achievements/statistics.html", {
        "categories": repository.select("category_statistics"),
        "students": repository.select("student_statistics"),
        "status_counts": repository.select("status_counts"),
        "active_students_count": repository.one(
            "active_students_count",
        )["total"],
        "no_achievements_count": len(
            repository.select("students_without_achievements"),
        ),
    })
