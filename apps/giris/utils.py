from math import radians, cos, sin, asin, sqrt
from datetime import date
from apps.core.models.city import City
from .models import PrayerTime
from apps.giris.apis.diyanet import DiyanetAPI
from apps.giris.apis.aladhan import AladhanAPI

def find_nearest_city(user_lat, user_lng):
    cities = City.objects.filter(is_active=True, latitude__isnull=False)
    if not cities.exists():
        return None
        
    def calculate_dist(city):
        R = 6371
        dlat = radians(float(city.latitude) - user_lat)
        dlng = radians(float(city.longitude) - user_lng)
        a = sin(dlat/2)**2 + cos(radians(user_lat)) * cos(radians(float(city.latitude))) * sin(dlng/2)**2
        return R * 2 * asin(sqrt(a))

    return min(cities, key=calculate_dist, default=None)

def get_prayer_data(city_obj, provider='diyanet'):
    """View içindeki karmaşayı buraya topluyoruz"""
    if not city_obj:
        return None

    today = date.today()

    # 1. VT Kontrolü - bugün veya en yakın gelecek tarih
    times = PrayerTime.objects.filter(
        city=city_obj,
        date__gte=today,
        source=provider
    ).order_by('date').first()

    if times:
        return times

    # 2. VT'de yoksa API/Scraping
    if provider == 'diyanet':
        result = DiyanetAPI.scrape_weekly_prayer_times(city_obj.diyanet_id, city_obj.slug)
    else:
        result = AladhanAPI.get_monthly_prayer_times(city_obj.latitude, city_obj.longitude)

    # 3. Kayıt İşlemi
    if result and result.get('success'):
        for item in result.get('prayer_times', []):
            PrayerTime.objects.update_or_create(
                city=city_obj,
                date=item['date'],
                source=provider,
                defaults={
                    'hdate': item.get('hdate', ''),
                    'fajr': item['fajr'], 'sunrise': item['sunrise'],
                    'dhuhr': item['dhuhr'], 'asr': item['asr'],
                    'maghrib': item['maghrib'], 'isha': item['isha']
                }
            )
        # Bugün veya en yakın gelecek tarihi döndür
        return PrayerTime.objects.filter(
            city=city_obj,
            date__gte=today,
            source=provider
        ).order_by('date').first()

    return None