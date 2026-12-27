"""Macht aus den App-Ordnern installierbare PWAs: Icons, Manifest, Service Worker,
aava-Design und Leiste «Alle Apps». Mehrfach ausführbar (idempotent).
Aufruf: python3 tools/build.py"""
import json, os, re
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAUPE, SAND, WHITE = (127, 113, 92), (236, 234, 229), (255, 255, 255)
VERSION = "2026-12-27-180213"  # bei jeder Änderung hochzählen -> Apps holen Update

APPS = {
    # ordner: (Name, Kurzname, Kürzel, Beschreibung)
    "bordbuch": ("Bordbuch Hymer B654", "Bordbuch", "Bb", "Wartung, Anleitungen, Historie"),
    "kueche":   ("Vegane Wochenküche", "Küche", "Vk", "Wochenplan und Einkaufsliste"),
    "heimkino": ("Heimkino Eine Taste", "Heimkino", "Hk", "Einrichtung und Störungshilfe"),
    "hitjahr":  ("Hitjahr Musikspiel", "Hitjahr", "Hj", "Musik-Quiz mit Spotify"),
}

def font(size):
    for f in ["/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"]:
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()

def icon(path, text, size, maskable=False):
    img = Image.new("RGB", (size, size), TAUPE)
    d = ImageDraw.Draw(img)
    pad = int(size * (0.2 if maskable else 0.08))
    d.rectangle([pad, pad, size - pad - 1, size - pad - 1], outline=SAND, width=max(2, size // 64))
    f = font(int(size * (0.34 if maskable else 0.42)))
    w, h = d.textbbox((0, 0), text, font=f)[2:]
    d.text(((size - w) / 2, (size - h) / 2 - size * 0.04), text, font=f, fill=WHITE)
    img.save(path)

def make_icons(folder, text):
    os.makedirs(os.path.join(folder, "icons"), exist_ok=True)
    icon(os.path.join(folder, "icons/icon-192.png"), text, 192)
    icon(os.path.join(folder, "icons/icon-512.png"), text, 512)
    icon(os.path.join(folder, "icons/maskable-512.png"), text, 512, maskable=True)
    icon(os.path.join(folder, "icons/apple-180.png"), text, 180)

def manifest(folder, name, short, desc, start="./"):
    m = {"name": name, "short_name": short, "description": desc, "id": start, "start_url": start,
         "scope": "./", "display": "standalone", "background_color": "#f4f4f5", "theme_color": "#7f715c",
         "lang": "de-CH", "icons": [
             {"src": "icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
             {"src": "icons/icon-512.png", "sizes": "512x512", "type": "image/png"},
             {"src": "icons/maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}]}
    json.dump(m, open(os.path.join(folder, "manifest.webmanifest"), "w"), ensure_ascii=False, indent=1)

SW = """// Offline-Cache: erst Netz (immer aktuell), sonst Kopie aus dem Cache.
const C='%s-%s';
const PRE=%s;
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(PRE)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith('%s-')&&x!==C).map(x=>caches.delete(x)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET')return;
 e.respondWith(fetch(r).then(res=>{if(res.ok&&(r.url.startsWith(self.location.origin)||r.url.includes('fonts.g'))){const cp=res.clone();caches.open(C).then(c=>c.put(r,cp))}return res}).catch(()=>caches.match(r,{ignoreSearch:true}).then(m=>m||caches.match('./'))))});
"""

def sw(folder, key, extra=()):
    pre = ["./", "./index.html", "./manifest.webmanifest", "./icons/icon-192.png"] + list(extra)
    open(os.path.join(folder, "sw.js"), "w").write(SW % (key, VERSION, json.dumps(pre), key))

HEAD = """<!--pwa-->
<link rel="manifest" href="manifest.webmanifest">
<meta name="theme-color" content="#7f715c">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="%s">
<link rel="apple-touch-icon" href="icons/apple-180.png">
<link rel="icon" href="icons/icon-192.png">
<link rel="stylesheet" href="../theme/aava.css">
<!--/pwa-->"""
TAIL = """<!--pwa-->
<link rel="stylesheet" href="../theme/aava.css"><link rel="stylesheet" href="theme.css?v=%s">
<script>if('serviceWorker'in navigator)addEventListener('load',()=>navigator.serviceWorker.register('sw.js'));</script>
<!--/pwa-->"""
BAR = '<!--pwa--><div class="aa-bar"><a href="../">‹ Alle Apps</a><b>%s</b></div><!--/pwa-->'

def inject(folder, short):
    p = os.path.join(folder, "index.html")
    s = open(p, encoding="utf-8").read()
    s = re.sub(r"\s*<!--pwa-->.*?<!--/pwa-->", "", s, flags=re.S)  # alte Einspritzung weg
    s = s.replace("</head>", HEAD % short + "\n</head>", 1)
    s = re.sub(r"(<body[^>]*>)", lambda m: m.group(1) + BAR % short, s, count=1)
    i = s.rfind("</body>")
    s = s[:i] + TAIL % VERSION + "\n" + s[i:] if i >= 0 else s + TAIL % VERSION
    open(p, "w", encoding="utf-8").write(s)

for key, (name, short, txt, desc) in APPS.items():
    f = os.path.join(ROOT, key)
    make_icons(f, txt)
    manifest(f, name, short, desc)
    extra = ["./theme.css", "../theme/aava.css"]
    if key == "bordbuch":
        extra += ["./data/historie.json"] + ["./img/" + x for x in sorted(os.listdir(os.path.join(f, "img")))]
    sw(f, key, extra)
    inject(f, short)

# Startseite
make_icons(ROOT, "Apps")
manifest(ROOT, "Bertrams Apps", "Apps", "Alle eigenen Apps")
sw(ROOT, "apps-start", ["./theme/aava.css"] + [f"./{k}/icons/icon-192.png" for k in APPS])
print("ok", VERSION)
