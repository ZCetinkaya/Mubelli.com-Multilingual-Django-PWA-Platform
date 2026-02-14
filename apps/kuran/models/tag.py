from django.db import models
from apps.core.models import Language
from apps.kuran.models.kuran import Ayet

class Tag(models.Model):
    slug = models.SlugField(unique=True)

    def __str__(self):
        return self.slug

    def get_baslik(self, dil_kodu='tr'):
        """O anki dildeki başlığı döner, yoksa slug döner."""
        translation = self.translations.filter(dil__code=dil_kodu).first()
        return translation.baslik if translation else self.slug    
    

class TagDil(models.Model):
    tag = models.ForeignKey(Tag, related_name='translations', on_delete=models.CASCADE)
    dil = models.ForeignKey(Language, on_delete=models.CASCADE, related_name='tag_cevirileri')
    baslik = models.CharField(max_length=50)

    class Meta:
        unique_together = ('tag', 'dil')

class AyetTag(models.Model):
    ayet = models.ForeignKey(Ayet, related_name='tags', on_delete=models.CASCADE)
    tag = models.ForeignKey(Tag, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('ayet', 'tag')