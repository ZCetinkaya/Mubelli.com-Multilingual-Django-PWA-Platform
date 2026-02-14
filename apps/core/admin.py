from django.utils.html import format_html
from .models import (
    UserPreferences, Language, DailyContent, 
    Country, City
)
# admin.py
from django.contrib import admin
from django.contrib import messages
from django.db.models import Q

# 1. Boş stored_cities olanları silme aksiyonu
@admin.action(description="🗑️ Boş şehirleri olanları sil")
def delete_empty_cities(modeladmin, request, queryset):
    empty = queryset.filter(
        Q(stored_cities={}) | 
        Q(stored_cities__isnull=True) |
        Q(stored_cities="")
    )
    count = empty.count()
    if count:
        empty.delete()
        modeladmin.message_user(request, f"{count} kayıt silindi.", messages.SUCCESS)
    else:
        modeladmin.message_user(request, "Boş şehir kaydı bulunamadı.", messages.WARNING)

# 2. Belirli ID'leri filtreleme için custom filter
class CityIdFilter(admin.SimpleListFilter):
    title = 'Şehir ID'
    parameter_name = 'city_id'
    
    def lookups(self, request, model_admin):
        # Filtreleme seçenekleri
        return [
            ('2571', 'ID: 2571 olanlar'),
            ('98', 'ID: 98 olanlar'),
            ('empty', 'Boş şehirleri olanlar'),
            ('not_empty', 'Şehirleri olanlar'),
        ]
    
    def queryset(self, request, queryset):
        if self.value() == '2571':
            return queryset.filter(stored_cities__has_key='2571')
        elif self.value() == '98':
            return queryset.filter(stored_cities__has_key='98')
        elif self.value() == 'empty':
            return queryset.filter(
                Q(stored_cities={}) | 
                Q(stored_cities__isnull=True) |
                Q(stored_cities="")
            )
        elif self.value() == 'not_empty':
            return queryset.exclude(
                Q(stored_cities={}) | 
                Q(stored_cities__isnull=True) |
                Q(stored_cities="")
            )
        return queryset


class CountryFilter(admin.SimpleListFilter):
    title = 'Ülkeye Göre (Şehirler üzerinden)'
    parameter_name = 'country_part'

    def lookups(self, request, model_admin):
        # 1. Normal ülkeleri getir ve yanlarına kullanıcı adedini ekle
        countries = Country.objects.filter(is_active=True).exclude(code='DE').order_by('name')
        
        choices = []
        for c in countries:
            # Bu ülkeye ait şehirleri kaydeden kullanıcı sayısını hesapla
            c_city_ids = City.objects.filter(country=c).values_list('id', flat=True)
            # JSON sorgusu her lookup için ağır gelebilir, bu yüzden basit bir Count yerine
            # sadece aktif ülkeleri gösteriyoruz. 
            choices.append((str(c.id), c.name))

        # 2. Almanya için senin istediğin manuel bölmeyi ekle
        choices.append(('DE_1', 'Almanya 1 (ID: 1-617)'))
        choices.append(('DE_2', 'Almanya 2 (ID: 618-1234)'))
        
        return choices

    def queryset(self, request, queryset):
        val = self.value()
        if not val:
            return queryset

        query = Q()
        
        # Almanya Bölüm 1
        if val == 'DE_1':
            city_ids = range(1, 618)
            for cid in city_ids:
                query |= Q(stored_cities__has_key=str(cid))
        
        # Almanya Bölüm 2
        elif val == 'DE_2':
            city_ids = range(618, 1235)
            for cid in city_ids:
                query |= Q(stored_cities__has_key=str(cid))
        
        # Diğer Ülkeler
        else:
            city_ids = City.objects.filter(country_id=val).values_list('id', flat=True)
            for cid in city_ids:
                query |= Q(stored_cities__has_key=str(cid))

        # distinct() kullanarak mükerrer kayıtları engelliyoruz
        return queryset.filter(query).distinct()


