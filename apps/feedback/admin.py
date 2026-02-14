from django.contrib import admin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from .models import Feedback


@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    # List view ayarları
    list_display = [
        'id', 'type_display', 'email', 'unit', 
        'location', 'is_confirmed', 'created_at_short'
    ]
    
    list_filter = [
        'type', 'is_confirmed', 'language', 'unit', 'created_at'
    ]
    
    search_fields = [
        'email', 'message', 'unit', 'location', 'page_url'
    ]
    
    list_per_page = 20
    ordering = ['-created_at']
    
    # Detay view ayarları
    fieldsets = (
        (_('Temel Bilgiler'), {
            'fields': ('type', 'email', 'message')
        }),
        (_('Bağlam Bilgileri'), {
            'fields': ('unit', 'location', 'page_url', 'language')
        }),
        (_('Doğrulama'), {
            'fields': ('is_confirmed', 'confirm_token')
        }),
        (_('Sistem'), {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ['confirm_token', 'created_at']
    
    # Özel metodlar
    def type_display(self, obj):
        type_colors = {
            'bug': 'red',
            'suggestion': 'blue',
        }
        color = type_colors.get(obj.type, 'gray')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.get_type_display()
        )
    type_display.short_description = _('Tür')
    
    def created_at_short(self, obj):
        return obj.created_at.strftime('%d.%m.%Y %H:%M')
    created_at_short.short_description = _('Oluşturulma')
    
    # Admin arayüzü metinleri
    type_display.admin_order_field = 'type'
    
    # Eylemler
    actions = ['mark_as_confirmed', 'mark_as_unconfirmed']
    
    def mark_as_confirmed(self, request, queryset):
        updated = queryset.update(is_confirmed=True)
        self.message_user(
            request, 
            _('{} geri bildirim doğrulandı olarak işaretlendi.').format(updated)
        )
    mark_as_confirmed.short_description = _('Seçilenleri doğrulandı olarak işaretle')
    
    def mark_as_unconfirmed(self, request, queryset):
        updated = queryset.update(is_confirmed=False)
        self.message_user(
            request, 
            _('{} geri bildirim doğrulanmadı olarak işaretlendi.').format(updated)
        )
    mark_as_unconfirmed.short_description = _('Seçilenleri doğrulanmadı olarak işaretle')
    
    # Admin panel başlığı
    class Media:
        css = {
            'all': ('admin/css/feedback_admin.css',)
        }


# Admin site başlığı
admin.site.site_header = _('Geri Bildirim Yönetimi')
admin.site.site_title = _('Geri Bildirim Admin')
admin.site.index_title = _('Yönetim Paneli')