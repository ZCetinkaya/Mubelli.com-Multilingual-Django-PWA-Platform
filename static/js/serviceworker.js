// Mübelli PWA Service Worker v3 - Session fix
const CACHE_NAME = 'mubelli-v3';
const OFFLINE_URL = '/offline/';

// Cache'lenecek statik dosyalar
// NOT: HTML sayfalarını ('/' gibi) cache'leme - session sorunlarına yol açar!
const STATIC_CACHE_URLS = [
    '/offline/',
    'https://cdn.tailwindcss.com',
    'https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css',
    'https://fonts.googleapis.com/css2?family=Amiri:wght@400;700&family=Inter:wght@300;400;600;800&display=swap'
];

// Ezan sesleri cache
const AUDIO_CACHE_NAME = 'mubelli-audio-v1';
const AUDIO_URLS = [
    '/static/sounds/ezan1.mp3',
    '/static/sounds/ezan2.mp3',
    '/static/sounds/ezan3.mp3',
    '/static/sounds/ezan4.mp3',
    '/static/sounds/ezan5.mp3',
    '/static/sounds/ezan6.mp3',
    '/static/sounds/ezan7.mp3',
    '/static/sounds/ezan8.mp3'
];

// Install event - cache static files and audio
self.addEventListener('install', event => {
    event.waitUntil(
        Promise.all([
            // Static dosyalari cache'le
            caches.open(CACHE_NAME)
                .then(cache => {
                    console.log('Static cache acildi');
                    return cache.addAll(STATIC_CACHE_URLS);
                }),
            // Audio dosyalarini cache'le
            caches.open(AUDIO_CACHE_NAME)
                .then(cache => {
                    console.log('Audio cache acildi');
                    return Promise.all(
                        AUDIO_URLS.map(url =>
                            cache.add(url).catch(err => console.log('Audio cache hatasi:', url, err))
                        )
                    );
                })
        ]).catch(err => {
            console.log('Cache hatasi:', err);
        })
    );
    self.skipWaiting();
});

// Activate event - clean old caches
self.addEventListener('activate', event => {
    const cacheWhitelist = [CACHE_NAME, AUDIO_CACHE_NAME];

    event.waitUntil(
        caches.keys().then(cacheNames => {
            return Promise.all(
                cacheNames.map(cacheName => {
                    if (!cacheWhitelist.includes(cacheName)) {
                        console.log('Eski cache siliniyor:', cacheName);
                        return caches.delete(cacheName);
                    }
                })
            );
        })
    );
    self.clients.claim();
});

// Fetch event - network first, fallback to cache
self.addEventListener('fetch', event => {
    // Skip non-GET requests
    if (event.request.method !== 'GET') {
        return;
    }

    // Skip admin and API requests
    if (event.request.url.includes('/admin/') ||
        event.request.url.includes('/P/') ||
        event.request.url.includes('/api/')) {
        return;
    }

    // HTML sayfa isteklerini (navigate) DOĞRUDAN network'e yönlendir
    // Bu session cookie'lerinin düzgün çalışmasını sağlar
    if (event.request.mode === 'navigate') {
        event.respondWith(
            fetch(event.request, { credentials: 'same-origin' })
                .catch(() => caches.match(OFFLINE_URL))
        );
        return;
    }

    // Audio dosyalari icin ozel cache stratejisi
    if (event.request.url.includes('/static/sounds/')) {
        event.respondWith(
            caches.open(AUDIO_CACHE_NAME).then(cache => {
                return cache.match(event.request).then(cachedResponse => {
                    if (cachedResponse) {
                        return cachedResponse;
                    }
                    return fetch(event.request).then(response => {
                        cache.put(event.request, response.clone());
                        return response;
                    });
                });
            })
        );
        return;
    }

    // Statik dosyalar (CSS, JS, images) için cache stratejisi
    event.respondWith(
        fetch(event.request, { credentials: 'same-origin' })
            .then(response => {
                // Sadece statik dosyaları cache'le (HTML hariç)
                const contentType = response.headers.get('content-type') || '';
                const isStaticAsset = contentType.includes('css') ||
                                      contentType.includes('javascript') ||
                                      contentType.includes('image') ||
                                      contentType.includes('font') ||
                                      event.request.url.includes('/static/');

                if (response.status === 200 && isStaticAsset) {
                    const responseClone = response.clone();
                    caches.open(CACHE_NAME)
                        .then(cache => {
                            cache.put(event.request, responseClone);
                        });
                }

                return response;
            })
            .catch(() => {
                return caches.match(event.request)
                    .then(cachedResponse => {
                        if (cachedResponse) {
                            return cachedResponse;
                        }

                        return new Response('Cevrimdisi icerik bulunamadi', {
                            status: 503,
                            statusText: 'Service Unavailable'
                        });
                    });
            })
    );
});

// Background sync for read/favorite actions
self.addEventListener('sync', event => {
    if (event.tag === 'sync-preferences') {
        event.waitUntil(syncPreferences());
    }
});

