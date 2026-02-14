from django.db import models
from datetime import timedelta
from django.utils import timezone


def get_default_notification_settings():
    vakitler = ['fajr', 'sunrise', 'dhuhr', 'asr', 'maghrib', 'isha']
    # Her vakit için hem 'vaktinde' hem 'öncesinde' ayarı oluşturuyoruz
    return {
        vakit: {
            "at_time": {"enabled": True, "sound": "ezan3.mp3"},
            "before_time": {"enabled": False, "sound": "ezan1.mp3", "offset": "-15"}
        } for vakit in vakitler
    }

class UserPreferences(models.Model):
    session_id = models.CharField(max_length=255, unique=True, db_index=True)
    stored_cities = models.JSONField(default=dict, blank=True)
    bookmarks = models.JSONField(default=dict, blank=True)
    favorites = models.JSONField(default=dict, blank=True)
    font_sizes = models.JSONField(default=dict, blank=True)
    font_families = models.JSONField(default=dict, blank=True)
    translations = models.JSONField(default=dict, blank=True)  # Meal/çevirmen tercihleri
    last_active = models.DateTimeField(auto_now=True)
    notification_settings = models.JSONField(
        default=get_default_notification_settings,
        blank=True
    )
    def clear_cities(self):
        """Çöp kutusuna tıklandığında çalışacak metot"""
        self.stored_cities = {}
        self.save()

    def add_city(self, city_id, city_name):
        """Şehir seçildiğinde listeye ekleme (Maksimum 5 şehir)"""
        if len(self.stored_cities) >= 5:
            # En eski ekleneni silmek için basit bir mantık (isteğe bağlı)
            first_key = next(iter(self.stored_cities))
            self.stored_cities.pop(first_key)
        
        self.stored_cities[str(city_id)] = city_name
        self.save()

    def update_pref(self, field, key, value):
        import json

        # Alanı al (stored_cities, notification_settings vb.)
        target_dict = getattr(self, field, {})

        # Eğer sözlük değilse (None gelirse) boş sözlük ata
        if not isinstance(target_dict, dict):
            target_dict = {}

        str_key = str(key)

        # Eğer value bir JSON string ise, parse et
        if isinstance(value, str):
            try:
                parsed_value = json.loads(value)
                # Sadece dict veya list ise parsed değeri kullan
                if isinstance(parsed_value, (dict, list)):
                    value = parsed_value
            except (json.JSONDecodeError, TypeError):
                pass  # Parse edilemezse orijinal string'i kullan

        if field == 'stored_cities':
            # Eğer şehir zaten listede varsa, onu silelim ki
            # yeni eklediğimizde en sona (güncel sıraya) geçsin.
            if str_key in target_dict:
                target_dict.pop(str_key)

            # 5 şehir sınırını kontrol et
            if len(target_dict) >= 5:
                first_key = next(iter(target_dict))
                target_dict.pop(first_key)

            # Value dict ise (name ve provider içeriyorsa) olduğu gibi kaydet
            # Değilse geriye uyumluluk için string olarak kaydet
            target_dict[str_key] = value
            setattr(self, field, target_dict)
            self.save()
            return

        # Kuran okunanlar için özel mantık
        if field == 'bookmarks' and str_key == 'kuran' and isinstance(value, dict):
            action = value.get('action')
            last_page = value.get('last_page')
            pages = value.get('pages')  # Toplu ekleme için

            kuran_data = target_dict.get('kuran', {})
            if not isinstance(kuran_data, dict):
                kuran_data = {}

            okunanlar = kuran_data.get('okunanlar', [])
            if not isinstance(okunanlar, list):
                okunanlar = []

            if action == 'add_read':
                # Toplu ekleme (pages listesi varsa)
                if pages and isinstance(pages, list):
                    for page in pages:
                        try:
                            page_int = int(page)
                            if page_int not in okunanlar:
                                okunanlar.append(page_int)
                        except (ValueError, TypeError):
                            pass
                # Tekli ekleme
                elif last_page:
                    try:
                        page_int = int(last_page)
                        if page_int not in okunanlar:
                            okunanlar.append(page_int)
                        kuran_data['last_page'] = page_int
                    except (ValueError, TypeError):
                        pass
            elif action == 'mark_range' and last_page:
                # Başlangıçtan bu sayfaya kadar tüm sayfaları okundu yap
                try:
                    page_int = int(last_page)
                    for p in range(1, page_int + 1):
                        if p not in okunanlar:
                            okunanlar.append(p)
                    kuran_data['last_page'] = page_int
                except (ValueError, TypeError):
                    pass
            elif last_page:
                # Sadece last_page güncelle (eski davranış - navigasyon için)
                try:
                    kuran_data['last_page'] = int(last_page)
                except (ValueError, TypeError):
                    pass

            kuran_data['okunanlar'] = okunanlar
            target_dict['kuran'] = kuran_data
            setattr(self, field, target_dict)
            self.save()
            return

        # Hadis okunanlar için özel mantık
        if field == 'bookmarks' and str_key == 'hadis' and isinstance(value, dict):
            action = value.get('action')
            hadis_id = value.get('id')
            hadis_ids = value.get('ids')  # Toplu ekleme için

            if action == 'add_read':
                # Mevcut hadis bookmark'ını al
                hadis_data = target_dict.get('hadis', {})
                if not isinstance(hadis_data, dict):
                    hadis_data = {}

                # Okunanlar listesini al veya oluştur
                okunanlar = hadis_data.get('okunanlar', [])
                if not isinstance(okunanlar, list):
                    okunanlar = []

                # Toplu ekleme (ids listesi varsa)
                if hadis_ids and isinstance(hadis_ids, list):
                    for hid in hadis_ids:
                        try:
                            hid_int = int(hid)
                            if hid_int not in okunanlar:
                                okunanlar.append(hid_int)
                        except (ValueError, TypeError):
                            pass
                # Tekli ekleme
                elif hadis_id:
                    try:
                        hadis_id_int = int(hadis_id)
                        if hadis_id_int not in okunanlar:
                            okunanlar.append(hadis_id_int)
                    except (ValueError, TypeError):
                        pass

                # Güncellenmiş veriyi kaydet
                hadis_data['okunanlar'] = okunanlar
                target_dict['hadis'] = hadis_data

                setattr(self, field, target_dict)
                self.save()
                return  # Özel mantık tamamlandı, normal akışa girme

        # Cevsen okunanlar için özel mantık
        if field == 'bookmarks' and str_key == 'cevsen' and isinstance(value, dict):
            action = value.get('action')
            last_bab = value.get('last_bab')
            bab_id = value.get('id')
            bab_ids = value.get('ids')  # Toplu ekleme için

            cevsen_data = target_dict.get('cevsen', {})
            if not isinstance(cevsen_data, dict):
                cevsen_data = {}

            okunanlar = cevsen_data.get('okunanlar', [])
            if not isinstance(okunanlar, list):
                okunanlar = []

            if action == 'add_read':
                # Toplu ekleme (ids listesi varsa)
                if bab_ids and isinstance(bab_ids, list):
                    for bid in bab_ids:
                        try:
                            bid_int = int(bid)
                            if bid_int not in okunanlar:
                                okunanlar.append(bid_int)
                        except (ValueError, TypeError):
                            pass
                # Tekli ekleme
                else:
                    item_id = bab_id or last_bab
                    if item_id:
                        try:
                            id_int = int(item_id)
                            if id_int not in okunanlar:
                                okunanlar.append(id_int)
                            cevsen_data['last_bab'] = id_int
                        except (ValueError, TypeError):
                            pass
            elif action == 'mark_range' and last_bab:
                # 1'den bu bab'a kadar hepsini okundu yap (sira_no bazlı)
                try:
                    bab_int = int(last_bab)
                    cevsen_data['last_bab'] = bab_int
                except (ValueError, TypeError):
                    pass
            elif last_bab:
                try:
                    cevsen_data['last_bab'] = int(last_bab)
                except (ValueError, TypeError):
                    pass

            cevsen_data['okunanlar'] = okunanlar
            target_dict['cevsen'] = cevsen_data
            setattr(self, field, target_dict)
            self.save()
            return

        # Dua okunanlar için özel mantık
        if field == 'bookmarks' and str_key == 'dua' and isinstance(value, dict):
            action = value.get('action')
            last_dua = value.get('last_dua')
            dua_id = value.get('id')
            dua_ids = value.get('ids')  # Toplu ekleme için

            dua_data = target_dict.get('dua', {})
            if not isinstance(dua_data, dict):
                dua_data = {}

            okunanlar = dua_data.get('okunanlar', [])
            if not isinstance(okunanlar, list):
                okunanlar = []

            if action == 'add_read':
                # Toplu ekleme (ids listesi varsa)
                if dua_ids and isinstance(dua_ids, list):
                    for did in dua_ids:
                        try:
                            did_int = int(did)
                            if did_int not in okunanlar:
                                okunanlar.append(did_int)
                        except (ValueError, TypeError):
                            pass
                # Tekli ekleme
                else:
                    item_id = dua_id or last_dua
                    if item_id:
                        try:
                            id_int = int(item_id)
                            if id_int not in okunanlar:
                                okunanlar.append(id_int)
                            dua_data['last_dua'] = id_int
                        except (ValueError, TypeError):
                            pass
            elif last_dua:
                try:
                    dua_data['last_dua'] = int(last_dua)
                except (ValueError, TypeError):
                    pass

            dua_data['okunanlar'] = okunanlar
            target_dict['dua'] = dua_data
            setattr(self, field, target_dict)
            self.save()
            return

        # Favoriler için özel mantık (toggle: varsa çıkar, yoksa ekle)
        if field == 'favorites':
            # Mevcut favori listesini al
            favori_list = target_dict.get(str_key, [])
            if not isinstance(favori_list, list):
                favori_list = []

            # ID'yi integer'a çevir
            try:
                item_id = int(value)
                if item_id in favori_list:
                    favori_list.remove(item_id)  # Zaten varsa çıkar
                else:
                    favori_list.append(item_id)  # Yoksa ekle
            except (ValueError, TypeError):
                pass

            target_dict[str_key] = favori_list
            setattr(self, field, target_dict)
            self.save()
            return

        # Değeri ekle (en sona geçer)
        target_dict[str_key] = value

        # Modeli güncelle ve kaydet
        setattr(self, field, target_dict)
        self.save()

    def get_last_city_data(self):
        """Hafızadaki en son seçilen şehrin tüm bilgilerini döndürür"""
        if self.stored_cities and isinstance(self.stored_cities, dict):
            last_id = list(self.stored_cities.keys())[-1]
            data = self.stored_cities[last_id]
            return {
                'id': last_id,
                'name': data.get('name'),
                'provider': data.get('provider')
            }
        return None

    @classmethod
    def cleanup_inactive(cls, days=7):
        """Belirtilen gün sayısı kadar aktif olmayan kayıtları siler."""
        threshold = timezone.now() - timedelta(days=days)
        deleted, _ = cls.objects.filter(last_active__lt=threshold).delete()
        return deleted