# admin.py içindeki UserPreferencesAdmin sınıfını güncelleyin
class UserPreferencesAdmin(admin.ModelAdmin):
    # Listede gösterilecek alanlar
    list_display = ('session_id_display', 'cities_info', 'last_active_display')
    
    # Filtreler
    list_filter = (CountryFilter, CityIdFilter, 'last_active')
    
    # Arama
    search_fields = ('session_id',)
    
    # Aksiyonlar
    actions = [delete_empty_cities]
    
    # Sıralama
    ordering = ('-last_active',)
    
    # Basit görüntüleme fonksiyonları (format_html kullanmadan)
    def session_id_display(self, obj):
        # Kısa session ID göster
        if len(obj.session_id) > 15:
            return f"{obj.session_id[:15]}..."
        return obj.session_id
    session_id_display.short_description = 'Session ID'
    
    def cities_info(self, obj):
        # Şehir bilgilerini City modelinden al
        if isinstance(obj.stored_cities, dict) and obj.stored_cities:
            city_info_list = []
            
            for city_id, city_data in obj.stored_cities.items():
                # city_data bir dict ise
                if isinstance(city_data, dict):
                    # Önce stored_cities içindeki name'i al (fallback olarak)
                    stored_name = city_data.get('name', '')
                    
                    try:
                        # City modelinden şehir bilgilerini al
                        # NOT: Burada city_id string, City modelinde integer primary key
                        city = City.objects.filter(id=int(city_id)).first()
                        
                        if city:
                            # Şehir bulundu, isim ve ülke bilgisini al
                            city_name = city.name
                            country_name = city.country.name if city.country else 'Bilinmeyen'
                            city_info_list.append(f"{city_name}({country_name})")
                        elif stored_name:
                            # City modelinde bulunamazsa stored_cities içindeki bilgiyi kullan
                            provider = city_data.get('provider', 'diyanet')
                            # Provider'dan ülke tahmini yap
                            country_map = {
                                'diyanet': 'Türkiye',
                                'netherlands': 'Hollanda',
                                'germany': 'Almanya',
                                'belgium': 'Belçika'
                            }
                            country = country_map.get(provider, provider.capitalize())
                            city_info_list.append(f"{stored_name}({country})")
                        else:
                            # Hiçbir bilgi yoksa ID'yi göster
                            city_info_list.append(f"ID:{city_id}")
                            
                    except (ValueError, TypeError):
                        # ID integer'a çevrilemezse
                        if stored_name:
                            city_info_list.append(f"{stored_name}")
                        else:
                            city_info_list.append(f"ID:{city_id}")
                    except Exception as e:
                        # Diğer hatalarda stored_name'i kullan
                        if stored_name:
                            city_info_list.append(f"{stored_name}")
                        else:
                            city_info_list.append(f"ID:{city_id}")
            
            if city_info_list:
                return ", ".join(city_info_list)
        
        return "Boş" if not obj.stored_cities else f"{len(obj.stored_cities)} şehir"

    cities_info.short_description = 'Şehirler'
    
    def last_active_display(self, obj):
        # Basit tarih formatı
        if obj.last_active:
            return obj.last_active.strftime('%d.%m.%Y %H:%M')
        return "-"
    last_active_display.short_description = 'Son Aktiflik'

# Kayıt
admin.site.register(UserPreferences, UserPreferencesAdmin)

@admin.register(Language)
class LanguageAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'native_name', 'direction', 'is_active', 'qurancomcode']
    list_filter = ['is_active', 'direction']
    search_fields = ['name', 'code', 'native_name']
    list_editable = ['is_active']
    
    fieldsets = (
        ('Temel Bilgiler', {
            'fields': ('name', 'native_name', 'code', 'direction', 'is_active')
        }),
        ('Entegrasyon Kodları', {
            'fields': ('qurancomcode',),
            'classes': ('collapse',)
        }),
    )


