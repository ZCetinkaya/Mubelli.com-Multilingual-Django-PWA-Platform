from django.urls import path
from .views import HomeView, clear_preferences_view, clear_read_history_view, refresh_weekly_prayers_view

app_name = 'giris'

urlpatterns = [
    path('', HomeView.as_view(), name='ndx'),
    path('clear-preferences/', clear_preferences_view, name='clear_preferences'),
    path('api/clear-read-history/', clear_read_history_view, name='clear_read_history'),
    path('api/refresh-weekly/', refresh_weekly_prayers_view, name='refresh_weekly'),
]
