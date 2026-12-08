const CACHE='v2';
const ASSETS=['./','./index.html','./manifest.webmanifest','./icon-192.png','./icon-512.png'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(CACHE).then(c=>c.addAll(ASSETS)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==CACHE).map(x=>caches.delete(x)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{
  if(e.request.method!=='GET')return;
  const isHTML=e.request.headers.get('accept')?.includes('text/html')||e.request.url.endsWith('.html')||e.request.url.endsWith('/');
  if(isHTML){
    // network-first para HTML: siempre versión fresca si hay internet
    e.respondWith(fetch(e.request).then(res=>{
      if(res.ok){const cl=res.clone();caches.open(CACHE).then(c=>c.put(e.request,cl))}
      return res;
    }).catch(()=>caches.match(e.request).then(r=>r||caches.match('./index.html'))));
  }else{
    e.respondWith(caches.match(e.request).then(r=>r||fetch(e.request).then(res=>{
      if(res.ok&&new URL(e.request.url).origin===location.origin){const cl=res.clone();caches.open(CACHE).then(c=>c.put(e.request,cl))}
      return res}).catch(()=>caches.match('./index.html'))));
  }
});
