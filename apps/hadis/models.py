from django.db import models
from django.utils.translation import gettext_lazy as _
from apps.core.models import Language  # Senin mevcut dil modelin

class HadisSource(models.Model):
    """Hadis kaynakları / kitapları (Örn: Buhari, Müslim)"""
    internal_name = models.CharField(_("Sistem Adı"), max_length=100, help_text="Yazılımsal takip için (Örn: bukhari)")
    is_active = models.BooleanField(_("Aktif"), default=True)
    order = models.PositiveIntegerField(_("Sıra"), default=0)

    class Meta:
        verbose_name = _("Hadis Kaynağı")
        verbose_name_plural = _("Hadis Kaynakları")
        ordering = ['order']

    def __str__(self):
        return self.internal_name

class HadisSourceTranslation(models.Model):
    """Kitap isimlerinin farklı dillerdeki karşılığı"""
    source = models.ForeignKey(HadisSource, related_name='translations', on_delete=models.CASCADE)
    language = models.ForeignKey(Language, on_delete=models.CASCADE)
    display_name = models.CharField(_("Kitap Adı"), max_length=255, help_text="Örn: Buhari-i Şerif")

    class Meta:
        unique_together = ('source', 'language')
        verbose_name = _("Kaynak Çevirisi")
        verbose_name_plural = _("Kaynak Çevirileri")

class Hadis(models.Model):
    """Hadis ana kimliği (Sayısal veriler ve bağlantılar)"""
    GRADE_CHOICES = [
        ('sahih', _('Sahih')),
        ('hasen', _('Hasen')),
        ('daif', _('Zayıf')), # Eğer ekleyecekseniz
    ]    
    source = models.ForeignKey(HadisSource, on_delete=models.CASCADE, related_name='hadiths')
    hadith_no = models.CharField(_("Hadis No"), max_length=20, blank=True)
    text = models.TextField(_("Hadis Metni"), blank=True, null=True)
    grade = models.CharField(max_length=100, default='sahih', choices=GRADE_CHOICES)
    is_active = models.BooleanField(_("Aktif"), default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_featured = models.BooleanField(default=False)

    class Meta:
        verbose_name = _("Hadis")
        verbose_name_plural = _("Hadisler")

    def __str__(self):
        return f"{self.source.internal_name} - {self.hadith_no}"

    def get_content_by_lang(self, lang_code):
        """İstenen dil koduna göre içeriği getirir"""
        return self.contents.filter(language__code=lang_code).first()
    
    @property
    def grade_display(self):
        return dict(self.GRADE_CHOICES).get(self.grade)    

class HadisContent(models.Model):
    """Hadis metni, ravisi ve etiketleri (Dile bağlı alanlar)"""
    hadis = models.ForeignKey(Hadis, related_name='contents', on_delete=models.CASCADE)
    language = models.ForeignKey(Language, on_delete=models.CASCADE)
    content_text = models.TextField(_("Hadis Metni"))
    narrator = models.CharField(_("Ravi"), max_length=255, blank=True, help_text="Örn: Ebu Hureyre (r.a.)")
    tags = models.CharField(_("Etiketler"), max_length=500, blank=True, help_text="Virgülle ayırın: Sabır, Namaz, Ahlak")

    class Meta:
        unique_together = ('hadis', 'language')
        verbose_name = _("Hadis İçeriği")
        verbose_name_plural = _("Hadis İçerikleri")

    def __str__(self):
        return f"{self.hadis} ({self.language.code})"

    @property
    def tag_list(self):
        """Etiketleri liste olarak döndürür"""
        if not self.tags:
            return []
        return [tag.strip() for tag in self.tags.split(',') if tag.strip()]

    def save(self, *args, **kwargs):
        """Kaydetmeden önce etiketleri temizler (küçük harf ve boşluk ayarı)"""
        if self.tags:
            tag_set = set([t.strip().lower() for t in self.tags.split(',') if t.strip()])
            self.tags = ", ".join(tag_set)
        super().save(*args, **kwargs)

    def is_rtl(self):
        """Arapça gibi sağdan sola diller için kontrol"""
        return self.language.code in ['ar', 'fa', 'ur']