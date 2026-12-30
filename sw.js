// Offline-Cache: erst Netz (immer aktuell), sonst Kopie aus dem Cache.
const C='apps-start-2026-12-30-110805';
const PRE=["./", "./index.html", "./manifest.webmanifest", "./icons/icon-192.png", "./theme/aava.css", "./bordbuch/icons/icon-192.png", "./kueche/icons/icon-192.png", "./heimkino/icons/icon-192.png", "./hitjahr/icons/icon-192.png"];
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(PRE)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith('apps-start-')&&x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET')return;
 e.respondWith(fetch(r).then(res=>{if(res.ok&&(r.url.startsWith(self.location.origin)||r.url.includes('fonts.g'))){const cp=res.clone();caches.open(C).then(c=>c.put(r,cp))}return res}).catch(()=>caches.match(r,{ignoreSearch:true}).then(m=>m||caches.match('./'))))});
