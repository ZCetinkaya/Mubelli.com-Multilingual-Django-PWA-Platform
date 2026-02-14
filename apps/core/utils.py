import random
from datetime import date
from apps.core.models.gunluk import DailyContent
from apps.kuran.models import Ayet
from apps.hadis.models import Hadis
from apps.cevsen.models import Satir

def get_or_create_daily_content():
    today = date.today()
    obj, created = DailyContent.objects.get_or_create(date=today)
    
    if created:
        # Sadece is_featured=True olan ID listelerini al
        ayet_pool = list(Ayet.objects.filter(is_featured=True).values_list('id', flat=True))
        hadis_pool = list(Hadis.objects.filter(is_featured=True).values_list('id', flat=True))
        # Cevşen için henüz is_featured yoksa hepsinden seçebilir veya ona da ekleyebilirsin
        satir_pool = list(Satir.objects.exclude(sira_no=100).values_list('id', flat=True))

        
        if ayet_pool: obj.ayet_id = random.choice(ayet_pool)
        if hadis_pool: obj.hadis_id = random.choice(hadis_pool)
        if satir_pool: obj.cevsen_satir_id = random.choice(satir_pool)
        obj.save()
    
    return obj