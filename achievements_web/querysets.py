"""Предметные выборки достижений, доступные и через менеджер objects."""
from django.db import models


class AchievementQuerySet(models.QuerySet):
    def with_details(self):
        return self.select_related("student", "category", "confirmation")

    def with_status(self, status):
        return self.filter(confirmation__status=status)

    def pending(self):
        from .models import Confirmation
        return self.with_status(Confirmation.Status.PENDING)

    def confirmed(self):
        from .models import Confirmation
        return self.with_status(Confirmation.Status.CONFIRMED)

    def rejected(self):
        from .models import Confirmation
        return self.with_status(Confirmation.Status.REJECTED)

    def withdrawn(self):
        from .models import Confirmation
        return self.with_status(Confirmation.Status.WITHDRAWN)

    def active(self):
        """Действующие заявки: на проверке или подтверждённые."""
        from .models import Confirmation
        return self.filter(confirmation__status__in=[
            Confirmation.Status.PENDING, Confirmation.Status.CONFIRMED,
        ])

    def not_withdrawn(self):
        from .models import Confirmation
        return self.exclude(confirmation__status=Confirmation.Status.WITHDRAWN)

    def for_date(self, day):
        return self.filter(achieved_on=day)

    def search_text(self, text, *, title_only=False):
        text = text.strip().casefold()
        if not text:
            return self
        if title_only:
            return self.filter(normalized_title__contains=text)
        return self.filter(
            models.Q(normalized_title__contains=text)
            | models.Q(student__normalized_name__contains=text)
            | models.Q(category__normalized_name__contains=text)
        )
