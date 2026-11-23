from django.shortcuts import render

from achievements_web import queries


def index(request):
    return render(request, "homepage/index.html", {
        **queries.summary(),
        "recent_achievements": queries.achievement_list()[:3],
        "status_counts": [dict(status=row["status_name"], total=row["total"])
                          for row in queries.status_counts()],
    })


def page_not_found(request, exception):
    return render(request, "404.html", status=404)
