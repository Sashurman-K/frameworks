from django.contrib import admin

from achievements_web.admin import AchievementInline
from .models import Student


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("name", "group")
    search_fields = ("name", "group")
    list_filter = ("group",)
    ordering = ("name", "pk")
    inlines = (AchievementInline,)
