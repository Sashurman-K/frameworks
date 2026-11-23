from django.core.paginator import Paginator
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from . import queries
from .forms import ApplicationForm, SearchForm
from .models import Category, Confirmation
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
        request.POST if request.method == "POST" else None,
        initial={"student": request.GET.get("student", "")},
    )
    if request.method == "POST" and form.is_valid():
        from .models import Achievement
        with transaction.atomic():
            item = Achievement.objects.create(**form.cleaned_data)
            Confirmation.objects.create(achievement=item)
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
