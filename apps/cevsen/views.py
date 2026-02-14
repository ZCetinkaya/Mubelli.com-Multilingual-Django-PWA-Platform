from django.views.generic import ListView
from django.utils.translation import get_language, gettext_lazy as _
from .models import Bab, Satir
from apps.core.models import UserPreferences
from django.db.models import Prefetch
from apps.core.services.user_prefs import get_user_prefs

class CevsenView(ListView):
    model = Bab
    template_name = 'cevsen/ndx.html'
    context_object_name = 'bablar'

    def get_queryset(self):
            bab_no = self.request.GET.get('bab')
            aralik = self.request.GET.get('aralik')

            prefs = get_user_prefs(self.request)

            cevsen_bookmarks = prefs.bookmarks.get('cevsen', {}) if isinstance(prefs.bookmarks, dict) else {}
            last_bab_no = cevsen_bookmarks.get('last_bab', 1)
            okunan_id_listesi = cevsen_bookmarks.get('okunanlar', [])

            favorites = prefs.favorites if isinstance(prefs.favorites, dict) else {}
            favoriler = favorites.get('cevsen', [])

            satir_query = Satir.objects.prefetch_related('ceviriler')
            queryset = Bab.objects.prefetch_related(Prefetch('satirlar', queryset=satir_query))

            # Filtre modları
            view_read = self.request.GET.get('view_read')
            view_favs = self.request.GET.get('view_favs')

            if view_read:
                if okunan_id_listesi:
                    return queryset.filter(id__in=okunan_id_listesi)
                else:
                    return queryset.none()
            elif view_favs:
                if favoriler:
                    return queryset.filter(id__in=favoriler)
                else:
                    return queryset.none()

            if bab_no:
                return queryset.filter(sira_no=bab_no)
            elif aralik:
                start, end = map(int, aralik.split('-'))
                return queryset.filter(sira_no__range=(start, end))
            
            # NAVİGASYON MANTIĞI: 
            # Eğer last_bab_no veritabanındaki ID'si okunanlar listesindeyse, sira_no + 1'i göster
            current_bab = queryset.filter(sira_no=last_bab_no).first()
            if current_bab and current_bab.id in okunan_id_listesi:
                if last_bab_no < 100:
                    last_bab_no += 1
                else:
                    # 100 bittiyse duaya yönlendir (isteğe bağlı)
                    last_bab_no = 101 
            
            return queryset.filter(sira_no=last_bab_no)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # 1. Mevcut gösterilen babı belirle (URL'den veya queryset sonucundan)
        current_bab = context['bablar'].first()
        current_bab_no = current_bab.sira_no if current_bab else 1
        
        bab_no = self.request.GET.get('bab')
        aralik = self.request.GET.get('aralik')

        next_url = None
        prev_url = None

        # ARALIK (10'LU) MODU
        if aralik:
            try:
                start, end = map(int, aralik.split('-'))
                if start < 101:
                    next_url = f"?aralik={start + 10}-{end + 10}"
                elif start == 91:
                    next_url = "?aralik=101-101"
                
                if start > 1:
                    prev_url = f"?aralik={max(1, start - 10)}-{max(10, end - 10)}"
                elif start == 101:
                    prev_url = "?aralik=91-100"
            except ValueError: pass
        
        # TEKLİ MOD (URL'de bab olsa da olmasa da çalışmalı)
        else:
            current = int(current_bab_no)
            if current < 100:
                next_url = f"?bab={current + 1}"
            elif current == 100:
                next_url = "?aralik=101-101"
            
            if current > 1:
                prev_url = f"?bab={current - 1}"
            elif current == 101: # Dua sayfasındaysa 100'e dönsün
                prev_url = "?bab=100"

        prefs = get_user_prefs(self.request)

        # Mevcut gösterilen ilk bab (Sidebar verileri için)
        current_bab = context['bablar'].first()
        current_bab_no = current_bab.sira_no if current_bab else 1

        # Cevşen Tercihleri
        bookmarks = prefs.bookmarks if isinstance(prefs.bookmarks, dict) else {}
        cevsen_data = bookmarks.get('cevsen', {})
        okunanlar = cevsen_data.get('okunanlar', []) if isinstance(cevsen_data, dict) else []
        
        favorites = prefs.favorites if isinstance(prefs.favorites, dict) else {}
        favoriler = favorites.get('cevsen', [])

        # İlerleme (100 bab üzerinden)
        progress = len(okunanlar)

        # Çoklu bab modu için bab ID'leri (aralık seçiliyse)
        bab_ids = None
        aralik = self.request.GET.get('aralik')
        if aralik:
            # Sayfada gösterilen tüm babların ID'lerini al
            bab_ids = list(context['bablar'].values_list('id', flat=True))

        context.update({
            "next_url": next_url,
            "prev_url": prev_url,
            "bab_no": current_bab_no,
            'module_type': 'cevsen',
            'syf': 'cevsen',
            'current_item_id': current_bab.id if current_bab else None,
            'bab_no': current_bab_no,
            'okunanlar': okunanlar,
            'favoriler': favoriler,
            'progress': progress,
            'toplam_bab': 100,
            'bab_ids': bab_ids,  # Çoklu mod için bab ID listesi
            'is_already_read': current_bab.id in okunanlar if current_bab else False,
            'view_mode': 'read' if self.request.GET.get('view_read') else ('favs' if self.request.GET.get('view_favs') else 'normal'),

            # Seçiciler için listeler
            'tekli_liste': range(1, 101),
            'araliklar': [f"{i}-{i+9}" for i in range(1, 101, 10)],

            # Görünüm Ayarları (Hadis ile aynı anahtarlar)
            'current_font': prefs.font_families.get('cevsen', 'Amiri'),
            'current_size': prefs.font_sizes.get('cevsen', 32),
            'translation_list': [{'id': 'tr', 'name': _('Türkçe Meali')}],
            'current_translation': prefs.translations.get('cevsen', 'tr'),
            'aktif_dil': get_language(),
        })
        return context