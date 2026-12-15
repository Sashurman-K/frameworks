from students.models import Student


def portfolio_context(request):
    """Общие данные шапки сайта и доступность раздела проверки."""
    user = request.user
    return {
        "portfolio_site_name": "Достижения студентов",
        "portfolio_students_count": Student.objects.count(),
        "can_review_achievements": user.is_authenticated and user.is_staff
        and user.has_perm("achievements_web.review_achievement")
        and user.has_perm("achievements_web.view_confirmation"),
    }
