# apps/cevsen/admin.py
from django.contrib import admin
from .models import Bab, Satir, Ceviri

# Çeviri için inline
class CeviriInline(admin.TabularInline):
    model = Ceviri
    extra = 1

# Satır için inline
class SatirInline(admin.StackedInline):
    model = Satir
    extra = 1
    inlines = [CeviriInline]  # Satır içinde çeviri göster

# Bab admin
@admin.register(Bab)
class BabAdmin(admin.ModelAdmin):
    list_display = ['sira_no', 'satir_sayisi']
    list_filter = ['sira_no']
    search_fields = ['sira_no']
    inlines = [SatirInline]
    
    def satir_sayisi(self, obj):
        return obj.satirlar.count()
    satir_sayisi.short_description = 'Satır Sayısı'

# Satır admin
@admin.register(Satir)
class SatirAdmin(admin.ModelAdmin):
    list_display = ['sira_no', 'bab', 'arapca_preview']
    list_filter = ['bab__sira_no']
    search_fields = ['arapca_metin']
    inlines = [CeviriInline]
    
    def arapca_preview(self, obj):
        return obj.arapca_metin[:50] + '...' if len(obj.arapca_metin) > 50 else obj.arapca_metin
    arapca_preview.short_description = 'Arapça'

# Çeviri admin
@admin.register(Ceviri)
class CeviriAdmin(admin.ModelAdmin):
    list_display = ['satir', 'dil_kodu', 'metin_preview']
    list_filter = ['dil_kodu', 'satir__bab__sira_no']
    search_fields = ['metin', 'satir__arapca_metin']
    
    def metin_preview(self, obj):
        return obj.metin[:50] + '...' if len(obj.metin) > 50 else obj.metin
    metin_preview.short_description = 'Çeviri'