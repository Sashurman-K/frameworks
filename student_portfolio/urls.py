from django.urls import include, path

urlpatterns = [
    path("", include("homepage.urls")),
    path("students/", include("students.urls")),
    path("achievements/", include("achievements_web.urls")),
]

handler404 = "homepage.views.page_not_found"
