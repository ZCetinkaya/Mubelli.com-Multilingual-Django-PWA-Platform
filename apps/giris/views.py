from django.http import JsonResponse
from django.views.generic import TemplateView
from apps.core.models.city import City
from apps.core.models.country import Country
from apps.core.models.userpreferences import UserPreferences
from apps.core.utils import get_or_create_daily_content
from .models import PrayerTime
from .utils import find_nearest_city, get_prayer_data 
from apps.slide.models import SliderTheme
from django.db.models import Count
from django.utils.translation import get_language
from django.urls import reverse
from django.utils.http import urlencode
from apps.kuran.models import Ayet
from apps.hadis.models import HadisContent
from apps.core.models.languages import Language
from apps.core.services.user_prefs import get_user_prefs, get_or_create_user_prefs

class HomeView(TemplateView):
    template_name = "giris/ndx.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['temas'] = SliderTheme.objects.filter(is_active=True).annotate(resim_sayisi=Count('images'))

        lang_code = get_language() # Aktif dili otomatik al
        daily = get_or_create_daily_content()        

        display_data = {
            'ayet': None,
            'hadis': None,
            'cevsen': None
        }

        # Parametreleri al
        country_id = self.request.GET.get('country_id')
        city_id = self.request.GET.get('city_id')
        lat = self.request.GET.get('lat')
        lng = self.request.GET.get('lng')
        provider = self.request.GET.get('provider', 'diyanet')

        # Şehir seçilmişse yazma modunda aç, değilse sadece oku
        has_city_action = bool(lat and lng) or bool(city_id and city_id.isdigit())
        if has_city_action:
            prefs = get_or_create_user_prefs(self.request)
        else:
            prefs = get_user_prefs(self.request)

        selected_city = None
        selected_country = None

        # AYET
        if daily.ayet:
            # Meal çek
            meal = daily.ayet.mealler.filter(dil__code=lang_code).first() or \
                daily.ayet.mealler.filter(dil__code='tr').first() # Fallback
        
            if meal:
                sure_adi_obj = daily.ayet.sure.ceviriler.filter(dil__code=lang_code).first()
                sure_adi = sure_adi_obj.cevirisi if sure_adi_obj else daily.ayet.sure.arapca_adi
                
                # Etiketleri (Başlık ve Slug) birlikte alıyoruz
                ayet_tags = []
                for ayet_tag_rel in daily.ayet.tags.all():
                    tag_obj = ayet_tag_rel.tag
                    ayet_tags.append({
                        'baslik': tag_obj.get_baslik(lang_code),
                        'slug': tag_obj.slug
                    })

                display_data['ayet'] = {
                    'metin': meal.meal,
                    'kaynak': f"{sure_adi} {daily.ayet.ayet_no}",
                    'tags': ayet_tags  # Artık içinde slug da var
                }

        # HADİS
        if daily.hadis:
            h_cont = daily.hadis.get_content_by_lang(lang_code) or daily.hadis.get_content_by_lang('tr')
            if h_cont:
                display_data['hadis'] = {
                    'metin': h_cont.content_text,
                    'kaynak': h_cont.narrator or daily.hadis.source.internal_name,
                    'tags': h_cont.tag_list[:3]
                }

        # CEVŞEN
        if daily.cevsen_satir and daily.cevsen_satir.sira_no != 100:
            c_cont = daily.cevsen_satir.ceviriler.filter(dil_kodu=lang_code).first() or \
                    daily.cevsen_satir.ceviriler.filter(dil_kodu='tr').first()
            
            if c_cont:
                display_data['cevsen'] = {
                    'metin': c_cont.metin,
                    'kaynak': daily.cevsen_satir.bab.sira_no
                }

        context['daily'] = display_data

        # --- ŞEHİR SEÇİM SENARYOLARI ---

        # Senaryo 1: Konum ile arama (lat/lng)
        if lat and lng:
            try:
                nearest = find_nearest_city(float(lat), float(lng))
                if nearest:
                    selected_city = nearest
                    selected_country = nearest.country
                    prefs.update_pref('stored_cities', nearest.id, {
                        'name': nearest.name,
                        'provider': provider
                    })
            except (ValueError, TypeError):
                pass

        # Senaryo 2: Kullanıcı bir şehre tıkladı
        elif city_id and city_id.isdigit():
            selected_city = City.objects.filter(id=city_id).first()
            if selected_city:
                # EĞER kullanıcı hem şehir gönderip hem de o şehre ait olmayan bir ülkeye tıkladıysa
                # (Yani URL'de eski şehir kalmış ama yeni ülke seçilmişse)
                if country_id and str(selected_city.country.id) != str(country_id):
                    selected_city = None  # Şehri iptal et, sadece ülkeye odaklan
                    selected_country = Country.objects.filter(id=country_id).first()
                else:
                    selected_country = selected_city.country
                    prefs.update_pref('stored_cities', selected_city.id, {
                        'name': selected_city.name,
                        'provider': provider
                    })

        # Senaryo 3: Sadece Ülke seçilmişse (City_id yok veya iptal edildi)
        elif country_id and country_id.isdigit():
            selected_country = Country.objects.filter(id=country_id).first()
            selected_city = None  # Şehir seçimi zorunlu kalsın

        # Senaryo 4: URL bomboş, hafızadan getir
        else:
            city_data = prefs.get_last_city_data()
            if city_data:
                selected_city = City.objects.filter(id=city_data['id']).first()
                if selected_city:
                    selected_country = selected_city.country

        # --- CONTEXT DOLDURMA ---
        if selected_city:
            today_prayer = get_prayer_data(selected_city, provider)
            context['prayer_times'] = today_prayer
            context['cities'] = City.objects.filter(country=selected_city.country).order_by('name')

            # Haftalık namaz vakitleri (7 gün)
            if today_prayer:
                from datetime import timedelta
                from django.utils import timezone
                from django.utils.formats import date_format
                today = timezone.now().date()
                weekly_times = PrayerTime.objects.filter(
                    city=selected_city,
                    source=provider,
                    date__gte=today,
                    date__lte=today + timedelta(days=6)
                ).order_by('date')

                context['weekly_prayer_times'] = [
                    {
                        'date': pt.date.strftime('%d.%m'),
                        'day_name': date_format(pt.date, 'l'),  # Lokalize gün adı
                        'hdate': pt.hdate,
                        'fajr': pt.fajr,
                        'sunrise': pt.sunrise,
                        'dhuhr': pt.dhuhr,
                        'asr': pt.asr,
                        'maghrib': pt.maghrib,
                        'isha': pt.isha,
                        'is_today': pt.date == today
                    }
                    for pt in weekly_times
                ]
        else:
            context['prayer_times'] = None
            context['weekly_prayer_times'] = []
            if selected_country:
                context['cities'] = City.objects.filter(country=selected_country).order_by('name')
            else:
                context['cities'] = []

        context['selected_city'] = selected_city
        context['selected_country'] = selected_country
        context['countries'] = Country.objects.all()
        context['selected_provider'] = provider
        context['user_bookmarks'] = self.get_bookmarks_data(prefs)
        context['user_favorites'] = self.get_favorites_data(prefs)        

        return context
    
    def get_bookmarks_data(self, prefs):
        bookmarks = prefs.bookmarks or {}
        lang_code = get_language()

        # 1. Hadis Okuma Adedi (bookmarks -> hadis -> okunanlar listesi)
        hadis_data = bookmarks.get('hadis', {})
        # Eğer hadis_data bir sözlükse 'okunanlar'ı al, değilse boş liste
        okunanlar_listesi = hadis_data.get('okunanlar', []) if isinstance(hadis_data, dict) else []
        okunan_hadis_adet = len(okunanlar_listesi)

        # 2. Toplam Hadis Sayısı (Sorgu düzeltildi)
        # .count() ekleyerek sayısal değer alıyoruz
        toplam_hadis = HadisContent.objects.filter(
            language__code=lang_code # Daha kısa ve güvenli ilişki sorgusu
        ).count()

        # 3. Veri Seti
        data = {
            'kuran': bookmarks.get('kuran', {}).get('last_page', '--') if isinstance(bookmarks.get('kuran'), dict) else '--',
            'hadis': f"{okunan_hadis_adet} / {toplam_hadis}",
            'cevsen': bookmarks.get('cevsen', {}).get('last_bab', '--') if isinstance(bookmarks.get('cevsen'), dict) else '--',
        }
        return data
    
    def get_favorites_data(self, prefs):
        favs = prefs.favorites or {}
        results = []

        # 1. KURAN: Ayet ID -> Sayfa No -> URL (?sayfa=X)
        # views.py içindeki ilgili kısım
        kuran_ids = favs.get('kuran', [])
        if kuran_ids:
            # Aktif dili al
            lang_code = get_language() 
            
            # select_related('sure') performans için iyi, 
            # ancak çevirileri de tek seferde çekmek için prefetch_related ekleyelim
            ayeler = Ayet.objects.filter(id__in=kuran_ids).select_related('sure').prefetch_related('sure__ceviriler')
            
            for ayet in ayeler:
                # 1. Aktif dildeki çeviriyi bulmaya çalış
                sure_adi_obj = ayet.sure.ceviriler.filter(dil__code=lang_code).first()
                
                # 2. Eğer o dilde yoksa Türkçe (tr) dene, o da yoksa Arapça orijinal adını kullan
                if sure_adi_obj:
                    sure_adi = sure_adi_obj.cevirisi
                else:
                    tr_fallback = ayet.sure.ceviriler.filter(dil__code='tr').first()
                    sure_adi = tr_fallback.cevirisi if tr_fallback else ayet.sure.arapca_adi

                base_url = reverse('kuran:ndx')
                params = urlencode({'sayfa': ayet.sayfa})
                
                results.append({
                    'label': f"{sure_adi} {ayet.ayet_no}", # Artık düzgün metin gelecek
                    'color': 'emerald',
                    'url': f"{base_url}?{params}"
                })

        # 2. HADİS: Tag tabanlı arama (?q=tagler&source=)
        hadis_ids = favs.get('hadis', [])
        if hadis_ids:
            # Hadislerin taglerini/başlıklarını çekelim
            hadisler = HadisContent.objects.filter(hadis_id__in=hadis_ids, language_id=Language.objects.get(code=get_language()).id)
            for h in hadisler:
                base_url = reverse('hadis:ndx') # Hadis arama/liste sayfası
                # Tagleri virgülle birleştirip arama parametresi yapıyoruz
                q_param = h.tags if h.tags else f"Hadis {h.id}"
                params = urlencode({'tag': q_param, 'source': ''})
                results.append({
                    'label': f"Hadis #{h.id}",
                    'color': 'red',
                    'url': f"{base_url}?{params}"
                })

        # 3. CEVŞEN: Doğrudan Bab'a (?bab=X)
        cevsen_ids = favs.get('cevsen', [])
        if cevsen_ids:
            for bab_no in cevsen_ids:
                base_url = reverse('cevsen:ndx')
                params = urlencode({'bab': bab_no})
                results.append({
                    'label': f"Cevşen {bab_no}. Bab",
                    'color': 'blue',
                    'url': f"{base_url}?{params}"
                })

        return results
    
