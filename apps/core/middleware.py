class EnsureSessionMiddleware:
    """
    Her ziyarette session'in var olmasini garanti eder.

    Django normalde session'a veri yazilmadikca session olusturmaz ve
    cookie set etmez. Bu middleware ilk ziyarette session'i baslatir,
    boylece kullanici tarayiciyi kapatip actiktan sonra bile tanilanir.

    MIDDLEWARE sirasinda SessionMiddleware'den SONRA gelmeli.
    """

    SKIP_PREFIXES = (
        '/static/',
        '/media/',
        '/favicon',
        '/manifest.json',
        '/serviceworker.js',
        '/robots.txt',
        '/admin/',
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path

        if not any(path.startswith(p) for p in self.SKIP_PREFIXES):
            if not request.session.session_key:
                request.session['_session_init'] = True

        response = self.get_response(request)
        return response
