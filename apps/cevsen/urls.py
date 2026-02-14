from django.urls import path
from .views import CevsenView

app_name = 'cevsen'

urlpatterns = [
    path('', CevsenView.as_view(), name='ndx'),
]
