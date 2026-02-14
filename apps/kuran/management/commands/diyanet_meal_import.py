"""
Diyanet Mushaf'tan Türkçe meal metinlerini AyetMeal tablosuna aktarma komutu.

Kullanım:
    python manage.py diyanet_meal_import --test          # Sadece kontrol (değişiklik yapmaz)
    python manage.py diyanet_meal_import --sure 1        # Sadece 1. sureyi güncelle
    python manage.py diyanet_meal_import --all           # Tüm sureleri güncelle (1-114)
    python manage.py diyanet_meal_import --range 1 10    # 1-10 arası sureleri güncelle
"""

import time
import re
import json
import requests
from django.core.management.base import BaseCommand
from apps.kuran.models import Ayet, AyetMeal
from apps.core.models import Language


class Command(BaseCommand):
    help = 'Diyanet Mushaf sitesinden Turkce mealleri AyetMeal tablosuna aktarir'

    # Sure slug mapping
    SURE_SLUGS = {
        1: 'fatiha', 2: 'bakara', 3: 'al-i-imran', 4: 'nisa', 5: 'maide',
        6: 'enam', 7: 'araf', 8: 'enfal', 9: 'tevbe', 10: 'yunus',
        11: 'hud', 12: 'yusuf', 13: 'rad', 14: 'ibrahim', 15: 'hicr',
        16: 'nahl', 17: 'isra', 18: 'kehf', 19: 'meryem', 20: 'taha',
        21: 'enbiya', 22: 'hac', 23: 'muminun', 24: 'nur', 25: 'furkan',
        26: 'suara', 27: 'neml', 28: 'kasas', 29: 'ankebut', 30: 'rum',
        31: 'lokman', 32: 'secde', 33: 'ahzab', 34: 'sebe', 35: 'fatir',
        36: 'yasin', 37: 'saffat', 38: 'sad', 39: 'zumer', 40: 'mumin',
        41: 'fussilet', 42: 'sura', 43: 'zuhruf', 44: 'duhan', 45: 'casiye',
        46: 'ahkaf', 47: 'muhammed', 48: 'fetih', 49: 'hucurat', 50: 'kaf',
        51: 'zariyat', 52: 'tur', 53: 'necm', 54: 'kamer', 55: 'rahman',
        56: 'vakia', 57: 'hadid', 58: 'mucadele', 59: 'hasr', 60: 'mumtehine',
        61: 'saf', 62: 'cuma', 63: 'munafikun', 64: 'tegabun', 65: 'talak',
        66: 'tahrim', 67: 'mulk', 68: 'kalem', 69: 'hakka', 70: 'mearic',
        71: 'nuh', 72: 'cin', 73: 'muzzemmil', 74: 'muddessir', 75: 'kiyame',
        76: 'insan', 77: 'murselat', 78: 'nebe', 79: 'naziat', 80: 'abese',
        81: 'tekvir', 82: 'infitar', 83: 'mutaffifin', 84: 'insikak', 85: 'buruc',
        86: 'tarik', 87: 'ala', 88: 'gasiye', 89: 'fecr', 90: 'beled',
        91: 'sems', 92: 'leyl', 93: 'duha', 94: 'insirah', 95: 'tin',
        96: 'alak', 97: 'kadir', 98: 'beyyine', 99: 'zilzal', 100: 'adiyat',
        101: 'karia', 102: 'tekasur', 103: 'asr', 104: 'humeze', 105: 'fil',
        106: 'kureys', 107: 'maun', 108: 'kevser', 109: 'kafirun', 110: 'nasr',
        111: 'tebbet', 112: 'ihlas', 113: 'felak', 114: 'nas'
    }

    def add_arguments(self, parser):
        parser.add_argument(
            '--test',
            action='store_true',
            help='Test modu - degisiklik yapmadan kontrol eder',
        )
        parser.add_argument(
            '--sure',
            type=int,
            help='Belirli bir sureyi guncelle (1-114)',
        )
        parser.add_argument(
            '--range',
            nargs=2,
            type=int,
            metavar=('START', 'END'),
            help='Sure araligi guncelle (orn: --range 1 10)',
        )
        parser.add_argument(
            '--all',
            action='store_true',
            help='Tum sureleri guncelle (1-114)',
        )
        parser.add_argument(
            '--delay',
            type=float,
            default=0.5,
            help='Istekler arasi bekleme suresi (saniye, varsayilan: 0.5)',
        )

    def handle(self, *args, **options):
        test_mode = options['test']
        delay = options['delay']

        if test_mode:
            self.stdout.write(self.style.WARNING('TEST MODU - Degisiklik yapilmayacak'))

        # Turkce dil objesini al
        try:
            self.tr_lang = Language.objects.get(code='tr')
        except Language.DoesNotExist:
            self.stdout.write(self.style.ERROR('Turkce dil (code=tr) bulunamadi!'))
            return

        # Hangi sureleri isleyecegimizi belirle
        if options['sure']:
            sures = [options['sure']]
        elif options['range']:
            start, end = options['range']
            sures = list(range(start, end + 1))
        elif options['all']:
            sures = list(range(1, 115))
        else:
            self.stdout.write(self.style.ERROR(
                'Lutfen --test, --sure, --range veya --all parametrelerinden birini kullanin'
            ))
            return

        self.stdout.write(f'Islenecek sure sayisi: {len(sures)}')

        # Istatistikler
        total_created = 0
        total_updated = 0
        total_skipped = 0
        total_errors = 0

        for sure_id in sures:
            self.stdout.write(f'\n{"="*60}')
            self.stdout.write(f'Sure {sure_id} ({self.SURE_SLUGS.get(sure_id, "?")})')

            try:
                # Veritabanindaki ayetleri al
                db_ayetler = list(Ayet.objects.filter(sure_id=sure_id).order_by('ayet_no'))
                ayet_sayisi = len(db_ayetler)
                self.stdout.write(f'  Veritabaninda {ayet_sayisi} ayet var')

                if not db_ayetler:
                    self.stdout.write(self.style.WARNING('  Ayet bulunamadi, atlaniyor...'))
                    continue

                # Her ayet icin Diyanet'ten cek
                for db_ayet in db_ayetler:
                    try:
                        meal_text = self.fetch_single_meal(sure_id, db_ayet.ayet_no)

                        if not meal_text:
                            self.stdout.write(self.style.WARNING(
                                f'  ! {sure_id}:{db_ayet.ayet_no} - Meal verisi alinamadi'
                            ))
                            total_errors += 1
                            continue

                        # Mevcut meal var mi kontrol et
                        existing_meal = AyetMeal.objects.filter(
                            ayet=db_ayet,
                            dil=self.tr_lang,
                            cevirmen='Diyanet İşleri Başkanlığı'
                        ).first()

                        if existing_meal:
                            # Ayni mi kontrol et
                            if existing_meal.meal.strip() == meal_text.strip():
                                total_skipped += 1
                                continue

                            # Guncelle
                            if not test_mode:
                                existing_meal.meal = meal_text
                                existing_meal.save(update_fields=['meal'])

                            self.stdout.write(f'  UPD {sure_id}:{db_ayet.ayet_no}')
                            total_updated += 1
                        else:
                            # Yeni olustur
                            if not test_mode:
                                AyetMeal.objects.create(
                                    ayet=db_ayet,
                                    dil=self.tr_lang,
                                    cevirmen='Diyanet İşleri Başkanlığı',
                                    meal=meal_text,
                                    is_official=True
                                )

                            self.stdout.write(f'  NEW {sure_id}:{db_ayet.ayet_no}')
                            total_created += 1

                        # Rate limiting
                        time.sleep(delay)

                    except Exception as e:
                        self.stdout.write(self.style.ERROR(
                            f'  ! {sure_id}:{db_ayet.ayet_no} - Hata: {e}'
                        ))
                        total_errors += 1

            except Exception as e:
                self.stdout.write(self.style.ERROR(f'  HATA: {e}'))
                total_errors += 1

        # Ozet rapor
        self.stdout.write(f'\n{"="*60}')
        self.stdout.write(self.style.SUCCESS('ISLEM TAMAMLANDI'))
        self.stdout.write(f'  Yeni eklenen: {total_created}')
        self.stdout.write(f'  Guncellenen: {total_updated}')
        self.stdout.write(f'  Atlanan (ayni): {total_skipped}')
        self.stdout.write(f'  Hata: {total_errors}')

    def fetch_single_meal(self, sure_id, ayet_no):
        """Tek bir ayet icin Diyanet'ten Turkce meal metnini ceker"""
        slug = self.SURE_SLUGS.get(sure_id, 'sure')

        # kuran-meal-2 URL formati - diyanet-isleri-baskanligi-meali-1
        url = f'https://kuran.diyanet.gov.tr/mushaf_v2/kuran-meal-2/{slug}-suresi-{sure_id}/ayet-{ayet_no}/diyanet-isleri-baskanligi-meali-1'

        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

        try:
            response = requests.get(url, headers=headers, timeout=15)
            response.raise_for_status()

            html = response.text

            # MPageDmList JSON verisini bul
            # Pattern: var MPageDmList = [...];
            match = re.search(r'var\s+MPageDmList\s*=\s*(\[.*?\]);', html, re.DOTALL)
            if not match:
                return None

            json_str = match.group(1)
            data = json.loads(json_str)

            # MealAyats icinden istedigimiz ayeti bul
            for page in data:
                meal_ayats = page.get('MealAyats', [])
                for meal in meal_ayats:
                    ayet_num_str = meal.get('AyetNumber', '')
                    # Arapca rakamlari normal rakama cevir
                    ayet_num = self.convert_arabic_number(ayet_num_str)

                    # Aralik kontrolu (orn: "2-4")
                    if '-' in str(ayet_num_str):
                        parts = ayet_num_str.split('-')
                        try:
                            start = self.convert_arabic_number(parts[0])
                            end = self.convert_arabic_number(parts[1])
                            if start <= ayet_no <= end:
                                return meal.get('AyetText', '').strip()
                        except (ValueError, IndexError):
                            pass
                    elif ayet_num == ayet_no:
                        return meal.get('AyetText', '').strip()

            return None

        except requests.RequestException:
            return None
        except (json.JSONDecodeError, KeyError, TypeError):
            return None

    def convert_arabic_number(self, arabic_str):
        """Arapca rakamlari normal sayiya cevirir"""
        arabic_to_normal = {
            '٠': '0', '۰': '0', '١': '1', '۱': '1', '٢': '2', '۲': '2',
            '٣': '3', '۳': '3', '٤': '4', '۴': '4', '٥': '5', '۵': '5',
            '٦': '6', '۶': '6', '٧': '7', '۷': '7', '٨': '8', '۸': '8',
            '٩': '9', '۹': '9'
        }

        result = ''
        for char in str(arabic_str):
            result += arabic_to_normal.get(char, char)

        digits = ''.join(filter(str.isdigit, result))
        return int(digits) if digits else 0
