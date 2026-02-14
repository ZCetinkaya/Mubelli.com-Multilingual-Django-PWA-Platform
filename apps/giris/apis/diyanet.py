"""
Diyanet Web Scraper for Prayer Times
Since API is not available, we scrape from https://namazvakitleri.diyanet.gov.tr/
"""
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging
from bs4 import BeautifulSoup
import re
import time

logger = logging.getLogger(__name__)


class DiyanetAPI:
    """Diyanet namaz vakitleri web scraper"""

    BASE_URL = "https://namazvakitleri.diyanet.gov.tr"
    TIMEOUT = 15  # seconds

    @classmethod
    def _get_session(cls):
        """Create a session with retry strategy"""
        session = requests.Session()

        # Retry strategy
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS"]
        )

        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)

        return session

    @classmethod
    def scrape_weekly_prayer_times(cls, diyanet_city_id, slug=None):
        """
        Web scraping ile haftlık namaz vakitlerini getirir.
        Diyanet sitesinde 7 günlük veri var.

        Args:
            diyanet_city_id: Diyanet şehir ID'si (fallback için)
            slug: City modelindeki slug alanı (örn: "/tr-TR/13881/zwolle-icin-namaz-vakti")
        """
        try:
            if slug:
                # Slug varsa doğrudan kullan (başında / varsa kaldır)
                slug_path = slug.lstrip('/')
                url = f"{cls.BASE_URL}/{slug_path}"
            else:
                # Fallback: sadece ID ile dene
                url = f"{cls.BASE_URL}/tr-TR/{diyanet_city_id}"            

            logger.info(f"Scraping weekly prayer times from: {url}")

            # More realistic browser headers
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7',
                'Accept-Encoding': 'gzip, deflate, br',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
                'Sec-Fetch-Dest': 'document',
                'Sec-Fetch-Mode': 'navigate',
                'Sec-Fetch-Site': 'none',
                'Cache-Control': 'max-age=0'
            }

            # Use session with retry strategy
            session = cls._get_session()

            # Add a small delay to be polite
            time.sleep(0.5)

            response = session.get(url, headers=headers, timeout=cls.TIMEOUT)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')

            # "table vakit-table" class'ına sahip tabloyu bul
            table = soup.find('table', {'class': 'vakit-table'})

            if not table:
                logger.error("Prayer times table (vakit-table) not found")
                return {
                    'success': False,
                    'error': 'Could not find prayer times table'
                }

            prayer_times = []

            # tbody içindeki tüm satırları al
            tbody = table.find('tbody')
            if not tbody:
                tbody = table

            rows = tbody.find_all('tr')

            # Turkish month names mapping
            turkish_months = {
                'Ocak': 1, 'Şubat': 2, 'Mart': 3, 'Nisan': 4,
                'Mayıs': 5, 'Haziran': 6, 'Temmuz': 7, 'Ağustos': 8,
                'Eylül': 9, 'Ekim': 10, 'Kasım': 11, 'Aralık': 12
            }

            for row in rows:
                cells = row.find_all('td')

                # Her satırda 10 kolon olmalı: Vakit, Saat, Miladi Tarih, Hicri Tarih, İmsak, Güneş, Öğle, İkindi, Akşam, Yatsı
                if len(cells) < 10:
                    continue

                try:
                    # Miladi tarihi al (3. kolon, index 2)
                    date_text = cells[2].get_text(strip=True)
                    # Format: "09 Ocak 2026 Cuma" veya "09.01.2026 Cuma"

                    # Parse Turkish date to ISO format
                    iso_date = None
                    if '.' in date_text:
                        # Format: "09.01.2026 Cuma"
                        parts = date_text.split()
                        if len(parts) > 0:
                            date_part = parts[0]  # "09.01.2026"
                            date_parts = date_part.split('.')
                            if len(date_parts) == 3:
                                day, month, year = date_parts
                                iso_date = f"{year}-{month.zfill(2)}-{day.zfill(2)}"
                    else:
                        # Format: "09 Ocak 2026 Cuma"
                        parts = date_text.split()
                        if len(parts) >= 3:
                            day = parts[0]
                            month_name = parts[1]
                            year = parts[2]
                            if month_name in turkish_months:
                                month = turkish_months[month_name]
                                iso_date = f"{year}-{str(month).zfill(2)}-{day.zfill(2)}"

                    if not iso_date:
                        logger.warning(f"Could not parse date: {date_text}")
                        continue

                    # Namaz vakitlerini al (4-9. kolonlar, index 4-9)
                    # cells[4] = İmsak
                    # cells[5] = Güneş
                    # cells[6] = Öğle
                    # cells[7] = İkindi
                    # cells[8] = Akşam
                    # cells[9] = Yatsı
                    prayer_times.append({
                        'date': iso_date,
                        'hdate': cells[3].get_text(strip=True),
                        'fajr': cells[4].get_text(strip=True),      # İmsak
                        'sunrise': cells[5].get_text(strip=True),   # Güneş
                        'dhuhr': cells[6].get_text(strip=True),     # Öğle
                        'asr': cells[7].get_text(strip=True),       # İkindi
                        'maghrib': cells[8].get_text(strip=True),   # Akşam
                        'isha': cells[9].get_text(strip=True)       # Yatsı
                    })
                except (IndexError, AttributeError) as e:
                    logger.warning(f"Error parsing row: {e}")
                    continue

            if not prayer_times:
                logger.error("No prayer times found in table")
                return {
                    'success': False,
                    'error': 'No prayer times found'
                }

            return {
                'success': True,
                'city_id': diyanet_city_id,
                'prayer_times': prayer_times
            }

        except requests.RequestException as e:
            logger.error(f"Web scraping failed: {e}")
            return {
                'success': False,
                'error': f'Failed to fetch page: {str(e)}'
            }
        except Exception as e:
            logger.error(f"Unexpected error during scraping: {e}")
            return {
                'success': False,
                'error': f'Unexpected error: {str(e)}'
            }

    @classmethod
    def get_monthly_prayer_times(cls, diyanet_city_id: int, year: int = None, month: int = None) -> Optional[Dict]:
        """
        Belirli bir şehir için aylık namaz vakitlerini getirir.

        Args:
            diyanet_city_id: Diyanet şehir ID'si
            year: Yıl (varsayılan: şu anki yıl)
            month: Ay (varsayılan: şu anki ay)

        Returns:
            {
                'success': True/False,
                'city_id': int,
                'year': int,
                'month': int,
                'prayer_times': [
                    {
                        'date': 'YYYY-MM-DD',
                        'fajr': 'HH:MM',
                        'sunrise': 'HH:MM',
                        'dhuhr': 'HH:MM',
                        'asr': 'HH:MM',
                        'maghrib': 'HH:MM',
                        'isha': 'HH:MM'
                    },
                    ...
                ],
                'error': str (eğer hata varsa)
            }
        """
        # Haftlık scraping kullan (7 günlük veri)
        return cls.scrape_weekly_prayer_times(diyanet_city_id)

    @classmethod
    def scrape_daily_prayer_times(cls, diyanet_city_id: int, date: datetime = None) -> Optional[Dict]:
        """
        Bugünün namaz vakitlerini haftlık veriden çeker.
        """
        date = date or datetime.now()

        # Haftlık veriyi al
        weekly_result = cls.scrape_weekly_prayer_times(diyanet_city_id)

        if not weekly_result.get('success'):
            return weekly_result

        prayer_times_list = weekly_result.get('prayer_times', [])

        # Bugünün verilerini bul (ilk satır genelde bugün)
        if prayer_times_list:
            # İlk günün verileri
            today_times = prayer_times_list[0]

            return {
                'success': True,
                'city_id': diyanet_city_id,
                'date': date.strftime('%Y-%m-%d'),
                'prayer_time': {
                    'fajr': today_times.get('fajr', ''),
                    'sunrise': today_times.get('sunrise', ''),
                    'dhuhr': today_times.get('dhuhr', ''),
                    'asr': today_times.get('asr', ''),
                    'maghrib': today_times.get('maghrib', ''),
                    'isha': today_times.get('isha', '')
                }
            }

        return {
            'success': False,
            'error': 'No prayer times found'
        }

    @classmethod
    def get_daily_prayer_times(cls, diyanet_city_id: int, date: datetime = None) -> Optional[Dict]:
        """
        Belirli bir şehir için günlük namaz vakitlerini getirir.
        Web scraping kullanır.

        Args:
            diyanet_city_id: Diyanet şehir ID'si
            date: Tarih (varsayılan: bugün)

        Returns:
            {
                'success': True/False,
                'city_id': int,
                'date': 'YYYY-MM-DD',
                'prayer_time': {
                    'fajr': 'HH:MM',
                    'sunrise': 'HH:MM',
                    'dhuhr': 'HH:MM',
                    'asr': 'HH:MM',
                    'maghrib': 'HH:MM',
                    'isha': 'HH:MM'
                },
                'error': str (eğer hata varsa)
            }
        """
        # Web scraping kullan
        return cls.scrape_daily_prayer_times(diyanet_city_id, date)

    @classmethod
    def get_countries(cls) -> Optional[Dict]:
        """
        Diyanet'in desteklediği ülkeleri getirir.

        Returns:
            {
                'success': True/False,
                'countries': [
                    {
                        'id': int,
                        'name': str,
                        'name_en': str
                    },
                    ...
                ],
                'error': str (eğer hata varsa)
            }
        """
        try:
            url = f"{cls.BASE_URL}/PrayerTime/Countries"

            logger.info("Fetching countries from Diyanet API")

            response = requests.get(url, timeout=cls.TIMEOUT)
            response.raise_for_status()

            data = response.json()

            # Diyanet API response formatı:
            # [{
            #   "UlkeID": 1,
            #   "UlkeAdi": "Türkiye",
            #   "UlkeAdiEn": "Turkey"
            # }, ...]

            countries = []
            for country_data in data:
                countries.append({
                    'id': country_data.get('UlkeID'),
                    'name': country_data.get('UlkeAdi', ''),
                    'name_en': country_data.get('UlkeAdiEn', '')
                })

            return {
                'success': True,
                'countries': countries
            }

        except requests.RequestException as e:
            logger.error(f"Diyanet API request failed: {e}")
            return {
                'success': False,
                'error': f'API request failed: {str(e)}'
            }
        except Exception as e:
            logger.error(f"Unexpected error fetching countries: {e}")
            return {
                'success': False,
                'error': f'Unexpected error: {str(e)}'
            }

    @classmethod
    def get_cities(cls, country_id: int) -> Optional[Dict]:
        """
        Belirli bir ülkenin şehirlerini getirir.

        Args:
            country_id: Diyanet ülke ID'si

        Returns:
            {
                'success': True/False,
                'country_id': int,
                'cities': [
                    {
                        'id': int,
                        'name': str,
                        'name_en': str
                    },
                    ...
                ],
                'error': str (eğer hata varsa)
            }
        """
        try:
            url = f"{cls.BASE_URL}/PrayerTime/Cities"

            params = {
                'countryID': country_id
            }

            logger.info(f"Fetching cities from Diyanet API: country={country_id}")

            response = requests.get(url, params=params, timeout=cls.TIMEOUT)
            response.raise_for_status()

            data = response.json()

            # Diyanet API response formatı:
            # [{
            #   "SehirID": 1,
            #   "SehirAdi": "İstanbul",
            #   "SehirAdiEn": "Istanbul"
            # }, ...]

            cities = []
            for city_data in data:
                cities.append({
                    'id': city_data.get('SehirID'),
                    'name': city_data.get('SehirAdi', ''),
                    'name_en': city_data.get('SehirAdiEn', '')
                })

            return {
                'success': True,
                'country_id': country_id,
                'cities': cities
            }

        except requests.RequestException as e:
            logger.error(f"Diyanet API request failed: {e}")
            return {
                'success': False,
                'error': f'API request failed: {str(e)}'
            }
        except Exception as e:
            logger.error(f"Unexpected error fetching cities: {e}")
            return {
                'success': False,
                'error': f'Unexpected error: {str(e)}'
            }
