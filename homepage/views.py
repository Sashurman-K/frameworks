from django.shortcuts import render
from django.views.generic import TemplateView

from achievements_web import queries
from achievements_web.views import visible_achievements
from .mixins import DataMixin


class HomeView(DataMixin, TemplateView):
    template_name = "homepage/index.html"
    page_title = "Главная"

    def get_context_data(self, **kwargs):
        return {
            **super().get_context_data(**kwargs), **queries.summary(),
            "recent_achievements": visible_achievements(self.request.user)[:3],
            "status_counts": [dict(status=row["status_name"], total=row["total"])
                              for row in queries.status_counts()],
        }


def page_not_found(request, exception):
    return render(request, "404.html", status=404)
