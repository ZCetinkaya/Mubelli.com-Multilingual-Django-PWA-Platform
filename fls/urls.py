"""
URL configuration for fls project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path("admin/", admin.site.urls),
    path('i18n/', include('django.conf.urls.i18n')),
    path('', include('pwa.urls')),  # PWA manifest.json ve serviceworker.js
    path('', include('apps.giris.urls', namespace='giris')),
    path('P/', include('apps.core.urls', namespace='ayarlar')),
    path('S/', include('apps.slide.urls', namespace='slide')),
    path('K/', include('apps.kuran.urls', namespace='kuran')),
    path('H/', include('apps.hadis.urls', namespace='hadis')),
    path('C/', include('apps.cevsen.urls', namespace='cevsen')),
    path('D/', include('apps.dua.urls', namespace='dua')),
    path('F/', include('apps.feedback.urls', namespace='feedback')),
]

# Serve media files in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)