from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.http import Http404
from django.urls import reverse
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from achievements_web import queries
from achievements_web.views import visible_achievements
from homepage.mixins import DataMixin
from .forms import StudentForm
from .models import Student


class StudentListView(DataMixin, ListView):
    template_name = "students/list.html"
    context_object_name = "students"
    page_title = "Студенты"
    paginate_by = None

    def get_queryset(self):
        self.group = self.request.GET.get("group", "")
        if len(self.group) > 50:
            raise Http404("Группа не найдена")
        return queries.student_list(self.group)

    def get_context_data(self, **kwargs):
        return {**super().get_context_data(**kwargs), "groups": queries.groups(),
                "selected_group": self.group}


class StudentDetailView(DataMixin, DetailView):
    model = Student
    pk_url_kwarg = "student_id"
    context_object_name = "student"
    template_name = "students/detail.html"

    def get_context_data(self, **kwargs):
        return {
            **super().get_context_data(**kwargs), "page_title": self.object.name,
            "achievements": visible_achievements(self.request.user).filter(
                student=self.object),
            "can_edit": self.request.user.is_authenticated and (
                self.request.user.is_staff or
                self.object.user_id == self.request.user.pk),
        }


class StudentFormMixin(DataMixin):
    model = Student
    form_class = StudentForm
    template_name = "students/form.html"
    http_method_names = ["get", "post", "head", "options"]

    def get_success_url(self):
        return reverse("students:detail", kwargs={"student_id": self.object.pk})


class StudentCreateView(LoginRequiredMixin, UserPassesTestMixin,
                        StudentFormMixin, CreateView):
    page_title = "Добавить студента"

    def test_func(self):
        return self.request.user.is_staff


class StudentUpdateView(LoginRequiredMixin, StudentFormMixin, UpdateView):
    pk_url_kwarg = "student_id"
    page_title = "Редактировать студента"

    def get_queryset(self):
        items = Student.objects.all()
        return items if self.request.user.is_staff else items.filter(
            user=self.request.user)

    def get_context_data(self, **kwargs):
        return {**super().get_context_data(**kwargs), "editing": True}

    def form_valid(self, form):
        response = super().form_valid(form)
        if self.object.user_id:
            user = self.object.user
            user.name = self.object.name
            user.save(update_fields=["name"])
        return response
