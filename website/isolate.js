// Lets the app use several processor cores. Browsers allow that only on a page that comes with
// these headers, which GitHub Pages cannot send, so this adds them. It also stops the browser from
// keeping a second copy of each model, which deleting the model would leave behind. It keeps nothing.
const ADDED = { 'Cross-Origin-Opener-Policy': 'same-origin', 'Cross-Origin-Embedder-Policy': 'require-corp', 'Cross-Origin-Resource-Policy': 'same-origin' };

addEventListener('install', () => skipWaiting());
addEventListener('activate', e => e.waitUntil(clients.claim()));
addEventListener('fetch', e => {
  if (/(^|\.)(huggingface\.co|hf\.co)$/.test(new URL(e.request.url).hostname)) return e.respondWith(fetch(e.request, { cache: 'no-store' }));
  if (!['app/', 'lib/'].some(part => e.request.url.startsWith(registration.scope + part))) return;
  e.respondWith(fetch(e.request).then(reply => {
    if (!reply.status) return reply;  // Sent on to another address.
    const headers = new Headers(reply.headers);
    for (const name in ADDED) headers.set(name, ADDED[name]);
    return new Response(reply.body, { status: reply.status, statusText: reply.statusText, headers });
  }));
});
