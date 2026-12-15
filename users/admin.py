from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from students.models import Student
from .models import User


class StudentInline(admin.StackedInline):
    model = Student
    extra = 0
    max_num = 1


@admin.register(User)
class PortfolioUserAdmin(UserAdmin):
    list_display = ("username", "name", "email", "is_staff", "is_active")
    search_fields = ("username", "name", "email")
    fieldsets = UserAdmin.fieldsets + (("Профиль", {"fields": ("name",)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Профиль", {"fields": ("name", "email")}),
    )
    inlines = (StudentInline,)
