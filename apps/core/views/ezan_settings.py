import json
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from apps.core.services.user_prefs import get_or_create_user_prefs

@csrf_exempt
def update_ezan_settings(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        prayer_id = data.get('prayer_id')
        key = data.get('key')   # Örn: 'at_time_enabled' veya 'before_sound'
        value = data.get('value')

        prefs = get_or_create_user_prefs(request)
        current_settings = dict(prefs.notification_settings)

        # Gelen anahtar (key) alt ayarları içeriyor mu kontrol et
        # key formatı: 'at_time_enabled' -> [at, time, enabled]
        parts = key.split('_')
        
        category = f"{parts[0]}_{parts[1]}" # 'at_time' veya 'before_time'
        sub_field = parts[2]                # 'enabled', 'sound' veya 'offset'

        # Eğer o vakit JSON içinde hiç yoksa varsayılanı koy
        if prayer_id not in current_settings:
            current_settings[prayer_id] = {
                "at_time": {"enabled": True, "sound": "ezan3.mp3"},
                "before_time": {"enabled": False, "sound": "ezan1.mp3", "offset": "-15"}
            }

        # Sadece ilgili alt alanı güncelle
        current_settings[prayer_id][category][sub_field] = value
        
        prefs.notification_settings = current_settings
        prefs.save()
        
        return JsonResponse({'status': 'ok'})