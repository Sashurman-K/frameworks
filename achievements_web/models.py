from django.core.exceptions import ValidationError
from django.db import models

from students.models import Student


class Category(models.Model):
    name = models.CharField("Название", max_length=100)
    description = models.TextField("Описание", blank=True)
    normalized_name = models.CharField(max_length=100, editable=False)

    class Meta:
        ordering = ["name", "pk"]
        verbose_name = "Категория"
        verbose_name_plural = "Категории"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.normalized_name = self.name.casefold()
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | {
                "normalized_name",
            }
        super().save(*args, **kwargs)


class Achievement(models.Model):
    student = models.ForeignKey(
        Student, verbose_name="Студент", on_delete=models.PROTECT,
        related_name="achievements",
    )
    category = models.ForeignKey(
        Category, verbose_name="Категория", on_delete=models.PROTECT,
        related_name="achievements",
    )
    title = models.CharField("Название достижения", max_length=200)
    normalized_title = models.CharField(max_length=200, editable=False)

    class Meta:
        ordering = ["-pk"]
        verbose_name = "Достижение"
        verbose_name_plural = "Достижения"
        constraints = [models.CheckConstraint(
            condition=~models.Q(title=""), name="achievement_title_not_empty",
        )]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        self.normalized_title = self.title.casefold()
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | {
                "normalized_title",
            }
        super().save(*args, **kwargs)

    @property
    def student_name(self):
        return self.student.name

    @property
    def category_name(self):
        return self.category.name

    @property
    def status(self):
        try:
            return self.confirmation.status
        except Confirmation.DoesNotExist:
            return "Без статуса"

    @property
    def points(self):
        try:
            return self.confirmation.points
        except Confirmation.DoesNotExist:
            return 0


class Confirmation(models.Model):
    class Status(models.TextChoices):
        PENDING = "На проверке", "На проверке"
        CONFIRMED = "Подтверждено", "Подтверждено"
        REJECTED = "Отклонено", "Отклонено"

    achievement = models.OneToOneField(
        Achievement, verbose_name="Достижение", on_delete=models.CASCADE,
        related_name="confirmation",
    )
    status = models.CharField("Статус", max_length=20,
                              choices=Status.choices, default=Status.PENDING)
    points = models.PositiveIntegerField("Баллы", default=0)

    class Meta:
        ordering = ["-pk"]
        verbose_name = "Подтверждение"
        verbose_name_plural = "Подтверждения"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=[
                    "На проверке", "Подтверждено", "Отклонено",
                ]), name="confirmation_valid_status",
            ),
            models.CheckConstraint(condition=models.Q(points__gte=0),
                                   name="confirmation_nonnegative_points"),
        ]

    def __str__(self):
        return f"{self.achievement} — {self.status}"

    def clean(self):
        super().clean()
        if self.status != self.Status.CONFIRMED and self.points:
            raise ValidationError({
                "points": ("Баллы начисляются только "
                           "подтверждённому достижению."),
            })
