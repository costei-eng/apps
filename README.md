# Bertrams Apps

Installierbare Web-Apps (PWA) für Handy und Mac, Design im aava.ch-Stil.

Start: https://costei-eng.github.io/apps/

| Ordner | App |
|---|---|
| bordbuch | Bordbuch Hymer B654 |
| kueche | Vegane Wochenküche |
| heimkino | Heimkino Eine Taste |
| hitjahr | Hitjahr Musikspiel |

Design ändern: `theme/aava.css` (gemeinsam) bzw. `<app>/theme.css`.
Nach Änderungen: `python3 tools/build.py` (VERSION hochzählen), dann pushen.

**Bordbuch nie direkt hier ändern.** Es wird aus der privaten Quelle erzeugt:
`python3 tools/bordbuch_sync.py <Ordner der Quelle>` (mit `--test` nur prüfen). Das Skript zählt die
Version selbst hoch und bricht ab, sobald etwas nicht Freigegebenes drinsteht.

Keine persönlichen Finanzdaten in dieses Repo – es ist öffentlich.
