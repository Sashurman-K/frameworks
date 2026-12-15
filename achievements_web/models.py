from uuid import uuid4

from django.core.validators import FileExtensionValidator
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse

from students.models import Student
from .querysets import AchievementQuerySet
from .slugs import make_achievement_slug


def diploma_path(instance, filename):
    suffix = filename.rsplit(".", 1)[-1].lower()
    return f"diplomas/{uuid4().hex}.{suffix}"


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
    slug = models.SlugField(
        "Slug", max_length=180, unique=True, blank=True, editable=False,
        help_text="Формируется автоматически и сохраняется при переименовании.",
    )

    achieved_on = models.DateField("Дата достижения", null=True, blank=True)
    description = models.TextField("Описание результата", blank=True,
                                   max_length=2000)
    image = models.ImageField(
        "Изображение диплома", upload_to=diploma_path, blank=True,
        validators=[FileExtensionValidator(["jpg", "jpeg", "png", "webp"])],
    )

    objects = AchievementQuerySet.as_manager()

    class Meta:
        ordering = ["-pk"]
        verbose_name = "Достижение"
        verbose_name_plural = "Достижения"
        permissions = [("review_achievement", "Проверять достижения студентов")]
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(title=""), name="achievement_title_not_empty",
            ),
            models.CheckConstraint(
                condition=~models.Q(slug=""), name="achievement_slug_not_empty",
            ),
        ]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("achievements:detail_by_slug", kwargs={"slug": self.slug})

    def save(self, *args, **kwargs):
        self.normalized_title = self.title.casefold()
        if not self.slug:
            self.slug = make_achievement_slug(self.title)
            if kwargs.get("update_fields") is not None:
                kwargs["update_fields"] = set(kwargs["update_fields"]) | {"slug"}
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | {
                "normalized_title",
            }
        super().save(*args, **kwargs)

    def clean(self):
        super().clean()
        if self.achieved_on and self.achieved_on > timezone.localdate():
            raise ValidationError({
                "achieved_on": "Дата достижения не может быть в будущем.",
            })
        if self.achieved_on and self.student_id and self.title:
            duplicates = Achievement.objects.for_date(self.achieved_on).filter(
                student_id=self.student_id,
                normalized_title=self.title.casefold(),
            ).exclude(pk=self.pk).not_withdrawn()
            if duplicates.exists():
                raise ValidationError(
                    "У студента уже есть достижение с таким названием и датой.",
                )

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
        WITHDRAWN = "Отозвано", "Отозвано"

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
                    "На проверке", "Подтверждено", "Отклонено", "Отозвано",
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
