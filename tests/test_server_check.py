import contextlib
import io
import json
import os
import socket
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import server_check as sc


class Antwort(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200 if self.path == "/" else 404)
        self.end_headers()

    def log_message(self, *args):
        pass


def freier_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class MitTestserver(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Antwort)
        cls.port = cls.server.server_port
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_http(self):
        url = f"http://127.0.0.1:{self.port}"
        self.assertEqual(sc.pruefe_http(url + "/"), (True, "Status 200"))
        self.assertEqual(sc.pruefe_http(url + "/fehlt"), (False, "Status 404"))
        self.assertTrue(sc.pruefe_http(url + "/fehlt", status=404)[0])

    def test_port(self):
        self.assertTrue(sc.pruefe_port("127.0.0.1", self.port)[0])

    def test_dienst_nicht_erreichbar_ist_kein_absturz(self):
        ergebnis = sc.fuehre_aus({"name": "x", "typ": "port", "host": "127.0.0.1", "port": freier_port()})
        self.assertFalse(ergebnis["ok"])


class OhneNetz(unittest.TestCase):
    def test_tage_bis_ablauf(self):
        ablauf = "Jan 11 00:00:00 2027 GMT"
        jetzt = sc.ssl.cert_time_to_seconds("Jan  1 00:00:00 2027 GMT")
        self.assertEqual(sc.tage_bis(ablauf, jetzt), 10)
        self.assertLess(sc.tage_bis(ablauf, jetzt + 11 * 86400), 0)

    def test_speicher(self):
        with patch.object(sc.shutil, "disk_usage", return_value=SimpleNamespace(total=100, used=91)):
            self.assertEqual(sc.pruefe_speicher("/", 90), (False, "91 % belegt"))
            self.assertTrue(sc.pruefe_speicher("/", 95)[0])


class ExitCodes(unittest.TestCase):
    def starte(self, inhalt, *optionen):
        with tempfile.TemporaryDirectory() as ordner:
            datei = os.path.join(ordner, "k.json")
            Path(datei).write_text(inhalt, encoding="utf-8")
            aus = io.StringIO()
            with contextlib.redirect_stdout(aus), contextlib.redirect_stderr(io.StringIO()):
                return sc.main([datei, *optionen]), aus.getvalue()

    def speicher(self, max_prozent):
        return json.dumps({"pruefungen": [
            {"name": "Speicher", "typ": "speicher", "pfad": ".", "max_prozent": max_prozent}]})

    def test_ok_und_fehler(self):
        self.assertEqual(self.starte(self.speicher(100))[0], 0)
        self.assertEqual(self.starte(self.speicher(-1))[0], 1)

    def test_json_ausgabe(self):
        _, text = self.starte(self.speicher(100), "--json")
        self.assertTrue(json.loads(text)[0]["ok"])

    def test_falsche_konfiguration(self):
        falsch = ["{kaputt", "{}", '{"pruefungen": [{"name": "x", "typ": "ping"}]}',
                  '{"pruefungen": [{"name": "x", "typ": "port", "hots": "a"}]}']
        for inhalt in falsch:
            with self.subTest(inhalt):
                self.assertEqual(self.starte(inhalt)[0], 2)


if __name__ == "__main__":
    unittest.main()
