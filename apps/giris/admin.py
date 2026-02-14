from django.contrib import admin
from django.utils import timezone
from datetime import date
from .models import PrayerTime

@admin.register(PrayerTime)
class PrayerTimeAdmin(admin.ModelAdmin):
    # Liste görünümü
    list_display = ['city', 'date', 'fajr', 'dhuhr', 'asr', 'maghrib', 'isha', 'source']
    list_filter = ['city', 'source', 'date']
    search_fields = ['city__name', 'date', 'hdate']
    ordering = ['-date', 'city__name']
    
    # Filtreleme seçenekleri
    date_hierarchy = 'date'
    list_per_page = 50
    
    # Form görünümü
    fieldsets = (
        ('Temel Bilgiler', {
            'fields': ('city', 'date', 'hdate', 'source')
        }),
        ('Namaz Vakitleri', {
            'fields': ('fajr', 'sunrise', 'dhuhr', 'asr', 'maghrib', 'isha')
        }),
    )
    
    # Sadece okunur alanlar
    readonly_fields = ['created_at']
    
    # Özel metodlar
    def get_readonly_fields(self, request, obj=None):
        # Yeni kayıt eklenirken created_at gösterilmez
        if obj is None:
            return []
        return ['created_at']
    
    # Bugünün tarihini vurgulama
    def date_display(self, obj):
        if obj.date == date.today():
            return f"{obj.date} (BUGÜN)"
        return obj.date
    date_display.short_description = 'Tarih'
    date_display.admin_order_field = 'date'
    
    # Admin action'ları
    actions = ['delete_old_records']
    
    def delete_old_records(self, request, queryset):
        # Eğer belirli kayıtlar seçilmişse onları sil
        if queryset.exists():
            count = queryset.count()
            queryset.delete()
            self.message_user(request, f'{count} namaz vakti kaydı silindi.')
        else:
            # Seçili kayıt yoksa 2 günden eski kayıtları temizle
            from datetime import timedelta
            threshold = date.today() - timedelta(days=2)
            deleted = PrayerTime.objects.filter(date__lt=threshold).delete()
            self.message_user(request, f'{deleted[0]} eski kayıt temizlendi.')
    
    delete_old_records.short_description = "Eski kayıtları temizle"