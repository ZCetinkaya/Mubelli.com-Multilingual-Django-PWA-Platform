from django.urls import path
from .views.hadisview import HadisView

app_name = 'hadis'

urlpatterns = [
    path('', HadisView.as_view(), name='ndx'),
]
