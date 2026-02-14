# apps/hadis/views/hadisview.py
from django.views.generic import ListView
from django.utils.translation import get_language, gettext_lazy as _ # Doğrudan fonksiyonları alalım
from django.utils import translation as django_trans # İsim çakışmasını önlemek için alias kullanalım
from django.db.models import Q
from apps.core.services.user_prefs import get_user_prefs
from ..models import Hadis, HadisSource, HadisContent
from apps.core.models import UserPreferences

class HadisView(ListView):
    model = Hadis
    template_name = 'hadis/ndx.html'
    context_object_name = 'hadisler'
    paginate_by = 10

    def get_queryset(self):
        lang_code = get_language()
        queryset = Hadis.objects.filter(is_active=True, contents__language__code=lang_code)

        # User Preferences'dan okunanları ve favorileri al
        prefs = get_user_prefs(self.request)

        bookmarks = prefs.bookmarks if isinstance(prefs.bookmarks, dict) else {}
        hadis_bookmark = bookmarks.get('hadis', {})
        if isinstance(hadis_bookmark, dict):
            okunanlar = hadis_bookmark.get('okunanlar', [])
        else:
            okunanlar = []

        favorites = prefs.favorites if isinstance(prefs.favorites, dict) else {}
        favoriler = favorites.get('hadis', [])
        if not isinstance(favoriler, list):
            favoriler = []

        # Filtre modları
        view_read = self.request.GET.get('view_read')
        view_favs = self.request.GET.get('view_favs')

        if view_read:
            # Sadece okunanları göster
            if okunanlar:
                queryset = queryset.filter(id__in=okunanlar)
            else:
                queryset = queryset.none()
        elif view_favs:
            # Sadece favorileri göster
            if favoriler:
                queryset = queryset.filter(id__in=favoriler)
            else:
                queryset = queryset.none()
        else:
            # Normal mod: okunanları listeden çıkar
            if okunanlar:
                queryset = queryset.exclude(id__in=okunanlar)

        # Arama Filtresi
        q = self.request.GET.get('q')
        tag = self.request.GET.get('tag')
        if q:
            queryset = queryset.filter(contents__content_text__icontains=q)

        if tag:
            # Etiket araması için de aynı parçalama mantığı
            tag_terms = [t.strip() for t in tag.split(',') if t.strip()]
            if tag_terms:
                tag_query = Q()
                for t in tag_terms:
                    tag_query |= Q(contents__tags__icontains=t)
                queryset = queryset.filter(tag_query)

        source_id = self.request.GET.get('source')
        tag = self.request.GET.get('tag')

        if source_id:
            queryset = queryset.filter(source_id=source_id)
        if tag:
            queryset = queryset.filter(contents__tags__icontains=tag)

        return queryset.order_by('id').distinct()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        lang_code = get_language()
        
        # Session context_processor tarafından yönetilir
        prefs = get_user_prefs(self.request)

        for hadis in context['hadisler']:
            # 1. Mevcut dil içeriği
            hadis.current_content = hadis.contents.filter(language__code=lang_code).first()
            
            # 2. Kaynak Adı (Garantili çekim)
            source_trans = hadis.source.translations.filter(language__code=lang_code).first()
            hadis.source_display_name = source_trans.display_name if source_trans else hadis.source.internal_name
            
            # 3. Etiketleri Listeye Çevir (Linkler için kritik)
            if hadis.current_content and hadis.current_content.tags:
                # Virgülleri temizle ve listeye at
                hadis.tag_list = [t.strip() for t in hadis.current_content.tags.split(',') if t.strip()]
            else:
                hadis.tag_list = []

        # İlerleme ve Kaynaklar
        total_hadiths = Hadis.objects.filter(is_active=True).count() or 1
        bookmarks = prefs.bookmarks if isinstance(prefs.bookmarks, dict) else {}
        hadis_bookmark = bookmarks.get('hadis', {})
        if not isinstance(hadis_bookmark, dict):
            hadis_bookmark = {}

        # Okunan hadis listesi
        okunanlar = hadis_bookmark.get('okunanlar', [])
        if not isinstance(okunanlar, list):
            okunanlar = []
        okunan_sayisi = len(okunanlar)
        progress = round((okunan_sayisi / total_hadiths) * 100)

        # Favori hadis listesi
        favorites = prefs.favorites if isinstance(prefs.favorites, dict) else {}
        favoriler = favorites.get('hadis', [])
        if not isinstance(favoriler, list):
            favoriler = []

        # Tüm etiketleri topla (sidebar için)
        all_tags = set()
        for content in HadisContent.objects.filter(language__code=lang_code):
            if content.tags:
                for tag in content.tags.split(','):
                    tag = tag.strip()
                    if tag:
                        all_tags.add(tag)
        tag_list = sorted(list(all_tags))[:15]  # İlk 15 tag

        sources_raw = HadisSource.objects.filter(is_active=True).prefetch_related('translations')
        sources = []
        for s in sources_raw:
            trans = s.translations.filter(language__code=lang_code).first()
            sources.append({
                'id': s.id,
                'adi': trans.display_name if trans else s.internal_name
            })

        translation_list = [
            {'id': 'varsayilan', 'name': _('Varsayılan Tercüme')},
        ]

        translations_pref = prefs.translations if isinstance(prefs.translations, dict) else {}
        current_translation = translations_pref.get('hadis', 'varsayilan')

        # Font ayarları
        font_sizes = prefs.font_sizes if isinstance(prefs.font_sizes, dict) else {}
        font_families = prefs.font_families if isinstance(prefs.font_families, dict) else {}

        # Sayfada gösterilen hadislerin ID listesi (toplu okuma için)
        hadis_ids = list(context['hadisler'].values_list('id', flat=True))

        context.update({
            'module_type': 'hadis',
            'sources': sources,
            'progress': progress,
            'toplam_hadis': total_hadiths,
            'okunan_sayisi': okunan_sayisi,
            'sayfa_no': okunan_sayisi,  # Sidebar için (okunan hadis sayısı)
            'tag_list': tag_list,
            'translation_list': translation_list,
            'current_translation': current_translation,
            'current_font': font_families.get('hadis', 'Amiri'),
            'current_size': font_sizes.get('hadis', 28),
            'current_item_id': okunan_sayisi,
            'syf': 'hadis',
            'okunanlar': okunanlar,  # Okunan hadis ID listesi
            'favoriler': favoriler,  # Favori hadis ID listesi
            'hadis_ids': hadis_ids,  # Sayfadaki hadis ID listesi (toplu okuma için)
            'view_mode': 'read' if self.request.GET.get('view_read') else ('favs' if self.request.GET.get('view_favs') else 'normal'),
        })
        return context