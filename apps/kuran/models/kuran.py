from django.db import models
from apps.core.models import Language  # Dil modeliniz core app'inde ise

class Sure(models.Model):
    id = models.PositiveIntegerField(primary_key=True)  # Quran.com'daki chapter_id
    arapca_adi = models.CharField(max_length=50)
    baslangic_sayfa = models.PositiveIntegerField(default=1)
    bitis_sayfa = models.PositiveIntegerField(default=1)
    ayet_sayisi = models.PositiveIntegerField(default=0)
    inis_yeri = models.CharField(
        max_length=10, 
        choices=[('mekki', 'Mekki'), ('medeni', 'Medeni')], 
        default='mekki'
    )
    cuz_baslangic = models.PositiveIntegerField(default=1)
    cuz_bitis = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ['id']
        verbose_name = 'Sure'
        verbose_name_plural = 'Sureler'

    def __str__(self):
        return f"{self.id}. {self.arapca_adi}"


class SureCeviri(models.Model):
    sure = models.ForeignKey(Sure, on_delete=models.CASCADE, related_name='ceviriler')
    dil = models.ForeignKey(Language, on_delete=models.CASCADE, related_name='sure_cevirileri')
    cevirisi = models.CharField(max_length=100)

    class Meta:
        unique_together = ('sure', 'dil')
        verbose_name = 'Sure Çevirisi'
        verbose_name_plural = 'Sure Çevirileri'

    def __str__(self):
        return f"{self.sure} - {self.dil.name}"


class Ayet(models.Model):
    sure = models.ForeignKey(Sure, on_delete=models.CASCADE, related_name='ayetler')
    ayet_no = models.PositiveIntegerField()
    arapca_metin = models.TextField()  # Quran.com (Uthmani script)
    arapca_diyanet = models.TextField(blank=True, default='')  # Diyanet (Türk imlası)
    sayfa = models.PositiveIntegerField()
    cuz = models.PositiveIntegerField()
    hizb = models.PositiveIntegerField(null=True, blank=True)
    secde = models.CharField(max_length=10, null=True, blank=True)
    is_featured = models.BooleanField(default=False)

    def get_tags_for_language(self, dil_kodu='tr'):
        return [tag_rel.tag.get_baslik(dil_kodu) for tag_rel in self.tags.all()]

    class Meta:
        unique_together = ['sure', 'ayet_no']
        ordering = ['sure', 'ayet_no']
        verbose_name = 'Ayet'
        verbose_name_plural = 'Ayetler'

    def __str__(self):
        return f"{self.sure_id}:{self.ayet_no}"


class AyetMeal(models.Model):
    ayet = models.ForeignKey(Ayet, on_delete=models.CASCADE, related_name='mealler')
    dil = models.ForeignKey(Language, on_delete=models.CASCADE, related_name='ayet_mealleri')
    cevirmen = models.CharField(max_length=100)
    meal = models.TextField()
    dipnot = models.TextField(null=True, blank=True)
    is_official = models.BooleanField(default=False)

    class Meta:
        unique_together = ('ayet', 'dil', 'cevirmen')
        verbose_name = 'Ayet Meali'
        verbose_name_plural = 'Ayet Mealleri'

    def __str__(self):
        return f"{self.ayet} - {self.dil.name} ({self.cevirmen})"
    

