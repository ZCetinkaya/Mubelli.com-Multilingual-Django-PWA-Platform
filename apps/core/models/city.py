from django.db import models
from django.utils.translation import gettext_lazy as _
from .country import Country

class City(models.Model):
    """Ülkelere ait şehirler"""
    country = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='cities', verbose_name=_("Ülke"))
    diyanet_id = models.IntegerField(verbose_name=_("Diyanet ID"))
    name = models.CharField(max_length=100, verbose_name=_("Şehir Adı"))
    name_en = models.CharField(max_length=100, verbose_name=_("İngilizce Adı"), blank=True)
    is_active = models.BooleanField(default=True, verbose_name=_("Aktif mi?"))
    slug = models.CharField(max_length=100, verbose_name=_("Diyanet URL"), blank=True, null=True)
    #latitude longitude
    latitude = models.DecimalField(max_digits=9, decimal_places=6, verbose_name="Enlem", blank=True, null=True) 
    longitude = models.DecimalField(max_digits=9, decimal_places=6, verbose_name="Boylam", blank=True, null=True)

    class Meta:
        verbose_name = _("Şehir")
        verbose_name_plural = _("Şehirler")
        ordering = ['name']
        unique_together = [['country', 'diyanet_id']]

    def __str__(self):
        return f"{self.name} ({self.country.name})"