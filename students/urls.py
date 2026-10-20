from django.urls import path

from . import views

app_name = "students"
urlpatterns = [
    path("", views.student_list, name="list"),
    path("add/", views.create_student, name="add"),
    path("<int:student_id>/", views.student_detail, name="detail"),
]
