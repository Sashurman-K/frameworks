from django.urls import reverse

from . import data
from .pages import page


def index(request):
    return page(
        "Портфолио достижений",
        '<p>Студенты, их достижения и результаты проверки в одном месте.</p>'
        '<section class="panel"><h2>Обзор</h2>'
        f'<p>Студентов: {len(data.students())}</p>'
        f'<p>Достижений: {len(data.achievements())}</p>'
        f'<p><a href="{reverse("students:list")}">Посмотреть студентов</a></p>'
        f'<a href="{reverse("achievements:list")}">Все достижения</a>'
        '</section>',
    )


def page_not_found(request, exception):
    return page(
        "Страница не найдена",
        '<p>Такой страницы или объекта нет в системе.</p>'
        f'<a href="{reverse("homepage:index")}">Вернуться на главную</a>',
        status=404,
    )
