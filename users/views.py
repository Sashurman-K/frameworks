from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.urls import reverse_lazy
from django.views.generic import CreateView, TemplateView, UpdateView

from homepage.mixins import DataMixin
from students.models import Student
from .forms import ProfileForm, RegistrationForm


class RegisterView(DataMixin, CreateView):
    form_class = RegistrationForm
    template_name = "users/form.html"
    page_title = "Регистрация"
    success_url = reverse_lazy("users:registration_done")

    def form_valid(self, form):
        with transaction.atomic():
            response = super().form_valid(form)
            Student.objects.create(user=self.object, name=self.object.name,
                                   group=form.cleaned_data["group"])
        return response


class RegistrationDoneView(DataMixin, TemplateView):
    template_name = "users/registration_done.html"
    page_title = "Регистрация завершена"


class ProfileView(LoginRequiredMixin, DataMixin, TemplateView):
    template_name = "users/profile.html"
    page_title = "Мой профиль"


class ProfileUpdateView(LoginRequiredMixin, DataMixin, UpdateView):
    form_class = ProfileForm
    template_name = "users/form.html"
    page_title = "Редактировать профиль"
    success_url = reverse_lazy("users:profile")

    def get_object(self, queryset=None):
        return self.request.user

    def form_valid(self, form):
        with transaction.atomic():
            response = super().form_valid(form)
            student = Student.objects.filter(user=self.object).first()
            if student:
                student.name = self.object.name
                student.save(update_fields=["name"])
        return response
