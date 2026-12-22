# Flusspegel Ostschweiz

Eine kleine, frei verfügbare Webseite, die den **Abfluss (Wassermenge in m³/s)** von

| Fluss  | Station                         | BAFU-Nr. | Vorhersage |
|--------|---------------------------------|----------|------------|
| Thur   | Halden                          | 2181     | ja         |
| Sitter | St. Gallen, Bruggen/Au          | 2468     | nein*      |
| Murg   | Frauenfeld                      | 2386     | nein*      |

übersichtlich darstellt: aktueller Wert, Trend, **Verlauf der letzten 24 Stunden bzw. 7 Tage** und – wo das BAFU eine rechnet – die **Vorhersage der nächsten Tage** mit Unsicherheitsbereich.

\* Für diese Stationen veröffentlicht das BAFU keine Abflussvorhersage.

Es braucht **keinen Server und keine Datenbank**: GitHub holt alle 30 Minuten Verlauf und Vorhersage, und GitHub Pages stellt die Seite kostenlos ins Internet. Den **aktuellen Wert** (inkl. Hochwasser-Gefahrenstufe) holt die Seite zusätzlich alle 2 Minuten direkt beim Linked-Data-Dienst des Bundes (LINDAS, ld.admin.ch). Das BAFU misst alle 10 Minuten. Die Seite hat keine externen Abhängigkeiten (kein Tracking, keine fremden Skripte).

---

## Einrichten (ca. 10 Minuten, einmalig)

1. **GitHub-Konto** anlegen (falls noch keins vorhanden): <https://github.com/signup>
2. **Neues Repository** erstellen: <https://github.com/new>
   - Name z. B. `flusspegel`
   - Sichtbarkeit **Public** (für kostenlose GitHub Pages nötig)
3. **Dateien hochladen**: im neuen Repository auf *„uploading an existing file“* klicken und den **ganzen Inhalt** dieses Ordners hineinziehen (inkl. der Ordner `.github`, `scripts`, `data`). Dann *Commit changes*.
   > Tipp: Der Ordner `.github` ist auf manchen Computern versteckt. Falls er beim Hochladen fehlt, die Datei `.github/workflows/update-data.yml` über *Add file → Create new file* mit genau diesem Pfad anlegen und den Inhalt hineinkopieren.
4. **Schreibrechte für die automatische Aktualisierung**: *Settings → Actions → General → Workflow permissions* → **„Read and write permissions“** → *Save*.
5. **GitHub Pages einschalten**: *Settings → Pages* → *Source: Deploy from a branch* → Branch **`main`**, Ordner **`/ (root)`** → *Save*.
6. **Erste Aktualisierung starten**: Reiter *Actions* → *„Daten aktualisieren“* → *Run workflow*.

Nach 1–2 Minuten ist die Seite erreichbar unter:

```
https://<dein-github-name>.github.io/flusspegel/
```

Ab dann aktualisiert sich alles von selbst.

---

## In eine Homepage einbetten

Die ganze Seite (ohne Titel):

```html
<iframe src="https://<dein-github-name>.github.io/flusspegel/?embed=1"
        style="width:100%; height:1300px; border:0;" loading="lazy"
        title="Flusspegel Thur, Sitter, Murg"></iframe>
```

Nur ein Fluss, z. B. die Thur (Station 2181):

```html
<iframe src="https://<dein-github-name>.github.io/flusspegel/?embed=1&station=2181"
        style="width:100%; height:430px; border:0;" loading="lazy"
        title="Abfluss Thur Halden"></iframe>
```

Weitere Optionen in der Adresse:

| Parameter          | Wirkung                                        |
|--------------------|------------------------------------------------|
| `embed=1`          | blendet den Titel aus (für iframes)            |
| `station=2181,2386`| zeigt nur die genannten Stationen              |
| `hours=168`        | startet in der 7-Tage-Ansicht statt 24 Stunden |

Das funktioniert in WordPress (Block *„Individuelles HTML“*), Wix (*„Einbetten → HTML-Code“*), Jimdo, Squarespace und auf jeder eigenen Seite.

---

## Weitere Flüsse hinzufügen

In `config.json` eine Zeile ergänzen. Die Stationsnummer findest du auf <https://www.hydrodaten.admin.ch> (Stationssuche oben rechts, die Nummer steht hinter dem Namen).

```json
{ "id": "2044", "river": "Thur", "place": "Andelfingen", "color": "#7b4fd6" }
```

Speichern – der nächste Lauf holt die Daten automatisch. Ob eine Vorhersage angezeigt wird, entscheidet das BAFU (nur ausgewählte Stationen).

---

## Selbst ausführen / eigener Webspace

Statt GitHub geht auch jeder Webspace mit Python 3 (ohne Zusatzpakete):

```bash
python3 scripts/fetch_data.py   # schreibt data/stations.json
```

Diesen Befehl per Cronjob alle 30 Minuten ausführen und den Ordner per Webserver ausliefern. Zum lokalen Ansehen: `python3 -m http.server` im Ordner starten und <http://localhost:8000> öffnen.

---

## Daten und Hinweise

- **Quelle:** Bundesamt für Umwelt BAFU, [hydrodaten.admin.ch](https://www.hydrodaten.admin.ch). Die Quelle ist auf der Seite immer angegeben.
- Messwerte sind **ungeprüfte Rohdaten**, Vorhersagen sind **direkte Modellausgaben ohne Gewähr**. Bei Hochwasser gelten die Angaben im [Naturgefahrenbulletin](https://www.naturgefahren.ch).
- Das Skript liest dieselben Diagrammdaten, die auch das BAFU-Portal anzeigt. Das ist **keine offizielle Schnittstelle**: Ändert das BAFU sein Portal, muss das Skript eventuell angepasst werden. Für einen offiziellen Datenbezug bietet das BAFU den Dienst LINDAS an (Anfragen: abfragezentrale@bafu.admin.ch).
- Die Abfrage erfolgt nur alle 30 Minuten (6 kleine Dateien) und belastet das Portal kaum.
- Hinweis zu GitHub: Geplante Abläufe in öffentlichen Repositories werden nach 60 Tagen ohne Aktivität pausiert. GitHub schickt dann eine E-Mail; mit einem Klick auf *„Enable workflow“* läuft es weiter.

Lizenz: MIT (Code). Die Daten gehören dem BAFU.
