from django.db import models
from django.utils.translation import gettext_lazy as _


class Country(models.Model):
    """Diyanet'in desteklediği ülkeler"""
    diyanet_id = models.IntegerField(unique=True, verbose_name=_("Diyanet ID"))
    name = models.CharField(max_length=100, verbose_name=_("Ülke Adı"))
    name_en = models.CharField(max_length=100, verbose_name=_("İngilizce Adı"), blank=True)
    code = models.CharField(max_length=2, blank=True, verbose_name=_("Ülke Kodu"))  # TR, DE, FR, etc.
    is_active = models.BooleanField(default=True, verbose_name=_("Aktif mi?"))

    class Meta:
        verbose_name = _("Ülke")
        verbose_name_plural = _("Ülkeler")
        ordering = ['name']

    def __str__(self):
        return self.name