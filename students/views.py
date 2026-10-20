from django.shortcuts import redirect, render
from django.http import Http404
from django.views.decorators.http import require_http_methods

from db import repository

from .forms import StudentForm


def student_list(request):
    group = request.GET.get("group", "")
    groups = sorted({item["group"] for item in repository.students()})
    return render(request, "students/list.html", {
        "students": repository.students(group), "groups": groups,
        "selected_group": group,
    })


def student_detail(request, student_id):
    student = repository.one("student_detail", [student_id])
    if student is None:
        raise Http404("Студент не найден")
    return render(request, "students/detail.html", {
        "student": student,
        "achievements": repository.select(
            "student_achievements", [student_id],
        ),
    })


@require_http_methods(["GET", "POST"])
def create_student(request):
    form = StudentForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        student_id = repository.create_student(
            form.cleaned_data["name"], form.cleaned_data["group"],
        )
        return redirect("students:detail", student_id=student_id)
    return render(request, "students/form.html", {"form": form},
                  status=400 if form.errors else 200)