def clear_preferences_view(request):
    pref = get_or_create_user_prefs(request)
    pref.clear_cities()
    return JsonResponse({'status': 'ok'})


def clear_read_history_view(request):
    """Belirli bir modülün okuma geçmişini sıfırlar"""
    import json

    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'POST required'}, status=405)

    try:
        data = json.loads(request.body)
        module = data.get('module')

        if module not in ['kuran', 'hadis', 'cevsen']:
            return JsonResponse({'success': False, 'message': 'Invalid module'}, status=400)

        pref = get_or_create_user_prefs(request)

        # Bookmarks içindeki okunanları sıfırla
        bookmarks = pref.bookmarks if isinstance(pref.bookmarks, dict) else {}
        module_data = bookmarks.get(module, {})

        if isinstance(module_data, dict):
            module_data['okunanlar'] = []
            if module == 'kuran':
                module_data['last_page'] = 1
            elif module == 'cevsen':
                module_data['last_bab'] = 1
        else:
            module_data = {'okunanlar': []}

        bookmarks[module] = module_data
        pref.bookmarks = bookmarks
        pref.save()

        return JsonResponse({'success': True})

    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'message': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)}, status=500)


def refresh_weekly_prayers_view(request):
    """Haftalık namaz vakitlerini API'den günceller"""
    import json
    from datetime import timedelta
    from django.utils import timezone
    from apps.giris.apis.diyanet import DiyanetAPI
    from apps.giris.apis.aladhan import AladhanAPI

    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'POST required'}, status=405)

    try:
        data = json.loads(request.body)
        city_id = data.get('city_id')
        provider = data.get('provider', 'diyanet')

        if not city_id:
            return JsonResponse({'success': False, 'message': 'Şehir seçilmedi'}, status=400)

        city = City.objects.filter(id=city_id).first()
        if not city:
            return JsonResponse({'success': False, 'message': 'Şehir bulunamadı'}, status=404)

        # API'den verileri çek
        if provider == 'diyanet':
            result = DiyanetAPI.scrape_weekly_prayer_times(city.diyanet_id, city.slug)
        else:
            result = AladhanAPI.get_monthly_prayer_times(city.latitude, city.longitude)

        if not result or not result.get('success'):
            return JsonResponse({'success': False, 'message': 'API\'den veri alınamadı'}, status=500)

        # Veritabanına kaydet
        saved_count = 0
        for item in result.get('prayer_times', []):
            obj, created = PrayerTime.objects.update_or_create(
                city=city,
                date=item['date'],
                source=provider,
                defaults={
                    'hdate': item.get('hdate', ''),
                    'fajr': item['fajr'],
                    'sunrise': item['sunrise'],
                    'dhuhr': item['dhuhr'],
                    'asr': item['asr'],
                    'maghrib': item['maghrib'],
                    'isha': item['isha']
                }
            )
            saved_count += 1

        return JsonResponse({
            'success': True,
            'message': f'{saved_count} günlük veri güncellendi',
            'count': saved_count
        })

    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'message': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)}, status=500)