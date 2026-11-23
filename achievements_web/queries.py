"""ORM-выражения ПР9. Каждый запрос используется страницами проекта."""
from django.db.models import Avg, Count, F, Max, Min, Q, Sum, Value
from django.db.models.functions import Coalesce

from students.models import Student
from .models import Achievement, Category, Confirmation


def achievement_list():
    # Q01: список, связи одним JOIN, сортировка по двум полям.
    return Achievement.objects.select_related(
        "student", "category", "confirmation",
    ).order_by("-pk", "title")


def student_list(group=""):
    # Q02: полный список. Q03: фильтр по группе.
    items = Student.objects.all()
    return items.filter(group=group) if group else items


def groups():
    # Q04: уникальные группы без извлечения полных объектов.
    return Student.objects.order_by("group").values_list(
        "group", flat=True,
    ).distinct()


def categories():
    # Q05: справочник категорий.
    return Category.objects.all()


def search(data):
    items = achievement_list()
    text = data.get("q", "").casefold()
    if text:
        # Q06: поиск по названию. Q07: составной поиск через Q.
        if data.get("title_only"):
            items = items.filter(normalized_title__contains=text)
        else:
            items = items.filter(
                Q(normalized_title__contains=text)
                | Q(student__normalized_name__contains=text)
                | Q(category__normalized_name__contains=text)
            )
    if data.get("category"):
        # Q08: фильтрация по связанной категории.
        items = items.filter(category=data["category"])
    if data.get("student"):
        # Q09: фильтрация по связанному студенту.
        items = items.filter(student=data["student"])
    if data.get("status") == "Без статуса":
        # Q10: отсутствие связи.
        items = items.filter(confirmation__isnull=True)
    elif data.get("status"):
        # Q11: поле связанной модели.
        items = items.filter(confirmation__status=data["status"])
    if data.get("exclude_rejected"):
        # Q12: исключение отклонённых записей.
        items = items.exclude(
            confirmation__status=Confirmation.Status.REJECTED)
    if data.get("date_from"):
        items = items.filter(achieved_on__gte=data["date_from"])
    if data.get("date_to"):
        items = items.filter(achieved_on__lte=data["date_to"])
    ordering = {
        "newest": ("-pk",), "title": ("title", "pk"),
        "student": ("student__name", "title", "pk"),
        "points": ("-confirmation__points", "pk"),
    }
    # Q13, Q14: сортировка по одному и нескольким/связанным полям.
    return items.order_by(*ordering.get(data.get("sort"), ("-pk",)))


def summary():
    # Q15: агрегат с условием.
    result = Achievement.objects.aggregate(
        achievements_count=Count("pk"),
        confirmed_count=Count("pk", filter=Q(
            confirmation__status=Confirmation.Status.CONFIRMED,
        )),
    )
    # Q16, Q17: количество справочных объектов.
    result["students_count"] = Student.objects.count()
    result["categories_count"] = Category.objects.count()
    return result


def category_statistics():
    # Q18: группировка, LEFT JOIN сохраняет категории без достижений.
    return Category.objects.annotate(
        total=Count("achievements"),
        confirmed=Count("achievements", filter=Q(
            achievements__confirmation__status=Confirmation.Status.CONFIRMED,
        )),
        total_points=Coalesce(Sum(
            "achievements__confirmation__points",
            filter=Q(
                achievements__confirmation__status=Confirmation.Status.CONFIRMED,
            )), Value(0)),
    )


def student_statistics():
    # Q19: аннотация количества и суммы для каждого студента.
    return Student.objects.annotate(
        total=Count("achievements"),
        total_points=Coalesce(Sum(
            "achievements__confirmation__points",
            filter=Q(
                achievements__confirmation__status=Confirmation.Status.CONFIRMED,
            )), Value(0)),
    ).annotate(student_id=F("pk"), student_name=F("name"))


def status_counts():
    # Q20: группировка статусов, в том числе отсутствующего подтверждения.
    return Achievement.objects.order_by().annotate(
        status_name=Coalesce("confirmation__status", Value("Без статуса")),
    ).values("status_name").annotate(total=Count("pk")).order_by("status_name")


def activity():
    # Q21: HAVING и Q22: отсутствие достижений у студента.
    return {
        "active_students_count": (
            student_statistics().filter(total__gt=0).count()
        ),
        "no_achievements_count": Student.objects.filter(
            achievements__isnull=True,
        ).count(),
    }


def point_summary():
    # Q23: среднее, минимум и максимум только подтверждённых баллов.
    return Confirmation.objects.filter(
        status=Confirmation.Status.CONFIRMED,
    ).aggregate(
        average=Avg("points"), minimum=Min("points"), maximum=Max("points"),
    )
