from django.urls import path

from . import views

app_name = "achievements"
urlpatterns = [
    path("", views.achievement_list, name="list"),
    path("add/", views.create_application, name="add"),
    path("search/", views.search, name="search"),
    path("confirmed/", views.confirmed, name="confirmed"),
    path("pending/", views.pending, name="pending"),
    path("statistics/", views.statistics, name="statistics"),
    path("<int:achievement_id>/", views.achievement_detail, name="detail"),
]
