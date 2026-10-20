from django.shortcuts import render

from db import repository


def index(request):
    context = dict(repository.one("summary"))
    context["recent_achievements"] = repository.select("achievements")[:3]
    context["status_counts"] = repository.select("status_counts")
    return render(request, "homepage/index.html", context)


def page_not_found(request, exception):
    return render(request, "404.html", status=404)
