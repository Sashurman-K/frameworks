from django.contrib import admin

from .models import Achievement, Category, Confirmation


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
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "description")
    search_fields = ("name", "description")
    ordering = ("name", "pk")
    inlines = (AchievementInline,)


@admin.register(Achievement)
class AchievementAdmin(admin.ModelAdmin):
    list_display = ("title", "student", "category", "review_status", "score")
    search_fields = ("title", "student__name", "category__name")
    list_filter = ("category", "student__group", "confirmation__status")
    list_select_related = ("student", "category", "confirmation")
    ordering = ("-pk",)
    list_per_page = 20
    inlines = (ConfirmationInline,)

    @admin.display(description="Статус", ordering="confirmation__status")
    def review_status(self, obj):
        return obj.status

    @admin.display(description="Баллы", ordering="confirmation__points")
    def score(self, obj):
        return obj.points


@admin.register(Confirmation)
class ConfirmationAdmin(admin.ModelAdmin):
    list_display = ("achievement", "status", "points")
    list_filter = ("status", "achievement__category")
    search_fields = ("achievement__title", "achievement__student__name")
    list_select_related = ("achievement",)
    autocomplete_fields = ("achievement",)


admin.site.site_header = "Система учёта достижений студентов"
admin.site.site_title = "Учёт достижений"
admin.site.index_title = "Управление портфолио"
