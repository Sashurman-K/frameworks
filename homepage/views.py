from django.shortcuts import render

from . import data


def index(request):
    context = {
        "students_count": len(data.students()),
        "achievements_count": len(data.achievements()),
        "categories_count": len(data.categories()),
        "recent_achievements": data.achievement_rows()[-3:][::-1],
    }
    return render(request, "homepage/index.html", context)


def page_not_found(request, exception):
    return render(request, "404.html", status=404)
