from django.views.generic import FormView, TemplateView
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from .models import SliderTheme, SliderImage
from .forms import SliderImageForm # Resim yükleme formu

from django.utils import timezone
from apps.core.services.user_prefs import get_user_prefs
from apps.giris.models import PrayerTime
from django.utils import translation
from apps.core.utils import get_or_create_daily_content
from django.db.models import Count
from django.utils.translation import gettext_lazy as _

class Slide(FormView):
    template_name = 'slide/ndx.html'
    form_class = SliderImageForm
    success_url = reverse_lazy('slide:settings')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Kullanıcının aktif temasını veya tüm temaları gönder
        context['themes'] = SliderTheme.objects.filter(is_active=True).annotate(resim_sayisi=Count('images'))
        # Son yüklenen resimleri listele
        context['current_images'] = SliderImage.objects.filter(is_active=True).order_by('-created_at')[:8]
        return context

    def form_valid(self, form):
        # Resim yüklendiğinde kullanıcıya ait veya varsayılan bir temaya bağla
        instance = form.save(commit=False)
        # Örnek: Eğer özel bir kullanıcı teması varsa ona ata
        # instance.theme = request.user.user_theme 
        instance.save()
        return super().form_valid(form)
    
    def form_valid(self, form):
        instance = form.save(commit=False)
        
        # Eğer kullanıcı tema seçmediyse
        if not instance.theme:
            # "Genel" isimli bir tema var mı bak, yoksa oluştur
            default_theme, created = SliderTheme.objects.get_or_create(
                name="Genel Galeri",
                defaults={'name_en': 'General Gallery', 'is_active': True}
            )
            instance.theme = default_theme
        
        instance.save()
        return super().form_valid(form)
    



class FullscreenView(TemplateView):
    template_name = 'slide/fullscreen.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Tema ID'sini URL'den al
        theme_id = self.request.GET.get('t')
        db_images = []
        
        if theme_id and theme_id != 'local':
            # Eğer bir hazır tema seçildiyse o temaya ait aktif resimleri çek
            theme = get_object_or_404(SliderTheme, id=theme_id, is_active=True)
            # Resimlerin tam URL'lerini listeye ekle
            db_images = [img.image.url for img in theme.images.filter(is_active=True).order_by('order')]

        context['db_images'] = db_images  # Template'e gönder

        # 1. Namaz Vakitleri Mantığı
        prefs = get_user_prefs(self.request)
        prayer_list = []
        city_name = "Seçilmedi"

        if prefs:
            city_data = prefs.get_last_city_data()
            #provider = prefs[city_id]["provider"]
            if city_data:
                today = timezone.now().date()
                # Bugün veya en yakın gelecek tarihi al (Diyanet yarından itibaren veri veriyor)
                times = PrayerTime.objects.filter(
                    city_id=city_data['id'],
                    source=city_data['provider'],
                    date__gte=today
                ).order_by('date').first()
                if times:
                    city_name = times.city.name
                    prayer_list = [
                        {'ad': _('İmsak'), 'saat': times.fajr, 'key': 'fajr'},
                        {'ad': _('Güneş'), 'saat': times.sunrise, 'key': 'sunrise'},
                        {'ad': _('Öğle'), 'saat': times.dhuhr, 'key': 'dhuhr'},
                        {'ad': _('İkindi'), 'saat': times.asr, 'key': 'asr'},
                        {'ad': _('Akşam'), 'saat': times.maghrib, 'key': 'maghrib'},
                        {'ad': _('Yatsı'), 'saat': times.isha, 'key': 'isha'},
                    ]

        # 2. GÜNÜN İÇERİĞİ MANTIĞI
        daily = get_or_create_daily_content()
        lang_code = translation.get_language()
        display_list = []

        # Ayet Çekme
        if daily.ayet:
            # 1. Ayetin Mealini Çek (Related name: mealler)
            meal_obj = daily.ayet.mealler.filter(dil__code=lang_code).order_by('-is_official').first()
            
            if meal_obj:
                # 2. Surenin İsim Çevirisini Çek (Yoksa Arapça adını kullan)
                sure_adi_obj = daily.ayet.sure.ceviriler.filter(dil__code=lang_code).first()
                sure_adi = sure_adi_obj.cevirisi if sure_adi_obj else daily.ayet.sure.arapca_adi

                display_list.append({
                    'label': _('Günün Ayeti'),
                    'metin': meal_obj.meal,
                    'kaynak': f"{sure_adi} {daily.ayet.ayet_no}"
                })

        # Hadis Çekme
        if daily.hadis:
            hadis_content = daily.hadis.get_content_by_lang(lang_code)
            if hadis_content:
                display_list.append({
                    'label': _('Günün Hadisi'),
                    'metin': hadis_content.content_text,
                    'kaynak': hadis_content.narrator or daily.hadis.source.internal_name
                })

        # Cevşen Çekme
        if daily.cevsen_satir:
            cevsen_content = daily.cevsen_satir.ceviriler.filter(dil_kodu=lang_code).first()
            if cevsen_content:
                display_list.append({
                    'label': _("Cevşen'den İnciler"),
                    'metin': cevsen_content.metin,
                    'kaynak': f"{daily.cevsen_satir.bab.sira_no}. Bab"
                })

        # Eğer hiçbir içerik bulunamazsa (Fallback)
        if not display_list:
            display_list.append({'label': _('Hoşgeldiniz'), 'metin': _('Mubelli Canlı Görünüm'), 'kaynak': ''})

        context['namaz_vakitleri'] = prayer_list
        context['city_name'] = city_name
        context['prefs'] = prefs # Bildirim ayarları için lazım
        context['display_contents'] = display_list # Template'de dönecek liste
        
        return context