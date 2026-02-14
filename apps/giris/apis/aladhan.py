"""
Aladhan API Client for Prayer Times
API Documentation: https://aladhan.com/prayer-times-api
"""
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging
import calendar

logger = logging.getLogger(__name__)


class AladhanAPI:
    """Aladhan namaz vakitleri API client'ı"""

    BASE_URL = "https://api.aladhan.com/v1"
    TIMEOUT = 10  # seconds

    # Calculation methods
    CALCULATION_METHODS = {
        'MWL': 3,  # Muslim World League
        'ISNA': 2,  # Islamic Society of North America
        'EGYPT': 5,  # Egyptian General Authority of Survey
        'MAKKAH': 4,  # Umm Al-Qura University, Makkah
        'KARACHI': 1,  # University of Islamic Sciences, Karachi
        'TEHRAN': 7,  # Institute of Geophysics, University of Tehran
        'JAFARI': 0,  # Shia Ithna-Ashari, Leva Institute, Qum
    }

    @classmethod
    def get_monthly_prayer_times(
        cls,
        latitude: float,
        longitude: float,
        year: int = None,
        month: int = None,
        method: int = 3  # MWL varsayılan
    ) -> Optional[Dict]:
        """
        Belirli koordinatlar için aylık namaz vakitlerini getirir.

        Args:
            latitude: Enlem
            longitude: Boylam
            year: Yıl (varsayılan: şu anki yıl)
            month: Ay (varsayılan: şu anki ay)
            method: Hesaplama metodu (varsayılan: 3 - MWL)

        Returns:
            {
                'success': True/False,
                'latitude': float,
                'longitude': float,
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
        now = datetime.now()
        year = year or now.year
        month = month or now.month

        try:
            # Aladhan API endpoint'i
            url = f"{cls.BASE_URL}/calendar"

            params = {
                'latitude': latitude,
                'longitude': longitude,
                'method': method,
                'month': month,
                'year': year
            }

            logger.info(
                f"Fetching prayer times from Aladhan API: "
                f"lat={latitude}, lon={longitude}, year={year}, month={month}, method={method}"
            )

            response = requests.get(url, params=params, timeout=cls.TIMEOUT)
            response.raise_for_status()

            data = response.json()

            # Aladhan API response formatı:
            # {
            #   "code": 200,
            #   "status": "OK",
            #   "data": [
            #     {
            #       "timings": {
            #         "Fajr": "05:30",
            #         "Sunrise": "07:00",
            #         "Dhuhr": "13:00",
            #         "Asr": "16:00",
            #         "Maghrib": "19:00",
            #         "Isha": "20:30"
            #       },
            #       "date": {
            #         "readable": "01 Jan 2024",
            #         "gregorian": {
            #           "date": "01-01-2024",
            #           "day": "01",
            #           "month": {"number": 1},
            #           "year": "2024"
            #         }
            #       }
            #     },
            #     ...
            #   ]
            # }

            if data.get('code') != 200:
                return {
                    'success': False,
                    'error': f"API returned error code: {data.get('code')}"
                }

            prayer_times = []

            for day_data in data.get('data', []):
                try:
                    timings = day_data.get('timings', {})
                    date_info = day_data.get('date', {}).get('gregorian', {})
                    hijri_info = day_data.get('date', {}).get('hijri', {})

                    # Tarihi oluştur (DD-MM-YYYY formatından YYYY-MM-DD'ye)
                    date_str = date_info.get('date', '')
                    day, month_part, year_part = date_str.split('-')
                    formatted_date = f"{year_part}-{month_part}-{day}"

                    # Hicri tarihi oluştur
                    hijri_day = hijri_info.get('day', '')
                    hijri_month = hijri_info.get('month', {}).get('en', '')
                    hijri_year = hijri_info.get('year', '')
                    hdate = f"{hijri_day} {hijri_month} {hijri_year}" if hijri_day else ''

                    # Vakitleri temizle (timezone bilgisini kaldır)
                    def clean_time(time_str):
                        """Saat bilgisini temizle: '05:30 (GMT+3)' -> '05:30'"""
                        return time_str.split(' ')[0] if time_str else ''

                    prayer_times.append({
                        'date': formatted_date,
                        'hdate': hdate,
                        'fajr': clean_time(timings.get('Fajr', '')),
                        'sunrise': clean_time(timings.get('Sunrise', '')),
                        'dhuhr': clean_time(timings.get('Dhuhr', '')),
                        'asr': clean_time(timings.get('Asr', '')),
                        'maghrib': clean_time(timings.get('Maghrib', '')),
                        'isha': clean_time(timings.get('Isha', ''))
                    })
                except (ValueError, AttributeError) as e:
                    logger.warning(f"Error parsing prayer time data: {e}")
                    continue

            return {
                'success': True,
                'latitude': latitude,
                'longitude': longitude,
                'year': year,
                'month': month,
                'prayer_times': prayer_times
            }

        except requests.RequestException as e:
            logger.error(f"Aladhan API request failed: {e}")
            return {
                'success': False,
                'error': f'API request failed: {str(e)}'
            }
        except Exception as e:
            logger.error(f"Unexpected error fetching prayer times: {e}")
            return {
                'success': False,
                'error': f'Unexpected error: {str(e)}'
            }

    @classmethod
    def get_daily_prayer_times(
        cls,
        latitude: float,
        longitude: float,
        date: datetime = None,
        method: int = 3  # MWL varsayılan
    ) -> Optional[Dict]:
        """
        Belirli koordinatlar için günlük namaz vakitlerini getirir.

        Args:
            latitude: Enlem
            longitude: Boylam
            date: Tarih (varsayılan: bugün)
            method: Hesaplama metodu (varsayılan: 3 - MWL)

        Returns:
            {
                'success': True/False,
                'latitude': float,
                'longitude': float,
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
        date = date or datetime.now()

        try:
            # Aladhan API endpoint'i (günlük)
            url = f"{cls.BASE_URL}/timings/{int(date.timestamp())}"

            params = {
                'latitude': latitude,
                'longitude': longitude,
                'method': method
            }

            logger.info(
                f"Fetching daily prayer times from Aladhan API: "
                f"lat={latitude}, lon={longitude}, date={date.date()}, method={method}"
            )

            response = requests.get(url, params=params, timeout=cls.TIMEOUT)
            response.raise_for_status()

            data = response.json()

            if data.get('code') != 200:
                return {
                    'success': False,
                    'error': f"API returned error code: {data.get('code')}"
                }

            timings = data.get('data', {}).get('timings', {})

            # Vakitleri temizle (timezone bilgisini kaldır)
            def clean_time(time_str):
                """Saat bilgisini temizle: '05:30 (GMT+3)' -> '05:30'"""
                return time_str.split(' ')[0] if time_str else ''

            return {
                'success': True,
                'latitude': latitude,
                'longitude': longitude,
                'date': date.strftime('%Y-%m-%d'),
                'prayer_time': {
                    'fajr': clean_time(timings.get('Fajr', '')),
                    'sunrise': clean_time(timings.get('Sunrise', '')),
                    'dhuhr': clean_time(timings.get('Dhuhr', '')),
                    'asr': clean_time(timings.get('Asr', '')),
                    'maghrib': clean_time(timings.get('Maghrib', '')),
                    'isha': clean_time(timings.get('Isha', ''))
                }
            }

        except requests.RequestException as e:
            logger.error(f"Aladhan API request failed: {e}")
            return {
                'success': False,
                'error': f'API request failed: {str(e)}'
            }
        except Exception as e:
            logger.error(f"Unexpected error fetching prayer times: {e}")
            return {
                'success': False,
                'error': f'Unexpected error: {str(e)}'
            }

    @classmethod
    def get_city_coordinates(cls, city_name: str, country_name: str = None) -> Optional[Dict]:
        """
        Şehir adından koordinat bilgisini getirir.

        Args:
            city_name: Şehir adı
            country_name: Ülke adı (opsiyonel)

        Returns:
            {
                'success': True/False,
                'city': str,
                'country': str,
                'latitude': float,
                'longitude': float,
                'error': str (eğer hata varsa)
            }
        """
        try:
            url = f"{cls.BASE_URL}/addressToTiming"

            address = city_name
            if country_name:
                address = f"{city_name}, {country_name}"

            params = {
                'address': address
            }

            logger.info(f"Fetching coordinates from Aladhan API: address={address}")

            response = requests.get(url, params=params, timeout=cls.TIMEOUT)
            response.raise_for_status()

            data = response.json()

            if data.get('code') != 200:
                return {
                    'success': False,
                    'error': f"API returned error code: {data.get('code')}"
                }

            meta = data.get('data', {}).get('meta', {})

            return {
                'success': True,
                'city': city_name,
                'country': country_name or '',
                'latitude': float(meta.get('latitude', 0)),
                'longitude': float(meta.get('longitude', 0))
            }

        except requests.RequestException as e:
            logger.error(f"Aladhan API request failed: {e}")
            return {
                'success': False,
                'error': f'API request failed: {str(e)}'
            }
        except Exception as e:
            logger.error(f"Unexpected error fetching coordinates: {e}")
            return {
                'success': False,
                'error': f'Unexpected error: {str(e)}'
            }
