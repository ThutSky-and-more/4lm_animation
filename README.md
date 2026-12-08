# 4 Länder Mobil · Region in Bewegung

Website mit dem übernommenen visuellen Aufbau von [4laendermobil.com](https://4laendermobil.com/), ergänzt um eine scrollgesteuerte Verkehrsanimation nach dem Prinzip des Watson-Artikels und einen Editor unter `/admin/`. Die ursprüngliche Typografie, Fotos und Seitengestaltung sind lokal enthalten. Keine offizielle Website der Organisation.

Live: https://vierlaendermobiel.netlify.app/ · [Admin einrichten und verwenden](ADMIN_SETUP.md).

## Enthalten

- Startseite, Mission, Über uns, Jobs und Kontakt.
- News, Stellenangebote, bestehende Seitentexte und Bilder über Decap CMS mit Netlify Identity bearbeiten. Der Editor benötigt die einmalige Einrichtung von Identity und Git Gateway im bestehenden Netlify-Projekt und die serverseitig erlaubte Rolle `admin`.
- **Region in Bewegung**: acht Scroll-Kapitel mit feststehender Karte, gleitender Uhrzeit, wechselnden Kartenausschnitten und Fahrzeugbewegungen.
- Freie Karte mit Tageszeit, Wiedergabe/Pause, Tempo, fünf Regionsausschnitten, Zoom, Ziehen, Verkehrsmittel-Filtern und antippbaren Fahrzeugen.
- Übersicht über das **gesamte regionale Netzgebiet**, einschliesslich Hegau, Schaffhausen, Thurgau, St.Gallen, Appenzellerland, Oberschwaben, Allgäu, Vorarlberg und Liechtenstein. Kein reiner Seeufer-Ausschnitt; die rechteckige Kartenauswahl ist keine offizielle Tarifzonengrenze.
- Responsive Navigation und Layouts, Tastaturbedienung, Rücksicht auf reduzierte Bewegung.

## Fahrplandaten

Der mitgelieferte Snapshot gilt für **Dienstag, 8. Dezember 2026**, in Ortszeit Europe/Zurich.

Quellen:

1. Schweizer Fahrplan von **opentransportdata.swiss**, als GTFS von **geOps** aufbereitet. Der direkte Schweizer Download lieferte bei Erstellung HTTP 403; deshalb wurde der öffentliche geOps-Feed verwendet.
2. NVBW: Regierungsbezirk Freiburg.
3. NVBW: Regierungsbezirk Tübingen.

Die genauen Quellen, Feed-Versionen, Zeiträume und Zahlen stehen in [`dist/assets/timetable.meta.json`](dist/assets/timetable.meta.json). Die Karte zeigt Soll-Fahrten; keine Echtzeitdaten und keine GPS-Ortung. Die Positionen und Linien werden zwischen aufeinanderfolgenden Halten **linear interpoliert** und können daher von Strassen und Gleisen abweichen. Die regionalen Quellen enthalten auch Grenzverbindungen, sind aber keine Garantie für jede Linie aller vier Länder. Nicht gelieferte Fahrten werden nicht erfunden. Frequenzbasierte Verkehre ohne individuelle Abfahrtszeiten sind ausgeschlossen. Kalenderausnahmen und Zeiten nach Mitternacht werden beim Import berücksichtigt.

Wiederkehrende Halte- und Zeitmuster werden verlustfrei geteilt. Die JSON-Datei ist zusätzlich gzip-komprimiert (rund 1,8 MB im mitgelieferten Stand). Moderne Browser laden die kleine komprimierte Fassung über `DecompressionStream`; die unkomprimierte Datei dient als Fallback.

## Ansehen und bearbeiten

Die Website wird mit der Python-Standardbibliothek statisch gebaut, ohne Node-Pakete oder API-Key. Der Editor verwendet Netlify Identity und Git Gateway:

```sh
python3 scripts/build.py
python3 -m http.server 8080 --directory dist
```

Danach `http://localhost:8080` öffnen. Nicht direkt als `file://` öffnen, weil die Karte Daten per `fetch` lädt.

- Redaktionsinhalte: `content/`.
- Seitenstruktur: `templates/`, Erzeugung: `scripts/build.py`.
- Gestaltung: lokale Original-Styles in den Templates, `dist/assets/original-layout.css` und `dist/assets/enhancements.css`; Karte: `dist/assets/animation.css`.
- Scrollsteuerung und Kartendarstellung: `dist/assets/map.js`.
- Gemeinsame Navigation: `dist/assets/ui.js`.
- Region und Datenauswahl: `scripts/import_gtfs.py`.

Nach Textänderungen `python3 scripts/build.py` ausführen. Die fertigen Seiten unter `dist/` sind bereits enthalten.

## Netlify

Das Repository in Netlify importieren. Die Datei `netlify.toml` setzt automatisch:

- Build: `python3 scripts/build.py`
- Publish-Verzeichnis: `dist`

Es sind keine Umgebungsvariablen notwendig. Für `/admin/` zusätzlich [die Identity-Einrichtung](ADMIN_SETUP.md) abschliessen.

## GitHub Pages

Unter **Settings → Pages → Build and deployment → Deploy from a branch** den Branch **main** und **/(root)** auswählen. Die Startseite im Repository leitet auf `dist/index.html` weiter; alle Links und Datenpfade funktionieren auch unter dem Repository-Unterpfad. Alternativ kann jeder statische Webserver direkt `dist/` veröffentlichen.

## Fahrplandaten erneuern

```sh
python3 scripts/update_data.py --date 2026-12-08 --refresh
```

Das Skript lädt Schweizer und deutsche Feeds herunter, filtert den Verkehrstag und den regionalen Ausschnitt, und erzeugt beide Datenfassungen sowie Metadaten. Dafür ist nur die Python-Standardbibliothek erforderlich. Bei einem fehlgeschlagenen Download wird der bisherige Snapshot nicht absichtlich durch leere Daten ersetzt. Vor einer Veröffentlichung die Meldungen prüfen und `python3 scripts/validate.py` ausführen.

Ein bereits heruntergeladenes Schweizer GTFS-ZIP kann verwendet werden:

```sh
python3 scripts/update_data.py --date 2026-12-08 --swiss-zip /pfad/zum/schweizer-gtfs.zip
```

Weitere GTFS-Feeds können explizit importiert werden:

```sh
python3 scripts/import_gtfs.py --date 2026-12-08 \
  --feed Schweiz=schweiz.zip --feed Vorarlberg=vorarlberg.zip \
  --feed Deutschland=deutschland.zip
```

Nur Verkehrstage wählen, für die **alle** Feeds gültige Daten besitzen. Ein Import ist eine bewusste Aktualisierung; die Website stellt keine laufende Echtzeit-Verbindung her. Die vollständigen Original-ZIPs werden nicht ins Repository aufgenommen.

## Quellen und Rechte

Logo, Bildmaterial und ursprüngliche Seitengestaltung: Originalwebsite der 4 Länder Mobil GmbH; Rechte verbleiben bei den jeweiligen Rechteinhabern. Lindau: © 4 Länder Mobil GmbH / Achim Mende. Fährmotiv: Jean-Christophe Thieke (2023). Die Original-URLs sind in `dist/assets/original-sources.json` und `dist/assets/sources.json` dokumentiert. Markennamen und Bildmaterial sind nicht als frei lizenziert gekennzeichnet. Lizenztexte für den selbst gehosteten Editor, das Identity-Widget und Inter liegen unter `dist/assets/vendor/`.

Ländergrenzen und Seen: [Natural Earth](https://www.naturalearthdata.com/), Public Domain; Geometrien vereinfacht. Originalquellen und Grenzen der Darstellung sind auch auf `quellen.html` erklärt. Der Entwurf ist mit `noindex` versehen.
