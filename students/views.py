from django.shortcuts import render

from homepage import data


def student_list(request):
    return render(request, "students/list.html", {"students": data.students()})


def student_detail(request, student_id):
    student = data.find_or_404(data.students(), student_id)
    items = [a for a in data.achievements() if a.student_id == student.id]
    return render(request, "students/detail.html", {
        "student": student,
        "achievements": data.achievement_rows(items),
    })