@admin.register(DailyContent)
class DailyContentAdmin(admin.ModelAdmin):
    list_display = ['date', 'ayet_link', 'hadis_link', 'cevsen_link']
    list_filter = ['date']
    search_fields = ['date', 'ayet__sure__id', 'ayet__ayet_no', 'hadis__metin']
    date_hierarchy = 'date'
    raw_id_fields = ['ayet', 'hadis', 'cevsen_satir']
    
    fieldsets = (
        ('Tarih', {
            'fields': ('date',)
        }),
        ('İçerikler', {
            'fields': ('ayet', 'hadis', 'cevsen_satir')
        }),
    )
    
    def ayet_link(self, obj):
        if obj.ayet:
            sure_no = obj.ayet.sure_id  # Sure modeline ForeignKey olduğu için
            ayet_no = obj.ayet.ayet_no
            ayet_text = f"Ayet {sure_no}:{ayet_no}"
            
            return format_html(
                '<a href="/admin/kuran/ayet/{}/change/">{}</a>',
                obj.ayet.id,
                ayet_text
            )
        return "-"
    ayet_link.short_description = 'Ayet'
    ayet_link.admin_order_field = 'ayet__sure__id'
    
    def hadis_link(self, obj):
        if obj.hadis:
            hadis_text = str(obj.hadis)
            # Metin çok uzunsa kısalt
            if len(hadis_text) > 50:
                hadis_text = hadis_text[:50] + '...'
            
            return format_html(
                '<a href="/admin/hadis/hadis/{}/change/">{}</a>',
                obj.hadis.id,
                hadis_text
            )
        return "-"
    hadis_link.short_description = 'Hadis'
    
    def cevsen_link(self, obj):
        if obj.cevsen_satir:
            cevsen_text = str(obj.cevsen_satir)
            # Eğer Satir modelinde 'sira' alanı varsa kullan
            if hasattr(obj.cevsen_satir, 'sira'):
                cevsen_text = f"Cevşen {obj.cevsen_satir.sira}. Satır"
            
            return format_html(
                '<a href="/admin/cevsen/satir/{}/change/">{}</a>',
                obj.cevsen_satir.id,
                cevsen_text
            )
        return "-"
    cevsen_link.short_description = 'Cevşen'
    
    # Arama için ek yöntemler
    def get_search_results(self, request, queryset, search_term):
        queryset, use_distinct = super().get_search_results(request, queryset, search_term)
        
        # Ayet numarasına göre de arama yap
        try:
            # Sure:ayet formatında arama (örn: "2:255")
            if ':' in search_term:
                sure_no, ayet_no = search_term.split(':')
                queryset |= self.model.objects.filter(
                    ayet__sure_id=sure_no.strip(),
                    ayet__ayet_no=ayet_no.strip()
                )
        except (ValueError, AttributeError):
            pass
        
        return queryset, use_distinct


@admin.register(Country)
class CountryAdmin(admin.ModelAdmin):
    list_display = ['name', 'name_en', 'code', 'diyanet_id', 'is_active', 'city_count']
    list_filter = ['is_active']
    search_fields = ['name', 'name_en', 'code']
    list_editable = ['is_active']
    
    fieldsets = (
        ('Temel Bilgiler', {
            'fields': ('name', 'name_en', 'code', 'is_active')
        }),
        ('Diyanet Entegrasyonu', {
            'fields': ('diyanet_id',),
            'classes': ('collapse',)
        }),
    )
    
    def city_count(self, obj):
        return obj.cities.count()
    city_count.short_description = 'Şehir Sayısı'


@admin.register(City)
class CityAdmin(admin.ModelAdmin):
    list_display = ['name', 'country', 'diyanet_id', 'is_active', 'coordinates']
    list_filter = ['country', 'is_active']
    search_fields = ['name', 'name_en', 'diyanet_id']
    list_editable = ['is_active']
    autocomplete_fields = ['country']
    
    fieldsets = (
        ('Temel Bilgiler', {
            'fields': ('country', 'name', 'name_en', 'is_active')
        }),
        ('Konum Bilgisi', {
            'fields': ('latitude', 'longitude'),
            'classes': ('collapse',)
        }),
        ('Diyanet Entegrasyonu', {
            'fields': ('diyanet_id',),
            'classes': ('collapse',)
        }),
    )
    
    def coordinates(self, obj):
        if obj.latitude and obj.longitude:
            return f"{obj.latitude}, {obj.longitude}"
        return "Belirtilmemiş"
    coordinates.short_description = 'Koordinatlar'