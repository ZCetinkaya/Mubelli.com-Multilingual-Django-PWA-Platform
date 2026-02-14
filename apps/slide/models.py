from django.db import models
from django.utils.translation import gettext_lazy as _


class SliderTheme(models.Model):
    """Slider background theme with multiple images"""
    name = models.CharField(_("Tema Adı"), max_length=100)
    name_en = models.CharField(_("Theme Name (English)"), max_length=100, blank=True)
    description = models.TextField(_("Açıklama"), blank=True)
    is_active = models.BooleanField(_("Aktif"), default=True)
    order = models.IntegerField(_("Sıra"), default=0)
    created_at = models.DateTimeField(_("Oluşturma Tarihi"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Güncelleme Tarihi"), auto_now=True)

    class Meta:
        verbose_name = _("Slider Teması")
        verbose_name_plural = _("Slider Temaları")
        ordering = ['order', 'name']

    def __str__(self):
        return self.name

    def get_images(self):
        """Return all images for this theme"""
        return self.images.filter(is_active=True).order_by('order')


class SliderImage(models.Model):
    """Individual images for slider themes"""
    theme = models.ForeignKey(
        SliderTheme,
        on_delete=models.CASCADE,
        related_name='images',
        verbose_name=_("Tema")
    )
    image = models.ImageField(_("Resim"), upload_to='slider_themes/%Y/%m/')
    title = models.CharField(_("Başlık"), max_length=200, blank=True)
    alt_text = models.CharField(_("Alt Metin"), max_length=200, blank=True)
    is_active = models.BooleanField(_("Aktif"), default=True)
    order = models.IntegerField(_("Sıra"), default=0)
    created_at = models.DateTimeField(_("Oluşturma Tarihi"), auto_now_add=True)

    class Meta:
        verbose_name = _("Slider Resmi")
        verbose_name_plural = _("Slider Resimleri")
        ordering = ['theme', 'order']

    def __str__(self):
        return f"{self.theme.name} - {self.title or 'Resim'} #{self.order}"
