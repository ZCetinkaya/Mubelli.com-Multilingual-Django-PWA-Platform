from django import forms
from .models import Feedback
from django.utils.translation import gettext_lazy as _

class FeedbackForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        unit = kwargs.pop('unit', 'genel')
        location = kwargs.pop('location', 'default')
        super(FeedbackForm, self).__init__(*args, **kwargs)

        # Sözlük Yapısı
        """
        giris 
            - prayer(namaz vakitleri, ülke şehir seçimi, konum bul, şehir hafızası temizle), 
            - slider(namaz vakitlerini dinamik gösteren ve resim yüklenen/seçilen slide),
            - daily(günlük değişen kuran/hadis/cevşen satırı), 
            - lastread, 
            - favs
        kuran 
            - sidebar(sağ tarafı koordine eden alan, font, fontsize, tags, okundu, sayfa, kalan, yüzde tamamlanma), 
            - mobilesidebar(okundu butonu ve ayarları açan butona sahip)
            - sayfa_no(arapça), 
            - sayfa_no(türkçe)
        kurantag 
            - sidebar(sağ tarafı koordine eden alan, font, fontsize, tags, okundu, sayfa, kalan, yüzde tamamlanma), 
            - tag, 
            - ayet.id(int)
        hadis 
            - sidebar(sağ tarafı koordine eden alan, font, fontsize, tags, okundu/tümü okundu, sayfa, kalan, yüzde tamamlanma), 
            - mobilesidebar(okundu/tümü okundu butonu ve ayarları açan butona sahip),
            - contenttop(sayfanın içerik alanının üzerinde bulunan seçim yeri, aşağıyı filtreler, tags), 
            - hadis.id(int)
        cevsen 
            - sidebar(sağ tarafı koordine eden alan, font, fontsize, tags, okundu/tümü okundu, sayfa, kalan, yüzde tamamlanma), 
            - mobilesidebar(okundu/tümü okundu butonu ve ayarları açan butona sahip)
            - contenttop(sayfanın içerik alanının üzerinde bulunan seçim yeri, aşağıyı filtreler), 
            - bab.id(int)
        dua
            - sidebar(sağ tarafı koordine eden alan, font, fontsize), 
            - mobilesidebar(okundu butonu ve ayarları açan butona sahip)
            - contenttop(sayfanın içerik alanının üzerinde bulunan seçim yeri, aşağıyı filtreler), 
            - dua.id(int)
        ayarlar 
            - prayer.name(ezan ve bildirim seçme alanı name:sabah, güneş,...yatsı)
        """
        MESSAGES = {
            'home': {
                'prayer': _("Namaz vakitleri, şehir seçimi veya konum bulma ile ilgili bir sorun mu yaşıyorsunuz?"),
                'slider': _("Giriş sayfasındaki görseller veya vakit gösterge paneli hakkında öneriniz mi var?"),
                'daily': _("Günlük değişen içeriklerin (Ayet/Hadis/Cevşen) seçimi veya görünümü hakkında ne düşünüyorsunuz?"),
                'lastread': _("'Kaldığım Yer' takibinde bir senkronizasyon hatası mı fark ettiniz?"),
                'favs': _("Favorilere ekleme veya favori listesinin yönetimi hakkında geri bildiriminiz nedir?"),
            },
            'kuran': {
                'sidebar': _("Kur'an paneli; font ayarları, etiketler veya tamamlanma yüzdesi hesaplaması hakkında öneriniz mi var?"),
                'mobilesidebar': _("Mobil menüdeki ayarlar veya okundu işaretleme butonuyla ilgili bir sorun mu var?"),
                'dynamic': _("{val}. sayfa içeriği, Arapça metin veya meal kısmında bir hata mı fark ettiniz?"), # sayfa_no için
            },
            'kurantag': {
                'sidebar': _("Konu etiketleri paneli ve filtreleme seçenekleri hakkında geri bildiriminiz..."),
                'tag': _("Bu etiket altındaki ayetlerin gruplandırılması veya doğruluğu hakkında ne düşünüyorsunuz?"),
                'dynamic': _("{val} ID'li ayet ve bu ayete atanmış etiketler hakkında bir öneriniz mi var?"),
            },
            'hadis': {
                'sidebar': _("Hadis paneli; okuma takibi, font ayarları veya tamamlanma oranı hakkında öneriniz mi var?"),
                'mobilesidebar': _("Mobil görünümde 'Tümünü Okundu' veya ayarlar butonuyla ilgili bir hata mı var?"),
                'contenttop': _("Hadis filtreleme seçenekleri veya etiket seçimi hakkında ne düşünüyorsunuz?"),
                'dynamic': _("{val} numaralı hadisin metni veya kaynağı hakkında bir hata mı fark ettiniz?"),
            },
            'cevsen': {
                'sidebar': _("Cevşen takip paneli; Bab ilerlemesi veya yazı tipi ayarları hakkında geri bildiriminiz..."),
                'mobilesidebar': _("Mobil Cevşen ayarları veya okundu işaretleme butonları sorunsuz çalışıyor mu?"),
                'contenttop': _("Bab seçimi veya bölümler arası geçiş filtreleri hakkında öneriniz mi var?"),
                'dynamic': _("{val}. Bab metni veya okunuşu hakkında bir hata mı fark ettiniz?"),
            },
            'dua': {
                'sidebar': _("Dualar bölümündeki yazı tipi ve ekran ayarları hakkında bir öneriniz mi var?"),
                'mobilesidebar': _("Mobil cihazınızda dua okuma ve ayarlar paneli nasıl görünüyor?"),
                'contenttop': _("Dua kategorileri veya arama/filtreleme alanı hakkında geri bildiriminiz..."),
                'dynamic': _("'{val}' : içeriği veya metni hakkında bir hata mı fark ettiniz?"),
            },
            'ayarlar': {
                'dynamic': _("{val} vakti için ezan sesi seçimi veya bildirim ayarları hakkında bir sorun mu yaşıyorsunuz?"), # prayer.name için
            },
            'footer': {
                'bana': _("Mübelli projesi hakkında genel bir öneriniz veya bana iletmek istediğiniz bir mesajınız mı var?")
            }
        }

        # Mesaj Belirleme Mantığı
        default_msg = _("Bize nasıl yardımcı olabilirsiniz?")

        # 1. Durum: Sayısal bir konum (ID, Sayfa No vb.)
        if location.isdigit():
            raw_text = MESSAGES.get(unit, {}).get('dynamic', default_msg)
            final_placeholder = str(raw_text).format(val=location)

        # 2. Durum: Sözlükte doğrudan tanımlı bir alan (sidebar, prayer, slider vb.)
        elif location in MESSAGES.get(unit, {}):
            final_placeholder = MESSAGES.get(unit, {}).get(location)

        # 3. Durum: Özel bir isim (Sekine, Cevşen, Sabah vb.) - Dinamik metin üretir
        else:
            # Ünitedeki 'dynamic' şablonunu al, yoksa varsayılana dön
            raw_text = MESSAGES.get(unit, {}).get('dynamic', default_msg)
            # Metni formatla (location ismini baş harfi büyük şekilde yazdırır: sekine -> Sekine)
            final_placeholder = str(raw_text).format(val=location.capitalize())

        self.fields['message'].widget.attrs['placeholder'] = final_placeholder

    class Meta:
        model = Feedback
        fields = ["type", "email", "message"]
        widgets = {
            "type": forms.Select(attrs={
                "class": "w-full p-4 bg-slate-50 border border-slate-200 rounded-xl text-sm font-semibold text-slate-700 outline-none appearance-none focus:border-emerald-500 focus:ring-2 focus:ring-emerald-500/10 transition"
            }),
            "email": forms.EmailInput(attrs={
                "class": "w-full p-4 pl-12 bg-slate-50 border border-slate-200 rounded-xl text-sm font-medium text-slate-700 outline-none focus:border-emerald-500 focus:ring-2 focus:ring-emerald-500/10 transition",
                "placeholder": _("örnek: kullanici@mail.com")
            }),
            "message": forms.Textarea(attrs={
                "rows": 6,
                "class": "w-full p-4 bg-slate-50 border border-slate-200 rounded-xl text-sm font-medium text-slate-700 outline-none focus:border-emerald-500 focus:ring-2 focus:ring-emerald-500/10 transition resize-none",
                "placeholder": _("Bize nasıl yardımcı olabilirsiniz?")
            }),
        }
