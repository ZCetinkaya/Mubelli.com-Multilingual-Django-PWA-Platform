from django.urls import path
from .views import DuaView

app_name = 'dua'

urlpatterns = [
    path('', DuaView.as_view(), name='ndx'),
]
