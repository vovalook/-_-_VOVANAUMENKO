from django.db import models
from django.db.models import Q


class FertilizerFlowerQuerySet(models.QuerySet):
    def active(self):
        return self.filter(status=self.model.Status.ACTIVE)

    def cancelled(self):
        return self.filter(status=self.model.Status.CANCELLED)

    def completed(self):
        return self.filter(status=self.model.Status.COMPLETED)

    def for_date(self, date):
        return self.filter(Q(application_date=date) | Q(application_date__isnull=True))


class FertilizerFlowerManager(models.Manager.from_queryset(FertilizerFlowerQuerySet)):
    pass
