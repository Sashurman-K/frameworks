from django.contrib import admin
from django.db.models import Q

from .models import Achievement, Category, Confirmation


class RussianSearchMixin:
    normalized_search_fields = ()

    def get_search_results(self, request, queryset, search_term):
        if not search_term.strip():
            return queryset, False
        condition = Q()
        for field in self.normalized_search_fields:
            condition |= Q(**{f"{field}__contains": search_term.casefold()})
        return queryset.filter(condition), False


class AchievementInline(admin.TabularInline):
    model = Achievement
    fields = ("title", "student", "category")
    readonly_fields = fields
    extra = 0
    show_change_link = True

    def has_add_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("student", "category")


class ConfirmationInline(admin.StackedInline):
    model = Confirmation
    extra = 0
    max_num = 1


@admin.register(Category)
class CategoryAdmin(RussianSearchMixin, admin.ModelAdmin):
    normalized_search_fields = ("normalized_name",)
    list_display = ("name", "description")
    search_fields = ("name", "description")
    ordering = ("name", "pk")
    inlines = (AchievementInline,)


@admin.register(Achievement)
class AchievementAdmin(RussianSearchMixin, admin.ModelAdmin):
    normalized_search_fields = (
        "normalized_title", "student__normalized_name",
        "category__normalized_name",
    )
    list_display = ("title", "student", "category", "review_status", "score")
    search_fields = ("title", "student__name", "category__name")
    list_filter = ("category", "student", "student__group", "confirmation__status",
                   "achieved_on")
    list_select_related = ("student", "category", "confirmation")
    ordering = ("-pk",)
    list_per_page = 20
    inlines = (ConfirmationInline,)
    readonly_fields = ("slug",)
    view_on_site = True

    @admin.display(description="Статус", ordering="confirmation__status")
    def review_status(self, obj):
        return obj.status

    @admin.display(description="Баллы", ordering="confirmation__points")
    def score(self, obj):
        return obj.points


@admin.register(Confirmation)
class ConfirmationAdmin(RussianSearchMixin, admin.ModelAdmin):
    normalized_search_fields = (
        "achievement__normalized_title", "achievement__student__normalized_name",
    )
    list_display = ("achievement", "status", "points")
    list_filter = ("status", "achievement__category")
    search_fields = ("achievement__title", "achievement__student__name")
    list_select_related = ("achievement",)
    autocomplete_fields = ("achievement",)


admin.site.site_header = "Система учёта достижений студентов"
admin.site.site_title = "Учёт достижений"
admin.site.index_title = "Управление портфолио"
