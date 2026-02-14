from django.db import models
from django.utils.translation import gettext_lazy as _


# Create your models here.
class Language(models.Model):
    code = models.CharField(_("Dil Kodu"), max_length=10, unique=True)
    name = models.CharField(_("Dil Adı"), max_length=50)
    native_name = models.CharField(_("Yerel Ad"), max_length=50)
    qurancomcode = models.CharField(max_length=25, verbose_name=_('Quran.com Meal için kod'))
    direction = models.CharField(
        _("Yazım Yönü"),
        max_length=3,
        choices=(("ltr", "LTR"), ("rtl", "RTL")),
        default="ltr",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = _("Dil")
        verbose_name_plural = _("Diller")
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.code})"