from django.contrib import admin

from achievements_web.admin import AchievementInline, RussianSearchMixin
from .models import Student


@admin.register(Student)
class StudentAdmin(RussianSearchMixin, admin.ModelAdmin):
    normalized_search_fields = ("normalized_name",)
    list_display = ("name", "group", "user")
    autocomplete_fields = ("user",)
    search_fields = ("name", "group")
    list_filter = ("group",)
    ordering = ("name", "pk")
    inlines = (AchievementInline,)
