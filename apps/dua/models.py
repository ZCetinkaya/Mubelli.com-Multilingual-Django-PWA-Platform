from django.db import models
from fls import settings
from django.utils.translation import gettext_lazy as _

class Dua(models.Model):
    sira_no = models.PositiveIntegerField(unique=True, verbose_name=_("Dua Gösterim Sırası"))
    baslik = models.CharField(max_length=25, )

    class Meta:
        ordering = ['sira_no']
        verbose_name = _("Bab")
        verbose_name_plural = _("Bablar")

    def __str__(self):
        return f"{self.sira_no}. Bab"

    def satir_sayisi(self):
        return self.satirlar.count()

class Dua_Dil(models.Model):
    dua = models.ForeignKey(Dua, related_name='ceviriler', on_delete=models.CASCADE)
    dil_kodu = models.CharField(max_length=2, choices=settings.LANGUAGES)
    ceviri = models.TextField(verbose_name=_("Çeviri Metni"))

    class Meta:
        unique_together = ['dua', 'dil_kodu']


class Satir(models.Model):
    bab = models.ForeignKey(Dua, related_name='satirlar', on_delete=models.CASCADE)
    sira_no = models.PositiveIntegerField()
    arapca_metin = models.TextField(verbose_name=_("Arapça"))

    class Meta:
        ordering = ['sira_no']
        unique_together = ['bab', 'sira_no']

    def __str__(self):
        return f"{self.bab.sira_no}-{self.sira_no}"

    def tr_meali(self):
        """Kolayca Türkçe meale ulaşmak için kısa yol"""
        ceviri = self.ceviriler.filter(dil_kodu='tr').first()
        return ceviri.metin if ceviri else ""

class Ceviri(models.Model):
    satir = models.ForeignKey(Satir, related_name='ceviriler', on_delete=models.CASCADE)
    dil_kodu = models.CharField(max_length=5, default='tr')
    metin = models.TextField(verbose_name=_("Çeviri Metni"))

    class Meta:
        unique_together = ['satir', 'dil_kodu']