async function syncPreferences() {
    console.log('Tercihler senkronize ediliyor...');
}

// Push notification handler - Namaz vakti bildirimleri
self.addEventListener('push', event => {
    if (!event.data) return;

    let data;
    try {
        data = event.data.json();
    } catch (e) {
        data = { title: 'Mubelli', body: event.data.text() };
    }

    const options = {
        body: data.body || '',
        icon: '/static/icons/icon-192x192.png',
        badge: '/static/icons/icon-72x72.png',
        vibrate: [200, 100, 200, 100, 200],
        tag: data.tag || 'mubelli-notification',
        renotify: true,
        requireInteraction: data.requireInteraction || false,
        silent: false,
        data: {
            url: data.url || '/',
            playSound: data.playSound || false,
            soundType: data.soundType || 'notification',
            vakitKey: data.vakitKey || null
        },
        actions: data.actions || [
            { action: 'open', title: 'Ac' },
            { action: 'dismiss', title: 'Kapat' }
        ]
    };

    event.waitUntil(
        self.registration.showNotification(data.title || 'Mubelli', options)
            .then(() => {
                // Ses calmasi gerekiyorsa client'lara mesaj gonder
                if (data.playSound) {
                    return self.clients.matchAll({ type: 'window', includeUncontrolled: true })
                        .then(clients => {
                            clients.forEach(client => {
                                client.postMessage({
                                    type: 'PLAY_SOUND',
                                    soundType: data.soundType,
                                    vakitKey: data.vakitKey
                                });
                            });
                        });
                }
            })
    );
});

// Notification click handler
self.addEventListener('notificationclick', event => {
    const notification = event.notification;
    const action = event.action;
    const data = notification.data || {};

    notification.close();

    if (action === 'dismiss') {
        return;
    }

    event.waitUntil(
        self.clients.matchAll({ type: 'window', includeUncontrolled: true })
            .then(clientList => {
                // Acik bir pencere varsa onu fokusla
                for (const client of clientList) {
                    if (client.url.includes(self.location.origin) && 'focus' in client) {
                        client.focus();
                        if (data.url && data.url !== '/') {
                            client.navigate(data.url);
                        }
                        return;
                    }
                }
                // Yoksa yeni pencere ac
                if (self.clients.openWindow) {
                    return self.clients.openWindow(data.url || '/');
                }
            })
    );
});

// Notification close handler
self.addEventListener('notificationclose', event => {
    console.log('Bildirim kapatildi:', event.notification.tag);
});

// Message handler - Client'lardan gelen mesajlari isle
self.addEventListener('message', event => {
    const data = event.data;

    switch (data.type) {
        case 'SKIP_WAITING':
            self.skipWaiting();
            break;

        case 'SCHEDULE_NOTIFICATION':
            // Zamanlanmis bildirim (Periodic Background Sync ile)
            scheduleNotification(data.payload);
            break;

        case 'CACHE_AUDIO':
            // Yeni ses dosyasini cache'le
            cacheAudioFile(data.url);
            break;

        case 'GET_CACHED_AUDIO':
            // Cache'deki ses dosyasini gonder
            getCachedAudio(data.url).then(response => {
                event.ports[0].postMessage({ success: !!response });
            });
            break;
    }
});

// Ses dosyasini cache'le
async function cacheAudioFile(url) {
    try {
        const cache = await caches.open(AUDIO_CACHE_NAME);
        await cache.add(url);
        console.log('Audio cached:', url);
    } catch (err) {
        console.log('Audio cache hatasi:', err);
    }
}

// Cache'den ses dosyasini al
async function getCachedAudio(url) {
    try {
        const cache = await caches.open(AUDIO_CACHE_NAME);
        return await cache.match(url);
    } catch (err) {
        return null;
    }
}

// Zamanlanmis bildirim (simdilik localStorage/IndexedDB ile)
async function scheduleNotification(payload) {
    // Not: Gercek zamanlanmis bildirimler icin sunucu tarafli push gerekir
    // Bu fonksiyon gelecekte Periodic Background Sync ile genisletilebilir
    console.log('Bildirim zamanlandi:', payload);
}

// Periodic Background Sync - Namaz vakitlerini kontrol et
self.addEventListener('periodicsync', event => {
    if (event.tag === 'check-prayer-times') {
        event.waitUntil(checkPrayerTimes());
    }
});

// Namaz vakitlerini kontrol et ve bildirim gonder
async function checkPrayerTimes() {
    try {
        // Client'lardan namaz vakitlerini al
        const clients = await self.clients.matchAll({ type: 'window' });

        if (clients.length > 0) {
            // Aktif client varsa ona mesaj gonder
            clients[0].postMessage({ type: 'CHECK_PRAYER_TIMES' });
        }
    } catch (err) {
        console.log('Namaz vakti kontrolu hatasi:', err);
    }
}
