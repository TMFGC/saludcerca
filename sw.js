const V='2026-12-29-v2';
const BASE=['./','index.html','datos.js','manifest.json','icon-192.png','icon-512.png',
  'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css','https://unpkg.com/leaflet@1.9.4/dist/leaflet.js',
  'https://unpkg.com/lucide@0.460.0/dist/umd/lucide.min.js'];
self.addEventListener('install',e=>{self.skipWaiting();
  e.waitUntil(caches.open(V).then(c=>Promise.allSettled(BASE.map(u=>c.add(u)))));});
self.addEventListener('activate',e=>e.waitUntil(caches.keys()
  .then(k=>Promise.all(k.filter(x=>x!==V).map(x=>caches.delete(x))))
  .then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{const u=new URL(e.request.url);
  if(e.request.method!=='GET') return;
  if(u.origin===location.origin || /unpkg|tailwindcss|fonts\.g/.test(u.host))
    e.respondWith(fetch(e.request).then(r=>{if(r.ok||r.type==='opaque'){const copia=r.clone();caches.open(V).then(c=>c.put(e.request,copia));}return r;})
      .catch(()=>caches.match(e.request)));
});
