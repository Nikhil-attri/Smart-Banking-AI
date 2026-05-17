const CACHE = 'smartbank-v1'
const OFFLINE_URLS = ['/', '/index.html']

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(OFFLINE_URLS)))
})

self.addEventListener('fetch', (e) => {
  if (e.request.url.includes('/api/')) return
  e.respondWith(
    caches.match(e.request).then((cached) => cached || fetch(e.request).catch(() => caches.match('/index.html'))),
  )
})

self.addEventListener('push', (e) => {
  const data = e.data?.json() ?? { title: 'SmartBank', body: 'New notification' }
  e.waitUntil(self.registration.showNotification(data.title, { body: data.body }))
})
