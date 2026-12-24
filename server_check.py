#!/usr/bin/env python3
"""Prüft Webseiten, Ports, Zertifikate und Speicherplatz.

Exit-Code: 0 = alles in Ordnung, 1 = mindestens ein Problem, 2 = Konfiguration fehlerhaft
"""
import argparse
import json
import shutil
import socket
import ssl
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime

TIMEOUT = 5  # Sekunden


def pruefe_http(url, status=200):
    """Antwortet die Webseite mit dem erwarteten Statuscode?"""
    try:
        with urllib.request.urlopen(url, timeout=TIMEOUT) as antwort:
            code = antwort.status
    except urllib.error.HTTPError as fehler:
        code = fehler.code  # Der Server antwortet, aber zum Beispiel mit 404
        fehler.close()
    return code == status, f"Status {code}"


def pruefe_port(host, port):
    """Nimmt der Dienst eine TCP-Verbindung an?"""
    with socket.create_connection((host, port), timeout=TIMEOUT):
        return True, f"Port {port} offen"


def tage_bis(ablauf, jetzt):
    """Ganze Tage zwischen jetzt und dem Ablaufdatum aus dem Zertifikat."""
    return int((ssl.cert_time_to_seconds(ablauf) - jetzt) // 86400)


def pruefe_zertifikat(host, port=443, min_tage=14):
    """Ist das TLS-Zertifikat gültig und noch lange genug?"""
    kontext = ssl.create_default_context()
    with socket.create_connection((host, port), timeout=TIMEOUT) as verbindung:
        with kontext.wrap_socket(verbindung, server_hostname=host) as tls:
            tage = tage_bis(tls.getpeercert()["notAfter"], time.time())
    return tage >= min_tage, f"noch {tage} Tage gültig"


def pruefe_speicher(pfad="/", max_prozent=90):
    """Ist auf dem Laufwerk noch genug Platz?"""
    nutzung = shutil.disk_usage(pfad)
    prozent = nutzung.used / nutzung.total * 100
    return prozent <= max_prozent, f"{prozent:.0f} % belegt"


PRUEFUNGEN = {
    "http": pruefe_http,
    "port": pruefe_port,
    "zertifikat": pruefe_zertifikat,
    "speicher": pruefe_speicher,
}


def fuehre_aus(eintrag):
    """Führt eine Prüfung aus. Ein Netzwerkfehler ist ein Ergebnis, kein Absturz."""
    optionen = dict(eintrag)
    name = optionen.pop("name")
    pruefung = PRUEFUNGEN[optionen.pop("typ")]
    try:
        ok, text = pruefung(**optionen)
    except OSError as fehler:  # Timeout, DNS, Verbindung abgelehnt, TLS
        ok, text = False, f"{type(fehler).__name__}: {fehler}"
    return {"name": name, "ok": ok, "text": text}


def lade_konfiguration(datei):
    with open(datei, encoding="utf-8") as f:
        eintraege = json.load(f)["pruefungen"]
    for nummer, eintrag in enumerate(eintraege, start=1):
        if "name" not in eintrag:
            raise ValueError(f"Prüfung {nummer}: 'name' fehlt")
        if eintrag.get("typ") not in PRUEFUNGEN:
            raise ValueError(f"{eintrag['name']}: unbekannter Typ {eintrag.get('typ')!r}")
    return eintraege


def main(argumente=None):
    parser = argparse.ArgumentParser(description="Prüft Server und Dienste.")
    parser.add_argument("konfiguration", help="JSON-Datei mit den Prüfungen")
    parser.add_argument("--json", action="store_true", help="Ergebnis als JSON ausgeben")
    optionen = parser.parse_args(argumente)

    try:
        ergebnisse = [fuehre_aus(e) for e in lade_konfiguration(optionen.konfiguration)]
    except (OSError, ValueError, KeyError, TypeError) as fehler:
        print(f"Konfiguration fehlerhaft: {fehler}", file=sys.stderr)
        return 2

    if optionen.json:
        print(json.dumps(ergebnisse, ensure_ascii=False, indent=2))
    else:
        print(datetime.now().strftime("%d.%m.%Y %H:%M"))
        for e in ergebnisse:
            print(f"[{'OK' if e['ok'] else 'FEHLER':^6}] {e['name']}: {e['text']}")
    return 0 if all(e["ok"] for e in ergebnisse) else 1


if __name__ == "__main__":
    sys.exit(main())
