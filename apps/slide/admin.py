from django.contrib import admin
from django.utils.html import format_html, mark_safe
from django.utils.translation import gettext_lazy as _
from .models import SliderTheme, SliderImage


class SliderImageInline(admin.TabularInline):
    """SliderImage için inline admin"""
    model = SliderImage
    extra = 1
    fields = ('image_preview', 'image', 'title', 'alt_text', 'is_active', 'order')
    readonly_fields = ('image_preview',)
    ordering = ('order',)
    
    def image_preview(self, obj):
        if obj and obj.image:
            try:
                return format_html(
                    '<img src="{}" style="max-height: 50px; max-width: 50px;" />',
                    obj.image.url
                )
            except (AttributeError, ValueError):
                return "-"
        return "-"
    image_preview.short_description = _("Önizleme")


@admin.register(SliderTheme)
class SliderThemeAdmin(admin.ModelAdmin):
    """SliderTheme için admin arayüzü"""
    list_display = ('name', 'name_en', 'image_count', 'is_active', 'order', 'created_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('name', 'name_en', 'description')
    list_editable = ('order', 'is_active')
    readonly_fields = ('created_at', 'updated_at', 'images_preview')
    fieldsets = (
        (_("Temel Bilgiler"), {
            'fields': ('name', 'name_en', 'description')
        }),
        (_("Durum ve Sıralama"), {
            'fields': ('is_active', 'order')
        }),
        (_("Sistem Bilgileri"), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
        (_("Resim Önizleme"), {
            'fields': ('images_preview',),
            'classes': ('collapse',)
        }),
    )
    inlines = [SliderImageInline]
    ordering = ('order', 'name')
    list_per_page = 20
    
    def image_count(self, obj):
        if obj:
            count = obj.images.count()
            active_count = obj.images.filter(is_active=True).count()
            return f"{count} ({active_count} aktif)"
        return "0 (0 aktif)"
    image_count.short_description = _("Resim Sayısı")
    
    def images_preview(self, obj):
        """Tema için tüm resimlerin önizlemesi"""
        if not obj or not obj.pk:
            return _("Kayıt henüz kaydedilmemiş")
        
        try:
            images = obj.images.filter(is_active=True).order_by('order')[:5]
            if not images.exists():
                return _("Henüz resim eklenmemiş")
            
            html_parts = ['<div style="display: flex; gap: 10px; flex-wrap: wrap;">']
            
            for img in images:
                try:
                    img_url = img.image.url if img.image else ''
                    title = img.title or "Başlıksız"
                    html_parts.append(f'''
                    <div style="text-align: center; margin: 5px;">
                        <img src="{img_url}" style="max-height: 80px; max-width: 80px; border: 1px solid #ddd; padding: 2px;" />
                        <br/>
                        <small>{title}</small>
                    </div>
                    ''')
                except (AttributeError, ValueError):
                    continue
            
            html_parts.append('</div>')
            
            # Eğer 5'ten fazla resim varsa göster
            total_images = obj.images.filter(is_active=True).count()
            if total_images > 5:
                html_parts.append(f'<p><small>... ve {total_images - 5} resim daha</small></p>')
            
            return mark_safe(''.join(html_parts))
            
        except Exception as e:
            return _("Resimler yüklenirken bir hata oluştu")
    
    images_preview.short_description = _("Aktif Resimler")


@admin.register(SliderImage)
class SliderImageAdmin(admin.ModelAdmin):
    """SliderImage için admin arayüzü"""
    list_display = ('image_preview', 'title', 'theme', 'is_active', 'order', 'created_at')
    list_filter = ('is_active', 'theme', 'created_at')
    search_fields = ('title', 'alt_text', 'theme__name')
    list_editable = ('order', 'is_active', 'theme')
    readonly_fields = ('created_at', 'image_preview_large')
    list_display_links = ('title', 'image_preview')
    fieldsets = (
        (_("Resim Bilgileri"), {
            'fields': ('image', 'image_preview_large', 'title', 'alt_text')
        }),
        (_("İlişkiler"), {
            'fields': ('theme',)
        }),
        (_("Durum ve Sıralama"), {
            'fields': ('is_active', 'order')
        }),
        (_("Sistem Bilgileri"), {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    ordering = ('theme', 'order')
    list_per_page = 20
    
    def image_preview(self, obj):
        if obj and obj.image:
            try:
                return format_html(
                    '<img src="{}" style="max-height: 40px; max-width: 40px;" />',
                    obj.image.url
                )
            except (AttributeError, ValueError):
                return "-"
        return "-"
    image_preview.short_description = _("Resim")
    
    def image_preview_large(self, obj):
        if obj and obj.image:
            try:
                return format_html(
                    '<img src="{}" style="max-height: 300px; max-width: 100%;" />',
                    obj.image.url
                )
            except (AttributeError, ValueError):
                return _("Resim yüklenemedi")
        return _("Resim bulunamadı")
    image_preview_large.short_description = _("Büyük Önizleme")

    def get_readonly_fields(self, request, obj=None):
        """Yeni kayıt oluştururken image_preview_large'ı gösterme"""
        if obj is None:
            # Yeni kayıt oluşturulurken
            return ('created_at',)
        # Mevcut kayıt düzenlenirken
        return ('created_at', 'image_preview_large')


# Admin site başlıklarını özelleştirme
admin.site.site_header = _("Slider Yönetim Paneli")
admin.site.site_title = _("Slider Yönetimi")
admin.site.index_title = _("Yönetim Paneline Hoşgeldiniz")


# Toplu işlemler için action'lar
@admin.action(description=_("Seçili resimleri aktif yap"))
def make_active(modeladmin, request, queryset):
    queryset.update(is_active=True)


@admin.action(description=_("Seçili resimleri pasif yap"))
def make_inactive(modeladmin, request, queryset):
    queryset.update(is_active=False)


@admin.action(description=_("Seçili temaları aktif yap"))
def activate_themes(modeladmin, request, queryset):
    queryset.update(is_active=True)


@admin.action(description=_("Seçili temaları pasif yap"))
def deactivate_themes(modeladmin, request, queryset):
    queryset.update(is_active=False)


# Action'ları admin sınıflarına ekle
SliderImageAdmin.actions = [make_active, make_inactive]
SliderThemeAdmin.actions = [activate_themes, deactivate_themes]