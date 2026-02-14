from apps.core.models.userpreferences import UserPreferences
from apps.core.models.userpreferences import get_default_notification_settings
import logging

logger = logging.getLogger(__name__)


class EmptyPrefs:
    """UserPreferences yokken kullanılan boş tercihler objesi."""
    session_id = None
    stored_cities = {}
    bookmarks = {}
    favorites = {}
    font_sizes = {}
    font_families = {}
    translations = {}
    notification_settings = get_default_notification_settings()

    def save(self):
        pass

    def update_pref(self, *args, **kwargs):
        pass

    def clear_cities(self):
        pass

    def get_last_city_data(self):
        return None


_empty_prefs = EmptyPrefs()


def _get_session_key(request):
    """Session key döndürür, yoksa None."""
    return request.session.session_key


def get_user_prefs(request):
    """
    SADECE OKUMA - UserPreferences varsa döndürür, yoksa boş obje döndürür.
    Kesinlikle yeni kayıt OLUŞTURMAZ.

    Kullanım: Sayfa görüntüleme, context processor, veri okuma.
    """
    session_key = _get_session_key(request)

    if not session_key:
        return _empty_prefs

    try:
        return UserPreferences.objects.get(session_id=session_key)
    except UserPreferences.DoesNotExist:
        return _empty_prefs


def get_or_create_user_prefs(request):
    """
    YAZMA - UserPreferences yoksa oluşturur.

    Kullanım: Kullanıcı bir ayar kaydettiğinde (şehir, font, favori, okudum vs.)
    """
    session = request.session

    if not session.session_key:
        session['_initialized'] = True
        session.save()

    session_key = session.session_key
    if not session_key:
        return _empty_prefs

    prefs, created = UserPreferences.objects.get_or_create(
        session_id=session_key
    )

    if created:
        path = getattr(request, 'path', 'unknown')
        logger.warning(f"YENİ UserPreferences: {session_key[:8]}... URL: {path}")

    return prefs
