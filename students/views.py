from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from achievements_web import queries
from .forms import StudentForm
from .models import Student


def student_list(request):
    group = request.GET.get("group", "")
    if len(group) > 50:
        raise Http404("Группа не найдена")
    return render(request, "students/list.html", {
        "students": queries.student_list(group), "groups": queries.groups(),
        "selected_group": group,
    })


def student_detail(request, student_id):
    student = get_object_or_404(Student, pk=student_id)
    return render(request, "students/detail.html", {
        "student": student,
        "achievements": queries.achievement_list().filter(student=student),
    })


@require_http_methods(["GET", "POST"])
def create_student(request):
    form = StudentForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        student = form.save()
        return redirect("students:detail", student_id=student.pk)
    return render(request, "students/form.html", {"form": form},
                  status=400 if form.errors else 200)


@require_http_methods(["GET", "POST"])
def edit_student(request, student_id):
    student = get_object_or_404(Student, pk=student_id)
    form = StudentForm(request.POST if request.method == "POST" else None,
                       instance=student)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("students:detail", student_id=student.pk)
    return render(request, "students/form.html", {
        "form": form, "editing": True,
    }, status=400 if form.errors else 200)
