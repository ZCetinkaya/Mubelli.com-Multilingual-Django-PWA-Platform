from django.shortcuts import render
from django.views.generic import TemplateView
from apps.core.services.user_prefs import get_user_prefs


class Ayarlar(TemplateView):
    template_name = "core/ndx.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Kullanıcı ayarlarını çek
        prefs = get_user_prefs(self.request)
        saved_settings = prefs.notification_settings # Bu bir JSON/Dict

        prayer_list = [
            {'id': 'fajr', 'name': 'İmsak'},
            {'id': 'sunrise', 'name': 'Güneş'},
            {'id': 'dhuhr', 'name': 'Öğle'},
            {'id': 'asr', 'name': 'İkindi'},
            {'id': 'maghrib', 'name': 'Akşam'},
            {'id': 'isha', 'name': 'Yatsı'},
        ]

        # Her vakte kendi ayarını içine gömüyoruz
        for prayer in prayer_list:
            prayer['current'] = saved_settings.get(prayer['id'], {
                "at_time": {"enabled": True, "sound": "ezan3.mp3"},
                "before_time": {"enabled": False, "sound": "ezan1.mp3", "offset": "-15"}
            })

        context["prayer_list"] = prayer_list
        context["syf"] = "ayarlar"
        return context