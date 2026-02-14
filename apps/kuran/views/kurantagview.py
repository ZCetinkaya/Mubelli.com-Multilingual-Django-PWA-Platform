from django.views.generic import ListView
from django.db.models import Count, Q
from ..models.kuran import Ayet, AyetMeal, SureCeviri
from ..models.tag import Tag, TagDil, AyetTag
from apps.core.models import Language, UserPreferences
from apps.core.services.user_prefs import get_user_prefs
from django.db.models import Prefetch
from django.http import Http404
import random


class KuranTagView(ListView):
    model = Ayet
    template_name = "kuran/tag.html"
    context_object_name = "ayetler"
    paginate_by = 10

    def get_queryset(self):
        self.query = self.request.GET.get('q', '')
        self.search_mode = self.request.GET.get('mode', 'lang')
        self.view_favs = self.request.GET.get('view_favs')
        tag_slug = self.kwargs.get('tag')
        lang_code = self.request.LANGUAGE_CODE

        # UserPreferences
        self.pref = get_user_prefs(self.request)

        # Favoriler listesi
        favorites = self.pref.favorites if isinstance(self.pref.favorites, dict) else {}
        self.kuran_favorites = favorites.get('kuran', [])
        if not isinstance(self.kuran_favorites, list):
            self.kuran_favorites = []

        # Temel Queryset (Optimized)
        queryset = Ayet.objects.select_related('sure')
        self.current_tag = None

        # Favoriler modu
        if self.view_favs:
            if self.kuran_favorites:
                queryset = queryset.filter(id__in=self.kuran_favorites)
            else:
                return queryset.none()
        elif self.query:
            # ARAMA MODU
            if self.search_mode == 'original':
                queryset = queryset.filter(arapca_diyanet__icontains=self.query)
            else:
                queryset = queryset.filter(mealler__meal__icontains=self.query, mealler__dil__code=lang_code)
        elif tag_slug:
            # ETİKET MODU
            try:
                self.current_tag = Tag.objects.get(slug=tag_slug)
                queryset = queryset.filter(tags__tag=self.current_tag)
            except Tag.DoesNotExist:
                raise Http404("Kategori bulunamadı.")

        # Meal Tercihi ve Prefetch
        translations = self.pref.translations if isinstance(self.pref.translations, dict) else {}
        selected_meal = translations.get('kuran')

        meal_q = Q(dil__code=lang_code)
        if selected_meal and selected_meal != 'none':
            meal_q &= Q(cevirmen=selected_meal)

        return queryset.prefetch_related(
            Prefetch('mealler', queryset=AyetMeal.objects.filter(meal_q), to_attr='aktif_meal'),
            'tags__tag'
        ).distinct()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        lang_code = self.request.LANGUAGE_CODE

        # Sure çevirileri
        sure_cevirileri = {
            sc.sure_id: sc.cevirisi
            for sc in SureCeviri.objects.filter(dil__code=lang_code)
        }

        # Ayetlere sure çevirisi ekle
        ayetler = context.get('ayetler', [])
        for ayet in ayetler:
            ayet.sure_adi_ceviri = sure_cevirileri.get(ayet.sure_id, ayet.sure.arapca_adi)

        # Arama parametrelerini context'e ekle
        context["search_query"] = self.query
        context["search_mode"] = self.search_mode

        # View mode
        if self.view_favs:
            context["view_mode"] = 'favs'
            context["tag_baslik"] = None
        elif self.current_tag:
            context["view_mode"] = 'tag'
            tag_dil = TagDil.objects.filter(tag=self.current_tag, dil__code=lang_code).first()
            context["tag_baslik"] = tag_dil.baslik if tag_dil else self.current_tag.slug
        elif self.query:
            context["view_mode"] = 'search'
            context["tag_baslik"] = self.query
        else:
            context["view_mode"] = 'normal'
            context["tag_baslik"] = None

        # Sidebar için gerekli veriler
        font_sizes = self.pref.font_sizes if isinstance(self.pref.font_sizes, dict) else {}
        font_families = self.pref.font_families if isinstance(self.pref.font_families, dict) else {}
        translations = self.pref.translations if isinstance(self.pref.translations, dict) else {}

        context["current_size"] = font_sizes.get('kuran', '32')
        context["current_font"] = font_families.get('kuran', 'Amiri')
        context["current_translation"] = translations.get('kuran', 'none')

        # Meal Listesi (Sidebar'daki select box için)
        qs_meals = AyetMeal.objects.filter(dil__code=lang_code).values_list('cevirmen', flat=True).distinct().order_by('cevirmen')
        context["translation_list"] = [{'name': m, 'id': m} for m in qs_meals]

        # Favoriler
        context["favoriler"] = self.kuran_favorites

        # Tag verileri
        tags_data = self.get_tags_data(lang_code)
        context["tag_list"] = tags_data['random_20']
        context["all_tags"] = tags_data['all_tags']

        # Benzer Temalar: Bu etiketin geçtiği ayetlerde en çok geçen diğer etiketler
        if self.current_tag:
            benzer_etiketler = Tag.objects.filter(
                ayettag__ayet__tags__tag=self.current_tag
            ).exclude(id=self.current_tag.id).annotate(
                count=Count('id')
            ).order_by('-count')[:8]
            context["benzer_temalar"] = benzer_etiketler
        else:
            context["benzer_temalar"] = []

        context["syf"] = 'tag'
        context["module_type"] = 'kuran'
        context["aktif_dil"] = lang_code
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