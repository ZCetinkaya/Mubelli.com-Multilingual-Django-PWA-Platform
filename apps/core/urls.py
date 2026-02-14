from django.urls import path
from apps.core.views.ayarlar import Ayarlar
from apps.core.views.updatepreferences import UpdatePreferenceView
from .views.ezan_settings import update_ezan_settings

app_name = 'ayarlar'

urlpatterns = [
    path('', Ayarlar.as_view(), name='ndx'),
    path('update-ezan-settings/', update_ezan_settings, name='ezanupdate'),
    path('update-pref/', UpdatePreferenceView.as_view(), name='update_pref'),
]
