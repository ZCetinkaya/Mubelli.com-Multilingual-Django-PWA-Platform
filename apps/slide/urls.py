from django.urls import path
from .views import Slide, FullscreenView

app_name = 'slide'

urlpatterns = [
    path('', Slide.as_view(), name='ndx'),
    path('live/', FullscreenView.as_view(), name='fullscreen'), # Yeni ekledik
]