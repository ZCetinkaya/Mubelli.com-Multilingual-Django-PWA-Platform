from django.contrib import admin
from .models import Dua, Dua_Dil, Satir, Ceviri


class Dua_DilInline(admin.TabularInline):
    model = Dua_Dil
    extra = 1


class SatirInline(admin.TabularInline):
    model = Satir
    extra = 1
    show_change_link = True


@admin.register(Dua)
class DuaAdmin(admin.ModelAdmin):
    list_display = ['sira_no', 'baslik', 'satir_sayisi']
    list_display_links = ['sira_no', 'baslik']
    ordering = ['sira_no']
    inlines = [Dua_DilInline, SatirInline]


class CeviriInline(admin.TabularInline):
    model = Ceviri
    extra = 1


@admin.register(Satir)
class SatirAdmin(admin.ModelAdmin):
    list_display = ['bab', 'sira_no', 'arapca_metin_kisalt']
    list_filter = ['bab']
    ordering = ['bab__sira_no', 'sira_no']
    inlines = [CeviriInline]

    def arapca_metin_kisalt(self, obj):
        return obj.arapca_metin[:50] + '...' if len(obj.arapca_metin) > 50 else obj.arapca_metin
    arapca_metin_kisalt.short_description = 'Arapça Metin'


@admin.register(Ceviri)
class CeviriAdmin(admin.ModelAdmin):
    list_display = ['satir', 'dil_kodu', 'metin_kisalt']
    list_filter = ['dil_kodu', 'satir__bab']
    ordering = ['satir__bab__sira_no', 'satir__sira_no']

    def metin_kisalt(self, obj):
        return obj.metin[:50] + '...' if len(obj.metin) > 50 else obj.metin
    metin_kisalt.short_description = 'Çeviri'
