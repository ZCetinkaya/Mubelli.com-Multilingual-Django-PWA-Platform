from django.core.management.base import BaseCommand
from datetime import timedelta, date
from django.utils import timezone

from apps.core.models.userpreferences import UserPreferences
from apps.core.models.gunluk import DailyContent
from apps.giris.models import PrayerTime


class Command(BaseCommand):
    help = 'Veritabanı temizliği yapar: eski kayıtları siler'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Silme işlemi yapmadan kaç kayıt silineceğini gösterir',
        )
        parser.add_argument(
            '--prefs-days',
            type=int,
            default=7,
            help='UserPreferences için inaktif gün sayısı (varsayılan: 7)',
        )
        parser.add_argument(
            '--prayer-days',
            type=int,
            default=2,
            help='PrayerTime için geçmiş gün sayısı (varsayılan: 2)',
        )
        parser.add_argument(
            '--daily-days',
            type=int,
            default=1,
            help='DailyContent için geçmiş gün sayısı (varsayılan: 1)',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']

        self.stdout.write(self.style.WARNING('Database cleanup starting...'))

        if dry_run:
            self.stdout.write(self.style.NOTICE('DRY RUN mode - no deletion will be performed'))

        # 1. UserPreferences Cleanup
        prefs_days = options['prefs_days']
        threshold_prefs = timezone.now() - timedelta(days=prefs_days)
        if dry_run:
            count = UserPreferences.objects.filter(last_active__lt=threshold_prefs).count()
            self.stdout.write(f'  UserPreferences: {count} records to delete ({prefs_days} days inactive)')
        else:
            deleted = UserPreferences.cleanup_inactive(days=prefs_days)
            self.stdout.write(self.style.SUCCESS(f'  UserPreferences: {deleted} records deleted'))

        # 2. PrayerTime Cleanup
        prayer_days = options['prayer_days']
        threshold_prayer = date.today() - timedelta(days=prayer_days)
        if dry_run:
            count = PrayerTime.objects.filter(date__lt=threshold_prayer).count()
            self.stdout.write(f'  PrayerTime: {count} records to delete (older than {prayer_days} days)')
        else:
            deleted = PrayerTime.cleanup_old_records(days=prayer_days)
            self.stdout.write(self.style.SUCCESS(f'  PrayerTime: {deleted} records deleted'))

        # 3. DailyContent Cleanup
        daily_days = options['daily_days']
        threshold_daily = date.today() - timedelta(days=daily_days)
        if dry_run:
            count = DailyContent.objects.filter(date__lt=threshold_daily).count()
            self.stdout.write(f'  DailyContent: {count} records to delete (older than {daily_days} days)')
        else:
            deleted = DailyContent.cleanup_old_content(days=daily_days)
            self.stdout.write(self.style.SUCCESS(f'  DailyContent: {deleted} records deleted'))

        self.stdout.write(self.style.SUCCESS('Cleanup completed!'))
