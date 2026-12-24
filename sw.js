// Opens the newest version when the website answers quickly, and the saved copy when it does not.
// A download that is slow, cut short or not the app never replaces the saved copy.
const CACHE = 'clearline-files';
const PAGE = new URL('./', self.registration.scope).href;
const EXTRAS = ['./manifest.webmanifest', './favicon.ico', './icons/icon-32.png', './icons/icon-192.png', './icons/icon-256.png', './icons/icon-512.png', './icons/apple-touch-icon.png'];
const WAIT = 2500;

// The page is kept only when all of it arrived and it really is the app, not a Wi-Fi sign-in page
async function newPage() {
  const reply = await fetch(PAGE, { cache: 'no-cache' });
  const text = await reply.text();
  if (!reply.ok || !text.includes('const APP_VERSION =') || !text.trimEnd().endsWith('</html>')) throw new Error('Not the app');
  const make = () => new Response(text, { headers: { 'Content-Type': 'text/html; charset=utf-8' } });
  await (await caches.open(CACHE)).put(PAGE, make());
  return make();
}

self.addEventListener('install', event => {
  event.waitUntil((async () => {
    await newPage();
    const cache = await caches.open(CACHE);
    // A missing picture must not stop offline use
    await Promise.allSettled(EXTRAS.map(f => cache.add(new Request(f, { cache: 'reload' }))));
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', event => event.waitUntil(self.clients.claim()));

self.addEventListener('fetch', event => {
  const { request } = event, address = request.url.split(/[?#]/)[0];
  if (request.method !== 'GET' || new URL(address).origin !== location.origin) return;
  const isPage = address === PAGE || address === PAGE + 'index.html';

  if (isPage) {
    const fresh = newPage();
    event.waitUntil(fresh.catch(() => {}));
    event.respondWith((async () => {
      const saved = await (await caches.open(CACHE)).match(PAGE);
      // The app itself asking for the newest version, or a first visit: wait for the website
      if (!saved || request.mode !== 'navigate') return fresh.catch(() => fetch(request));
      return Promise.race([fresh.catch(() => saved), new Promise(done => setTimeout(done, navigator.onLine ? WAIT : 0, saved))]);
    })());
    return;
  }

  event.respondWith((async () => {
    const cache = await caches.open(CACHE);
    try {
      const reply = await fetch(request);
      if (reply.ok && reply.status === 200 && !reply.redirected) event.waitUntil(cache.put(address, reply.clone()).catch(() => {}));
      return reply;
    } catch (error) {
      const saved = await cache.match(address);
      if (saved) return saved;
      throw error;
    }
  })());
});
