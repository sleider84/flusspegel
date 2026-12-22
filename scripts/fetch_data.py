#!/usr/bin/env python3
"""Holt Abfluss-Verlauf und -Vorhersage vom BAFU-Portal hydrodaten.admin.ch
und schreibt eine kompakte Datei data/stations.json fuer die Webseite.

Benoetigt nur die Python-Standardbibliothek.

Quelle der Daten: Bundesamt fuer Umwelt BAFU, hydrodaten.admin.ch
(Rohdaten, ungeprueft; Vorhersagen sind direkte Modellausgaben).
"""

import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = os.environ.get("HYDRO_BASE", "https://www.hydrodaten.admin.ch/plots")
ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config.json"
OUT = ROOT / "data" / "stations.json"
USER_AGENT = "flusspegel/1.0 (+https://github.com/; privates Hobbyprojekt)"


def fetch_json(url):
    """Laedt JSON. Gibt None zurueck, wenn es die Datei nicht gibt (404)."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as err:
        if err.code == 404:
            return None
        raise


def traces_by_name(plot_json):
    data = (plot_json or {}).get("plot", {}).get("data", [])
    out = {}
    for trace in data:
        out.setdefault(trace.get("name", ""), []).append(trace)
    return out


def num(v):
    try:
        return round(float(v), 2)
    except (TypeError, ValueError):
        return None


def parse_history(plot_json):
    """Abfluss-Verlauf (7 Tage) -> {"t": [...], "q": [...]}"""
    traces = traces_by_name(plot_json)
    q = (traces.get("Abfluss") or [None])[0]
    if not q:
        return None
    points = [(x, num(y)) for x, y in zip(q.get("x", []), q.get("y", []))]
    points = [(x, y) for x, y in points if y is not None]
    # auf ca. 10-Minuten-Werte ausduennen (Datei bleibt klein), letzter Wert immer behalten
    t, v, last = [], [], None
    for i, (x, y) in enumerate(points):
        stamp = datetime.fromisoformat(x).timestamp()
        if last is None or stamp - last >= 570 or i == len(points) - 1:
            t.append(x)
            v.append(y)
            last = stamp
    return {"t": t, "q": v}


def band_from_traces(traces):
    """Baut aus Plotly-Flaechen (hin und zurueck) bzw. zwei Linien ein
    Band mit unterem und oberem Wert pro Zeitpunkt."""
    by_time = {}
    for trace in traces:
        for x, y in zip(trace.get("x", []), trace.get("y", [])):
            y = num(y)
            if y is not None:
                by_time.setdefault(x, []).append(y)
    times = sorted(by_time)
    return {
        "t": times,
        "lo": [min(by_time[x]) for x in times],
        "hi": [max(by_time[x]) for x in times],
    }


def parse_forecast(plot_json):
    if not plot_json:
        return None
    traces = traces_by_name(plot_json)
    median = (traces.get("Median") or [None])[0]
    if not median:
        return None
    result = {
        "t": list(median.get("x", [])),
        "median": [num(y) for y in median.get("y", [])],
    }
    if traces.get("25.-75. Perzentil"):
        b = band_from_traces(traces["25.-75. Perzentil"])
        result["p25"], result["p75"], result["tp"] = b["lo"], b["hi"], b["t"]
    if traces.get("Min. / Max."):
        b = band_from_traces(traces["Min. / Max."])
        result["min"], result["max"], result["tm"] = b["lo"], b["hi"], b["t"]
    return result


def station_title(plot_json, fallback):
    try:
        title = plot_json["plot"]["layout"]["title"]
        text = title.get("text") if isinstance(title, dict) else title
        # z.B. "Thur - Halden PQPlot 20:28 (22.12.26)"
        return text.split(" PQPlot")[0].strip() or fallback
    except (KeyError, TypeError, AttributeError):
        return fallback


def is_unchanged(out):
    """True, wenn die bestehende Datei bis auf den Zeitstempel gleich ist."""
    try:
        old = json.loads(OUT.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(old, dict) and {**old, "updated": None} == {**out, "updated": None}


def main():
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    stations = []
    errors = 0
    for st in config["stations"]:
        sid = st["id"]
        fallback = f"{st['river']} - {st['place']}"
        try:
            hist_json = fetch_json(f"{BASE}/p_q_7days/{sid}_p_q_7days_de.json")
            fc_json = fetch_json(f"{BASE}/q_forecast/{sid}_q_forecast_de.json")
        except Exception as err:  # Netzwerkfehler: Station ueberspringen
            print(f"Station {sid}: Fehler beim Laden: {err}", file=sys.stderr)
            errors += 1
            continue
        history = parse_history(hist_json)
        if not history or not history["t"]:
            print(f"Station {sid}: keine Abflussdaten gefunden", file=sys.stderr)
            errors += 1
            continue
        stations.append({
            **st,
            "name": station_title(hist_json, fallback),
            "unit": "m³/s",
            "history": history,
            "forecast": parse_forecast(fc_json),
            "link": f"https://www.hydrodaten.admin.ch/de/seen-und-fluesse/stationen-und-daten/{sid}",
        })
        print(f"Station {sid}: {len(history['t'])} Messwerte, "
              f"Vorhersage: {'ja' if stations[-1]['forecast'] else 'nein'}")

    if not stations:
        print("Keine Station geladen - bestehende Datei bleibt unveraendert.", file=sys.stderr)
        return 1

    out = {
        "title": config.get("title", "Flusspegel"),
        "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "Bundesamt für Umwelt BAFU, hydrodaten.admin.ch",
        "stations": stations,
    }
    # Ohne neue Daten nicht speichern: jeder Commit baut die Webseite neu,
    # und GitHub Pages erlaubt nur etwa 10 Builds pro Stunde.
    if is_unchanged(out):
        print("Keine neuen Daten - Datei bleibt unveraendert.")
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Gespeichert: {OUT} ({OUT.stat().st_size // 1024} KB)")
    # Teilfehler sind ok: die Seite zeigt die Stationen, die geladen wurden.
    return 0


if __name__ == "__main__":
    sys.exit(main())
