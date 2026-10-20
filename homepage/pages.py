"""Общий HTML-каркас страниц приложения."""
from html import escape

from django.http import HttpResponse
from django.urls import reverse


def page(title, content, status=200):
    navigation = "".join(
        f'<a href="{reverse(route)}">{label}</a>'
        for route, label in [
            ("homepage:index", "Главная"),
            ("students:list", "Студенты"),
            ("achievements:list", "Достижения"),
        ]
    )
    return HttpResponse(
        '<!doctype html><html lang="ru"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<title>{escape(title)} · Достижения студентов</title>'
        '<style>body{margin:0;background:#f3f6fa;color:#17283d;'
        'font:17px/1.6 system-ui,sans-serif}header{background:#153b62;'
        'color:white;padding:24px max(24px,calc((100% - 1000px)/2))}'
        'header strong{font-size:24px}nav{display:flex;gap:24px;'
        'flex-wrap:wrap;margin-top:12px}nav a{color:#fff}'
        'main{max-width:1000px;margin:40px auto;padding:0 24px}'
        'a{color:#17589b}article,.panel{background:white;padding:24px;'
        'border:1px solid #dbe3ee;border-radius:12px;margin:18px 0}'
        'h1,h2{line-height:1.3}h2{font-size:23px}dt{font-weight:700}'
        'dd{margin:0 0 16px}footer{max-width:1000px;margin:40px auto;'
        'padding:0 24px;color:#56677c}</style></head><body>'
        '<header><strong>Достижения студентов</strong>'
        f'<nav aria-label="Основная навигация">{navigation}</nav></header>'
        f'<main><h1>{escape(title)}</h1>{content}</main>'
        '<footer>Система учёта индивидуальных достижений студентов</footer>'
        '</body></html>',
        status=status,
    )
