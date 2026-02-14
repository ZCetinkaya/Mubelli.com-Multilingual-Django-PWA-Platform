from django import forms
from .models import SliderImage, SliderTheme
from django.utils.translation import gettext_lazy as _

class SliderImageForm(forms.ModelForm):
    class Meta:
        model = SliderImage
        fields = ['image', 'title', 'theme']
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Dropdown'ı güzelleştirme ve varsayılan seçenek ekleme
        self.fields['theme'].empty_label = _("--- Kendi resimleri yükle ---")
        self.fields['theme'].widget.attrs.update({
            'class': 'w-full p-3 bg-slate-50 border border-slate-200 rounded-xl outline-none focus:ring-2 focus:ring-emerald-500 text-sm'
        })
        self.fields['theme'].required = False # Form seviyesinde zorunluluğu kaldırıyoruz