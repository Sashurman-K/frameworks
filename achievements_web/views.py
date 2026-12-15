from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from homepage.mixins import DataMixin
from students.models import Student
from . import queries
from .forms import ApplicationForm, SearchForm
from .models import Achievement, Category, Confirmation


def visible_achievements(user):
    items = queries.achievement_list()
    if user.is_staff:
        return items
    if user.is_authenticated:
        return items.filter(student__user=user)
    return items.none()


class AchievementListView(LoginRequiredMixin, DataMixin, ListView):
    model = Achievement
    template_name = "achievements/list.html"
    context_object_name = "achievements"
    page_title = "Достижения"
    status_filter = None
    allow_empty = True

    def get_queryset(self):
        items = visible_achievements(self.request.user)
        return items.with_status(self.status_filter) if self.status_filter else items

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["heading"] = self.page_title
        context["total_achievements"] = context["paginator"].count
        return context


class AchievementDetailView(LoginRequiredMixin, DataMixin, DetailView):
    template_name = "achievements/detail.html"
    context_object_name = "item"
    pk_url_kwarg = "achievement_id"

    def get_queryset(self):
        return visible_achievements(self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["page_title"] = self.object.title
        return context


class AchievementSearchView(AchievementListView):
    template_name = "achievements/search.html"
    page_title = "Поиск достижений"

    def get_queryset(self):
        self.filter_form = SearchForm(self.request.GET, user=self.request.user)
        if not self.filter_form.is_valid():
            return Achievement.objects.none()
        return queries.search(self.filter_form.cleaned_data).filter(
            pk__in=visible_achievements(self.request.user).values("pk"),
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["form"] = self.filter_form
        return context

    def render_to_response(self, context, **response_kwargs):
        if self.filter_form.errors:
            response_kwargs["status"] = 400
        return super().render_to_response(context, **response_kwargs)


class ApplicationFormMixin(DataMixin):
    form_class = ApplicationForm
    template_name = "achievements/application_form.html"
    http_method_names = ["get", "post", "head", "options"]

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), "user": self.request.user}

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["editing"] = self.object is not None
        context["can_submit"] = Category.objects.exists() and (
            Student.objects.exists() if self.request.user.is_staff
            else Student.objects.filter(user=self.request.user).exists()
        )
        return context


class ApplicationCreateView(LoginRequiredMixin, ApplicationFormMixin, CreateView):
    page_title = "Подать заявку"

    def get_initial(self):
        return {**super().get_initial(),
                "student": self.request.GET.get("student", "")}

    def form_valid(self, form):
        with transaction.atomic():
            response = super().form_valid(form)
            Confirmation.objects.create(achievement=self.object)
        messages.success(self.request, "Заявка отправлена на проверку.")
        return response


def may_change(item):
    return item.status in (
        Confirmation.Status.PENDING, Confirmation.Status.REJECTED, "Без статуса",
    )


class ApplicationUpdateView(LoginRequiredMixin, ApplicationFormMixin, UpdateView):
    page_title = "Редактировать заявку"
    pk_url_kwarg = "achievement_id"

    def get_queryset(self):
        return visible_achievements(self.request.user).select_for_update()

    def get_object(self, queryset=None):
        item = super().get_object(queryset)
        if not may_change(item):
            raise PermissionDenied(
                "Подтверждённую или отозванную заявку изменять нельзя.",
            )
        return item

    def post(self, request, *args, **kwargs):
        with transaction.atomic():
            return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)
        Confirmation.objects.update_or_create(
            achievement=self.object,
            defaults={"status": Confirmation.Status.PENDING, "points": 0},
        )
        messages.success(self.request, "Изменения сохранены. Заявка на проверке.")
        return response


@login_required
@require_POST
def withdraw_application(request, achievement_id):
    with transaction.atomic():
        item = get_object_or_404(
            visible_achievements(request.user).select_for_update(), pk=achievement_id,
        )
        if not may_change(item):
            raise PermissionDenied("Эту заявку уже нельзя отозвать.")
        Confirmation.objects.update_or_create(
            achievement=item,
            defaults={"status": Confirmation.Status.WITHDRAWN, "points": 0},
        )
    messages.success(request, "Заявка отозвана. Запись сохранена в истории.")
    return redirect(item)


def statistics(request):
    return render(request, "achievements/statistics.html", {
        "categories": queries.category_statistics(),
        "students": queries.student_statistics(),
        "status_counts": [dict(status=row["status_name"], total=row["total"])
                          for row in queries.status_counts()],
        "point_summary": queries.point_summary(), **queries.activity(),
    })
