from django.db import models
from datetime import timedelta, date
from apps.core.models.city import City # Şehir modelinin aynı dosyada olduğunu varsayıyorum

class PrayerTime(models.Model):
    SOURCE_CHOICES = [
        ('diyanet', 'Diyanet'), 
        ('aladhan', 'Aladhan')
    ]

    city = models.ForeignKey(City, on_delete=models.CASCADE, related_name='prayer_times')
    date = models.DateField(verbose_name="Tarih")
    hdate = models.CharField(max_length=10, verbose_name="Hicri Tarih", null=True, blank=True)
    
    # Vakitler (Diyanet'ten gelen formatta saklamak en kolayı)
    fajr = models.CharField(max_length=10, verbose_name="İmsak")
    sunrise = models.CharField(max_length=10, verbose_name="Güneş")
    dhuhr = models.CharField(max_length=10, verbose_name="Öğle")
    asr = models.CharField(max_length=10, verbose_name="İkindi")
    maghrib = models.CharField(max_length=10, verbose_name="Akşam")
    isha = models.CharField(max_length=10, verbose_name="Yatsı")

    source = models.CharField(max_length=10, choices=SOURCE_CHOICES, default='diyanet')
    
    # Verinin ne zaman kaydedildiğini bilmekte fayda var
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Aynı şehir için aynı tarihte mükerrer kayıt olmasın
        unique_together = ('city', 'date', 'source')
        ordering = ['date']

    def __str__(self):
        return f"{self.city.name} - {self.date}"

    @classmethod
    def cleanup_old_records(cls, days=2):
        """Belirtilen gün sayısından eski namaz vakitlerini siler."""
        threshold = date.today() - timedelta(days=days)
        deleted, _ = cls.objects.filter(date__lt=threshold).delete()
        return deleted