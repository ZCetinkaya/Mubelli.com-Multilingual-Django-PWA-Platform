from django.urls import path
from .views.kuranview import KuranView
from .views.kurantagview import KuranTagView

app_name = 'kuran'

urlpatterns = [
    path('', KuranView.as_view(), name='ndx'),
    path('T/<slug:tag>/', KuranTagView.as_view(), name='tag')
]
