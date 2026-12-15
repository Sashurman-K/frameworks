from django.urls import path

from . import views

app_name = "students"
urlpatterns = [
    path("", views.StudentListView.as_view(), name="list"),
    path("add/", views.StudentCreateView.as_view(), name="add"),
    path("<int:student_id>/edit/", views.StudentUpdateView.as_view(), name="edit"),
    path("<int:student_id>/", views.StudentDetailView.as_view(), name="detail"),
]
