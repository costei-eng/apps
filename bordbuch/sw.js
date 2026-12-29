// Offline-Cache: erst Netz (immer aktuell), sonst Kopie aus dem Cache.
const C='bordbuch-2026-12-29-202430';
const PRE=["./", "./index.html", "./manifest.webmanifest", "./icons/icon-192.png", "./theme.css", "../theme/aava.css", "./data/historie.json", "./img/camper-aussen.jpg", "./img/camper-front.jpg", "./img/camper-seite.jpg", "./img/camper.jpg", "./img/cockpit.jpg", "./img/gesamtsystem.jpg", "./img/innen-bad.jpg", "./img/innen-bett.jpg", "./img/innen-kueche.jpg", "./img/innen-kuehlschrank.jpg", "./img/innen-sitzgruppe.jpg", "./img/innen-waschtisch.jpg", "./img/innen-wohnraum.jpg", "./img/luftfilter.jpg", "./img/motorraum-front.jpg", "./img/motorraum-seite.jpg", "./img/schema-neu.jpg"];
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(PRE)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith('bordbuch-')&&x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET')return;
 e.respondWith(fetch(r).then(res=>{if(res.ok&&(r.url.startsWith(self.location.origin)||r.url.includes('fonts.g'))){const cp=res.clone();caches.open(C).then(c=>c.put(r,cp))}return res}).catch(()=>caches.match(r,{ignoreSearch:true}).then(m=>m||caches.match('./'))))});
