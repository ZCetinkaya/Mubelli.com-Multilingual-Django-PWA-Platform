from django.db import models
from datetime import timedelta, date

from apps.kuran.models.kuran import Ayet
from apps.hadis.models import Hadis
from apps.cevsen.models import Satir

class DailyContent(models.Model):
    date = models.DateField(unique=True, default=date.today)
    ayet = models.ForeignKey(Ayet, on_delete=models.SET_NULL, null=True, blank=True)
    hadis = models.ForeignKey(Hadis, on_delete=models.SET_NULL, null=True, blank=True)
    cevsen_satir = models.ForeignKey(Satir, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"Günün İçeriği: {self.date}"

    @classmethod
    def cleanup_old_content(cls, days=1):
        """Dünün ve daha eski günlük içerikleri siler."""
        threshold = date.today() - timedelta(days=days)
        deleted, _ = cls.objects.filter(date__lt=threshold).delete()
        return deleted