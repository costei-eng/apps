"""Erzeugt das öffentliche Bordbuch aus der privaten Quelle.

Aufruf:  python3 tools/bordbuch_sync.py <Ordner der privaten Quelle> [--test]
Quelle:  index.html, data/historie.json, data/oeffentlich.json (Freigaben), img/ (nur neue Bilder)

Regeln:
- <!--privat--> ... <!--/privat-->  und  /*privat*/ ... /*/privat*/   fallen weg
- <!--oeffentlich ... -->           und  /*oeffentlich ... */         erscheinen nur öffentlich
- Historie: nur Einträge mit "oeffentlich": true (Text wie er ist) oder "oeffentlich": "neutraler Text"
- Beträge und Beleg-Links der Historie werden nie übernommen
- Danach Sperre: nicht freigegebene Bilder, Links, Namen, Beträge usw. brechen ab. Es wird nichts geschrieben.
"""
import datetime, json, os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZIEL = os.path.join(ROOT, "bordbuch")

MUSTER = {
    "Betrag": r"(?:CHF|Fr\.|EUR|€)\s*~?\d|\d\s*(?:CHF|EUR|€)",
    "Mailadresse": r"[\w.+-]+@[\w-]+\.\w{2,}",
    "Telefon": r"(?:\+|00)4[19][\s\d]{9,}|\b0\d{2}[ /]\d{3}[ ]\d{2}[ ]\d{2}\b",
    "Kontrollschild": r"\b(?:ZH|BE|GR|AG|SG|TG|LU|ZG|SZ)[ \u00b7-]{1,3}\d{1,3}[ ']?\d{3}\b",
    "Fahrgestellnummer": r"\b(?=[A-Z0-9]*\d{5})(?=[A-Z0-9]*[A-Z]{3})[A-HJ-NPR-Z0-9]{17}\b",
    "Freigabelink": r"1drv\.ms|authkey=|[?&]e=\w",
    "Markierung übrig": r"/?privat\s*(?:-->|\*/)|(?:<!--|/\*)\s*/?\s*(?:privat|oeffentlich)",
}


def paare(s):
    """Markierungen müssen sich streng abwechseln (auf, zu, auf, zu)."""
    for auf, zu in (("<!--privat-->", "<!--/privat-->"), ("/*privat*/", "/*/privat*/")):
        folge = re.findall(re.escape(auf) + "|" + re.escape(zu), s)
        if folge != [auf, zu] * (len(folge) // 2):
            sys.exit(f"ABBRUCH, nichts geschrieben: {auf} und {zu} passen nicht zusammen")


def filtern(s):
    paare(s)
    s = re.sub(r"[ \t]*<!--privat-->.*?<!--/privat-->\n?", "", s, flags=re.S)
    s = re.sub(r"/\*privat\*/.*?/\*/privat\*/", "", s, flags=re.S)
    s = re.sub(r"<!--oeffentlich (.*?)-->", r"\1", s, flags=re.S)
    s = re.sub(r"/\*oeffentlich (.*?)\*/", r"\1", s, flags=re.S)
    alt = [None]

    def band(m):  # Abschnitte wieder abwechselnd einfärben
        ist = " alt" in m.group(2)
        alt[0] = ist if alt[0] is None else not alt[0]
        return m.group(1) + ("band alt" if alt[0] else "band") + '"'
    return re.sub(r'(<(?:section|footer) class=")(band(?: alt)?)"', band, s)


def historie(eintraege):
    neu, zurueck = [], []
    for e in eintraege:
        o = e.get("oeffentlich")
        if o is True or (isinstance(o, str) and o.strip()):
            neu.append({"datum": e["datum"], "bereich": e["bereich"],
                        "text": e["text"] if o is True else o, "kosten": ""})
        elif o is None:
            zurueck.append(e)
    return neu, zurueck


def pruefen(html, hist, frei, quelle):
    fehler, alles = [], html + "\n" + hist
    for name, m in MUSTER.items():
        for t in sorted({x.group(0) for x in re.finditer(m, alles)}):
            fehler.append(f"{name}: {t!r}")
    for w in frei["sperrwoerter"]:
        if w.lower() in alles.lower():
            fehler.append(f"Sperrwort: {w!r}")
    for l in sorted(set(re.findall(r"https?://[^\s\"'<>]*(?:onedrive|sharepoint|claude\.ai)[^\s\"'<>]*", alles))):
        if l.replace("&amp;", "&") not in frei["links"]:
            fehler.append(f"Link nicht freigegeben: {l}")
    bilder = sorted(set(re.findall(r"img/[\w.-]+", html)))
    for b in bilder:
        if b[4:] not in frei["bilder"]:
            fehler.append(f"Bild nicht freigegeben: {b}")
        elif not any(os.path.exists(os.path.join(d, b)) for d in (quelle, ZIEL)):
            fehler.append(f"Bilddatei fehlt: {b}")
    return fehler, bilder


def main():
    quelle, test = sys.argv[1], "--test" in sys.argv
    lies = lambda *p: open(os.path.join(quelle, *p), encoding="utf-8").read()
    frei = json.loads(lies("data", "oeffentlich.json"))
    if not frei.get("sperrwoerter"):
        sys.exit("ABBRUCH: Sperrwörter fehlen in data/oeffentlich.json")
    html = filtern(lies("index.html"))
    neu, zurueck = historie(json.loads(lies("data", "historie.json")))
    hist = json.dumps(neu, ensure_ascii=False, indent=1)
    fehler, bilder = pruefen(html, hist, frei, quelle)
    for e in zurueck:
        print("Hinweis, noch ohne Freigabe (bleibt privat):", e["datum"], e["text"][:70])
    if fehler:
        sys.exit("ABBRUCH, nichts geschrieben:\n- " + "\n- ".join(fehler))
    print(f"Prüfung ok: {len(neu)} Einträge, {len(bilder)} Bilder")
    if test:
        return
    open(os.path.join(ZIEL, "index.html"), "w", encoding="utf-8").write(html)
    open(os.path.join(ZIEL, "data", "historie.json"), "w", encoding="utf-8").write(hist)
    for b in bilder:
        if os.path.exists(os.path.join(quelle, b)):
            shutil.copyfile(os.path.join(quelle, b), os.path.join(ZIEL, b))
    for f in os.listdir(os.path.join(ZIEL, "img")):
        if "img/" + f not in bilder:
            os.remove(os.path.join(ZIEL, "img", f))
    p = os.path.join(ROOT, "tools", "build.py")
    s = open(p, encoding="utf-8").read()
    v = datetime.datetime.now().strftime("%Y-%m-%d-%H%M%S")
    open(p, "w", encoding="utf-8").write(re.sub(r'VERSION = "[^"]*"', f'VERSION = "{v}"', s, count=1))
    subprocess.run([sys.executable, p], check=True)


if __name__ == "__main__":
    main()
