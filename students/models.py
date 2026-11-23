from django.core.validators import MinLengthValidator
from django.db import models


class Student(models.Model):
    name = models.CharField("ФИО", max_length=150,
                            validators=[MinLengthValidator(2)])
    group = models.CharField("Учебная группа", max_length=50)
    normalized_name = models.CharField(max_length=150, editable=False)

    class Meta:
        ordering = ["name", "pk"]
        verbose_name = "Студент"
        verbose_name_plural = "Студенты"
        constraints = [
            models.CheckConstraint(condition=~models.Q(name=""),
                                   name="student_name_not_empty"),
            models.CheckConstraint(condition=~models.Q(group=""),
                                   name="student_group_not_empty"),
        ]

    def __str__(self):
        return f"{self.name} — {self.group}"

    def save(self, *args, **kwargs):
        self.normalized_name = self.name.casefold()
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | {
                "normalized_name",
            }
        super().save(*args, **kwargs)
