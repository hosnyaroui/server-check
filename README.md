# Server-Check

Python-Skript, das Webseiten, Ports, TLS-Zertifikate und Speicherplatz prüft. Es braucht nur die Standardbibliothek von Python 3.

## Benutzen

```
python3 server_check.py beispiel.json
```

Beispiel für die Ausgabe:

```
24.12.2026 22:10
[  OK  ] Webseite: Status 200
[FEHLER] SSH: ConnectionRefusedError: [Errno 111] Connection refused
[  OK  ] Zertifikat: noch 60 Tage gültig
[  OK  ] Speicher: 41 % belegt
```

Mit `--json` kommt das Ergebnis als JSON. Exit-Codes: `0` alles in Ordnung, `1` mindestens ein Problem, `2` Konfiguration fehlerhaft.

## Prüfungen

| Typ | Pflicht | Optional |
|---|---|---|
| `http` | `url` | `status` (200) |
| `port` | `host`, `port` | |
| `zertifikat` | `host` | `port` (443), `min_tage` (14) |
| `speicher` | | `pfad` (`/`), `max_prozent` (90) |

## Alle 5 Minuten ausführen (Linux mit systemd)

```
sudo mkdir -p /opt/server-check
sudo cp server_check.py /opt/server-check/
sudo cp beispiel.json /etc/server-check.json
sudo cp systemd/* /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now server-check.timer
journalctl -u server-check
```

Bei einem Problem meldet systemd den Dienst als fehlgeschlagen: `systemctl --failed`.

## Tests

```
python3 -m unittest discover tests
```

Entwickelt mit Unterstützung von KI (Claude).
