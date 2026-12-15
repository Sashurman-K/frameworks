from django.urls import path

from . import views

app_name = "achievements"
urlpatterns = [
    path("", views.AchievementListView.as_view(), name="list"),
    path("add/", views.ApplicationCreateView.as_view(), name="add"),
    path("search/", views.AchievementSearchView.as_view(), name="search"),
    path("confirmed/", views.AchievementListView.as_view(
        status_filter="Подтверждено", page_title="Подтверждённые достижения"),
        name="confirmed"),
    path("pending/", views.AchievementListView.as_view(
        status_filter="На проверке", page_title="Достижения на проверке"),
        name="pending"),
    path("statistics/", views.statistics, name="statistics"),
    path("<int:achievement_id>/edit/", views.ApplicationUpdateView.as_view(),
         name="edit"),
    path("<int:achievement_id>/withdraw/", views.withdraw_application,
         name="withdraw"),
    path("<int:achievement_id>/", views.AchievementDetailView.as_view(),
         name="detail"),
    path("<slug:slug>/", views.AchievementDetailView.as_view(),
         name="detail_by_slug"),
]
