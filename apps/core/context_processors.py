import json
from apps.core.services.user_prefs import get_user_prefs


class EmptyPrefs:
    """Boş tercihler objesi."""
    stored_cities = {}
    bookmarks = {}
    favorites = {}
    font_sizes = {}
    font_families = {}
    translations = {}
    notification_settings = {}


_empty_prefs = EmptyPrefs()

# Bu path'lerde UserPreferences OLUŞTURMA
SKIP_PATHS = (
    '/manifest.json',
    '/serviceworker.js',
    '/offline/',
    '/favicon',
    '/robots.txt',
    '/admin/',
)


def user_prefs_processor(request):
    path = request.path

    # Belirli path'lerde boş obje döndür
    for skip in SKIP_PATHS:
        if path.startswith(skip) or path == skip:
            return {
                'user_prefs': _empty_prefs,
                'user_prefs_notification_json': '{}'
            }

    prefs = get_user_prefs(request)

    return {
        'user_prefs': prefs,
        'user_prefs_notification_json': json.dumps(
            prefs.notification_settings
        )
    }
