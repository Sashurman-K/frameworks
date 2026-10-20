from html import escape

from django.urls import reverse

from homepage import data
from homepage.pages import page


def achievement_list(request):
    students = {item.id: item for item in data.students()}
    content = ""
    for item in data.achievements():
        student = students.get(item.student_id)
        name = escape(student.name) if student else "Студент не найден"
        content += (
            '<article><h2>'
            f'<a href="{reverse("achievements:detail", args=[item.id])}">'
            f'{escape(item.title)}</a></h2><p>{name}</p></article>'
        )
    return page("Достижения", content or '<p>Достижений пока нет.</p>')


def achievement_detail(request, achievement_id):
    item = data.find_or_404(data.achievements(), achievement_id)
    student = next(
        (s for s in data.students() if s.id == item.student_id), None,
    )
    category = next(
        (c for c in data.categories() if c.id == item.category_id), None,
    )
    confirmation = next(
        (c for c in data.confirmations() if c.achievement_id == item.id), None,
    )
    student_html = "Студент не найден"
    if student:
        student_html = (
            f'<a href="{reverse("students:detail", args=[student.id])}">'
            f'{escape(student.name)}</a>'
        )
    category_name = escape(category.name) if category else "Без категории"
    status = escape(confirmation.status) if confirmation else "Без статуса"
    points = confirmation.points if confirmation else 0
    return page(
        item.title,
        f'<article><dl><dt>Студент</dt><dd>{student_html}</dd>'
        f'<dt>Категория</dt><dd>{category_name}</dd>'
        f'<dt>Статус проверки</dt><dd>{status}</dd>'
        f'<dt>Баллы</dt><dd>{points}</dd></dl></article>'
        f'<a href="{reverse("achievements:list")}">Все достижения</a>',
    )
