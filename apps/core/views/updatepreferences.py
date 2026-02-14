from django.views import View
from django.http import JsonResponse
from apps.core.services.user_prefs import get_or_create_user_prefs

class UpdatePreferenceView(View):
    def post(self, request):
        field = request.POST.get('field')
        key = request.POST.get('key')     # ör: 'kuran'
        value = request.POST.get('value') # ör: '28' (font) veya '145' (ayet_id)

        prefs = get_or_create_user_prefs(request)
        
        target_dict = getattr(prefs, field, {})
        if not isinstance(target_dict, dict): target_dict = {}

        # FAVORİLER İÇİN TOGGLE (VARSA SİL, YOKSA EKLE) MANTIĞI
        if field == 'favorites':
            current_list = target_dict.get(key, [])
            if not isinstance(current_list, list): current_list = []
            
            val_int = int(value)
            if val_int in current_list:
                current_list.remove(val_int)
            else:
                if len(current_list) < 20: # Limit kontrolü
                    current_list.append(val_int)
            
            target_dict[key] = current_list
            setattr(prefs, field, target_dict)
            prefs.save()
        
        # DİĞER ALANLAR (FONT SIZES, FONT FAMILIES)
        else:
            prefs.update_pref(field, key, value)

        return JsonResponse({'status': 'ok'})