from html import escape

from django.urls import reverse

from homepage import data
from homepage.pages import page


def student_list(request):
    content = "".join(
        '<article><h2>'
        f'<a href="{reverse("students:detail", args=[item.id])}">'
        f'{escape(item.name)}</a></h2>'
        f'<p>Группа: {escape(item.group)}</p></article>'
        for item in data.students()
    )
    return page("Студенты", content or '<p>Студентов пока нет.</p>')


def student_detail(request, student_id):
    student = data.find_or_404(data.students(), student_id)
    items = [a for a in data.achievements() if a.student_id == student.id]
    content = (
        f'<p>Группа: {escape(student.group)}</p><h2>Достижения студента</h2>'
    )
    content += "".join(
        '<article>'
        f'<a href="{reverse("achievements:detail", args=[item.id])}">'
        f'{escape(item.title)}</a></article>'
        for item in items
    ) or '<p>У студента пока нет достижений.</p>'
    content += f'<p><a href="{reverse("students:list")}">Все студенты</a></p>'
    return page(student.name, content)
