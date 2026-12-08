# Website verwalten

Editor: https://vierlaendermobiel.netlify.app/admin/

## Einmalig im bestehenden Netlify-Projekt

1. Das Projekt **vierlaendermobiel** öffnen. Es muss mit `ThutSky-and-more/4lm_animation`, Branch `main`, verbunden sein. Build-Befehl: `python3 scripts/build.py`, Publish-Verzeichnis: `dist`.
2. **Identity** aktivieren und die Registrierung auf **Invite only** stellen.
3. Unter **Identity → Services → Git Gateway** Git Gateway aktivieren. Unter **Roles** ausschliesslich `admin` als erlaubte Rolle eintragen. Damit wird der Schreibzugriff auch auf dem Server beschränkt.
4. Den gewünschten Redaktor über Identity einladen und dem Identity-Benutzer die Rolle `admin` zuweisen. Die Rolle muss in `app_metadata.roles` stehen, nicht in frei bearbeitbaren Profilangaben.
5. Die Einladung annehmen, ein Identity-Passwort setzen und `/admin/` öffnen. Falls eine Rolle nachträglich geändert wird, abmelden und erneut anmelden.

Die Anmeldung beim Netlify-Dashboard über Google ist unabhängig vom Identity-Konto dieser Website. Eine Anmeldung im Dashboard gibt noch keinen Editor-Zugriff. Es werden keine Netlify- oder GitHub-Tokens im Quellcode benötigt.

Netlify dokumentiert Git Gateway inzwischen als veraltet. Diese Implementierung verwendet es, weil die Anmeldung ausdrücklich über Netlify Identity gewünscht ist. Die Aktivierung muss im Projekt verfügbar und erfolgreich sein; der Editor zeigt verständliche Hinweise, solange Identity, Git Gateway oder die Rolle fehlen.

Offizielle Anleitungen: [Identity](https://docs.netlify.com/manage/security/secure-access-to-sites/identity/get-started/) · [Git Gateway und erlaubte Rollen](https://docs.netlify.com/manage/security/secure-access-to-sites/git-gateway/).

## Inhalte bearbeiten

- **News:** Titel, Datum, Kurztext, Bild, Inhalt und optional einen externen Link bearbeiten. Die neueste veröffentlichte Meldung mit «Auf der Startseite zeigen» erscheint im bestehenden News-Feld. Alle Meldungen stehen unter `/news/`. Ein leerer externer Link öffnet die eigene Detailseite. Das ursprüngliche News-Motiv enthält Text im Bild: Ein neuer Titel erhält deshalb eine separate Textdarstellung.
- **Jobs:** Stellen mit Pensum, Arbeitsort, Stellenantritt und Beschreibung anlegen. Optional einen Bewerbungslink angeben; sonst wird die E-Mail-Adresse verwendet. «Stelle ist offen» deaktivieren, um eine Ausschreibung samt Detailseite zu entfernen.
- **Seiten bearbeiten:** Die vorhandenen Textbereiche der fünf Hauptseiten ändern. Ihre Struktur bleibt durch feste Bereichskennungen erhalten.
- **Bilder und Logo:** Ein vorhandenes Motiv auswählen oder ein neues Bild hochladen und den Alternativtext bearbeiten. Gemeinsam verwendete Motive werden auf allen betreffenden Seiten ersetzt. News-Bilder werden direkt im jeweiligen News-Eintrag bearbeitet.

Speichern schreibt die Inhaltsdateien nach GitHub. Ein erfolgreicher Netlify-Build veröffentlicht anschliessend die Website. Bei einem zukünftigen Datum erscheint eine Meldung erst nach einem Build an diesem oder einem späteren Tag; es gibt keine automatische Zeitplanung.

Die Seiten unter `dist/` sind erzeugte Dateien. Dauerhafte Textänderungen gehören in `content/`, Layoutänderungen in `templates/`; danach `python3 scripts/build.py` ausführen. Hochgeladene Bilder werden unter `dist/assets/uploads/` gespeichert und beim Build erhalten.

## Prüfung

```sh
python3 scripts/build.py
python3 scripts/test_content.py
python3 scripts/test_import.py
python3 scripts/validate.py
```

Diese Prüfungen testen den statischen Veröffentlichungsweg. Die echte Anmeldung und das Speichern über Git Gateway erfordern die abgeschlossene Netlify-Einrichtung und einen berechtigten Benutzer.
