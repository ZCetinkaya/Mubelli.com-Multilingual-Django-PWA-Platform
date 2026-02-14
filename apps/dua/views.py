from django.views.generic import ListView
from django.utils.translation import get_language, gettext_lazy as _
from .models import Dua, Dua_Dil, Ceviri, Satir
from apps.core.models import UserPreferences
from django.db.models import Prefetch
from apps.core.services.user_prefs import get_user_prefs


class DuaView(ListView):
    model = Dua
    template_name = 'dua/ndx.html'
    context_object_name = 'dualar'

    def get_queryset(self):
        dua_no = self.request.GET.get('dua')
        prefs = get_user_prefs(self.request)

        dua_bookmarks = prefs.bookmarks.get('dua', {}) if isinstance(prefs.bookmarks, dict) else {}
        last_dua_no = dua_bookmarks.get('last_dua', 1)
        okunan_id_listesi = dua_bookmarks.get('okunanlar', [])

        favorites = prefs.favorites if isinstance(prefs.favorites, dict) else {}
        favoriler = favorites.get('dua', [])

        # Satırları ve çevirilerini prefetch et
        satir_query = Satir.objects.prefetch_related('ceviriler')
        queryset = Dua.objects.prefetch_related(
            Prefetch('satirlar', queryset=satir_query),
            'ceviriler'
        )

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

        if dua_no:
            return queryset.filter(sira_no=dua_no)

        # Navigasyon mantığı: Eğer mevcut dua okunmuşsa, sıradaki okunmamışa git
        current_dua = queryset.filter(sira_no=last_dua_no).first()
        if current_dua and current_dua.id in okunan_id_listesi:
            # Tüm duaları al ve sıradaki okunmamışı bul
            all_duas = list(queryset.values_list('id', 'sira_no'))
            for dua_id, sira in all_duas:
                if dua_id not in okunan_id_listesi:
                    return queryset.filter(sira_no=sira)
            # Hepsi okunmuşsa son duayı göster
            return queryset.filter(sira_no=last_dua_no)

        return queryset.filter(sira_no=last_dua_no)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        lang_code = get_language()
        prefs = get_user_prefs(self.request)

        # Mevcut gösterilen dua
        current_dua = context['dualar'].first()
        current_dua_no = current_dua.sira_no if current_dua else 1

        # Toplam dua sayısı
        toplam_dua = Dua.objects.count()

        # Dua bookmarks
        bookmarks = prefs.bookmarks if isinstance(prefs.bookmarks, dict) else {}
        dua_data = bookmarks.get('dua', {})
        okunanlar = dua_data.get('okunanlar', []) if isinstance(dua_data, dict) else []

        favorites = prefs.favorites if isinstance(prefs.favorites, dict) else {}
        favoriler = favorites.get('dua', [])

        # İlerleme
        progress = round((len(okunanlar) / toplam_dua) * 100) if toplam_dua > 0 else 0

        # Navigasyon URL'leri
        next_url = None
        prev_url = None

        if current_dua_no < toplam_dua:
            next_url = f"?dua={current_dua_no + 1}"
        if current_dua_no > 1:
            prev_url = f"?dua={current_dua_no - 1}"

        # Dua başlığını mevcut dile göre al
        dua_baslik = current_dua.baslik if current_dua else ""
        if current_dua:
            dua_ceviri = current_dua.ceviriler.filter(dil_kodu=lang_code).first()
            if dua_ceviri:
                dua_baslik = dua_ceviri.ceviri

        # Dua listesi (dropdown için)
        dua_listesi = list(Dua.objects.values('sira_no', 'baslik'))

        # Sayfadaki dua ID'leri (toplu okuma için)
        dua_ids = list(context['dualar'].values_list('id', flat=True))

        context.update({
            'module_type': 'dua',
            'syf': 'dua',
            'current_item_id': current_dua.id if current_dua else None,
            'dua_no': current_dua_no,
            'dua_baslik': dua_baslik,
            'toplam_dua': toplam_dua,
            'okunanlar': okunanlar,
            'favoriler': favoriler,
            'progress': progress,
            'is_already_read': current_dua.id in okunanlar if current_dua else False,
            'view_mode': 'read' if self.request.GET.get('view_read') else ('favs' if self.request.GET.get('view_favs') else 'normal'),
            'next_url': next_url,
            'prev_url': prev_url,
            'dua_listesi': dua_listesi,
            'dua_ids': dua_ids,
            'current_font': prefs.font_families.get('dua', 'Amiri'),
            'current_size': prefs.font_sizes.get('dua', 32),
            'translation_list': [{'id': 'tr', 'name': _('Türkçe Meali')}],
            'current_translation': prefs.translations.get('dua', 'tr'),
            'aktif_dil': lang_code,
        })
        return context
