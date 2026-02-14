import json
from django.views.generic import ListView
from django.utils.translation import get_language
from apps.kuran.models.kuran import Ayet, Sure, SureCeviri, AyetMeal
from apps.kuran.models.tag import Tag, AyetTag
from apps.core.models import UserPreferences
import random
from apps.core.services.user_prefs import get_user_prefs

class KuranView(ListView):
    model = Ayet
    template_name = 'kuran/ndx.html'
    context_object_name = 'ayetler'

    def get_queryset(self):
        # Session context_processor tarafından yönetilir
        prefs = get_user_prefs(self.request)

        # JSONField ise direkt dict gelir, değilse boş dict ata
        bookmarks = prefs.bookmarks if isinstance(prefs.bookmarks, dict) else {}
        kuran_data = bookmarks.get('kuran', {})
        
        # Eğer içindeki veri hala string ise (eski hatalı kayıtlardan dolayı) temizle
        if isinstance(kuran_data, str):
            kuran_data = {}

        url_sayfa = self.request.GET.get('sayfa')
        if url_sayfa:
            try:
                self.sayfa_no = int(url_sayfa)
            except:
                self.sayfa_no = 1
        else:
            # Okunanlar listesini al
            okunanlar = kuran_data.get('okunanlar', [])
            if not isinstance(okunanlar, list):
                okunanlar = []

            last_page = kuran_data.get('last_page', 1)

            # Eğer last_page okunmuşsa, sıradaki okunmamış sayfayı bul
            if last_page in okunanlar:
                # 1'den 604'e kadar ilk okunmamış sayfayı bul
                next_unread = None
                for page in range(1, 605):
                    if page not in okunanlar:
                        next_unread = page
                        break

                # Eğer okunmamış sayfa varsa onu göster, yoksa 604'ü göster (tamamlanmış)
                self.sayfa_no = next_unread if next_unread else 604
            else:
                self.sayfa_no = last_page

        return Ayet.objects.filter(sayfa=self.sayfa_no).select_related('sure').prefetch_related('mealler', 'mealler__dil')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        dil_kodu = get_language()
        ayetler = context['ayetler']
        ilk_ayet = ayetler[0] if ayetler else None
        prefs = get_user_prefs(self.request)        

        # Sure çevirilerini al
        sure_cevirileri = {
            sc.sure_id: sc.cevirisi
            for sc in SureCeviri.objects.filter(dil__code=dil_kodu)
        }


        # 1 (Fatiha) ve 9 (Tevbe) değilse VE surenin 1. ayeti bu sayfadaysa
        context['show_besmele'] = ilk_ayet.sure_id not in [1, 9] and ilk_ayet.ayet_no == 1

        # Sure adını al
        sure_adi = ""
        if ilk_ayet:
            sure_adi = sure_cevirileri.get(ilk_ayet.sure_id, ilk_ayet.sure.arapca_adi)

        context['no_besmele_sure_ids'] = [1, 9]
        
        # Sure listesi (dropdown için) - çevirileriyle birlikte
        sureler_raw = Sure.objects.all().values('id', 'arapca_adi', 'baslangic_sayfa')
        sureler = [
            {
                'id': s['id'],
                'baslangic_sayfa': s['baslangic_sayfa'],
                'adi': sure_cevirileri.get(s['id'], s['arapca_adi'])
            }
            for s in sureler_raw
        ]

        # Kuran bookmarks verisi
        current_bookmarks = prefs.bookmarks if isinstance(prefs.bookmarks, dict) else {}
        kuran_bookmark = current_bookmarks.get('kuran', {})
        if isinstance(kuran_bookmark, str):
            try:
                kuran_bookmark = json.loads(kuran_bookmark)
            except (json.JSONDecodeError, TypeError):
                kuran_bookmark = {}
        if not isinstance(kuran_bookmark, dict):
            kuran_bookmark = {}

        # Okunan sayfalar listesi
        okunanlar = kuran_bookmark.get('okunanlar', [])
        if not isinstance(okunanlar, list):
            okunanlar = []

        # İlerleme hesapla (okunan sayfa sayısı / toplam sayfa * 100)
        progress = round((len(okunanlar) / 604) * 100)

        # Mevcut sayfanın okunmuş olup olmadığı
        is_current_page_read = self.sayfa_no in okunanlar

        # Mevcut dil için çevirmen/meal listesi
        cevirmenler = AyetMeal.objects.filter(
            dil__code=dil_kodu
        ).values_list('cevirmen', flat=True).distinct()

        translation_list = [
            {'id': c, 'name': c}
            for c in cevirmenler
        ]

        # Kullanıcının seçili meali (user_prefs.translations.kuran)

        translations_pref = prefs.translations if hasattr(prefs, 'translations') and isinstance(prefs.translations, dict) else {}
        current_translation = translations_pref.get('kuran', translation_list[0]['id'] if translation_list else 'none')

        # Birlestirilmis mealler - ayni meale sahip ardisik ayetleri grupla
        grouped_meals = []
        current_group = None

        for ayet in ayetler:
            # Secili cevirmene ait meali bul
            meal_obj = None
            for m in ayet.mealler.all():
                if m.dil.code == dil_kodu and m.cevirmen == current_translation:
                    meal_obj = m
                    break

            if meal_obj:
                meal_text = meal_obj.meal.strip() if meal_obj.meal else ''

                # Eger onceki grupla ayni meale sahipse, ayet numarasini ekle
                if current_group and current_group['meal_text'] == meal_text:
                    current_group['ayet_nums'].append(ayet.ayet_no)
                    current_group['end_ayet'] = ayet.ayet_no
                else:
                    # Yeni grup olustur
                    if current_group:
                        grouped_meals.append(current_group)

                    current_group = {
                        'start_ayet': ayet.ayet_no,
                        'end_ayet': ayet.ayet_no,
                        'ayet_nums': [ayet.ayet_no],
                        'meal_text': meal_text,
                        'meal_obj': meal_obj,
                        'ayet_id': ayet.id,
                    }
        tags_data = self.get_tags_data(dil_kodu)

        # Son grubu ekle
        if current_group:
            grouped_meals.append(current_group)

        context.update({
            'sayfa_no': self.sayfa_no,
            'sonraki_sayfa': self.sayfa_no + 1 if self.sayfa_no < 604 else None,
            'onceki_sayfa': self.sayfa_no - 1 if self.sayfa_no > 1 else None,
            'sure_adi': sure_adi,
            'aktif_dil': dil_kodu,
            'cuz_no': ilk_ayet.cuz if ilk_ayet else 1,
            'syf': 'kuran',
            'module_type': 'kuran',
            'sureler': sureler,
            'aktif_sure_id': ilk_ayet.sure_id if ilk_ayet else 1,
            'progress': progress,
            'okunanlar': okunanlar,
            'okunan_sayisi': len(okunanlar),
            'is_current_page_read': is_current_page_read,
            'translation_list': translation_list,
            'current_translation': current_translation,
            'grouped_meals': grouped_meals,
            'tag_list' : tags_data['random_20'],
            'all_tags' : tags_data['all_tags']
        })
        return context
    
    

    def get_tags_data(self, dil_kodu):
        
        # Sadece AyetTag tablosunda yer alan (en az bir ayete atanmış) benzersiz tag ID'lerini al
        used_tag_ids = AyetTag.objects.values_list('tag_id', flat=True).distinct()
        
        # Bu ID'lere sahip Tag nesnelerini çevirileriyle birlikte çek
        tags_queryset = Tag.objects.filter(id__in=used_tag_ids).prefetch_related('translations')
        
        all_tags = []
        for tag in tags_queryset:
            all_tags.append({
                'slug': tag.slug,
                'baslik': tag.get_baslik(dil_kodu)
            })
        
        # Alfabetik sırala (Select kutusu için daha düzgün durur)
        all_tags.sort(key=lambda x: x['baslik'])
        
        # Rastgele 20 tanesini seç (Linkler için)
        random_20 = random.sample(all_tags, min(len(all_tags), 20))
        
        return {
            'all_tags': all_tags,
            'random_20': random_20
        }    