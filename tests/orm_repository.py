"""Адаптер утверждений старых HTTP-тестов к моделям ORM."""
from achievements_web import queries
from students.models import Student


def one(name, parameters=()):
    if name == "summary":
        return queries.summary()
    if name == "student_detail":
        obj = Student.objects.get(pk=parameters[0])
        return {"id": obj.pk, "name": obj.name, "group": obj.group}
    raise KeyError(name)


def select(name):
    if name != "achievements":
        raise KeyError(name)
    return [dict(id=obj.pk, title=obj.title, student_id=obj.student_id,
                 category_id=obj.category_id, status=obj.status,
                 points=obj.points) for obj in queries.achievement_list()]
