"""Nur-Lese-Zugriff auf die lokale Datenbank ``biene``.

Die Tests werden übersprungen, wenn die Datenbank nicht erreichbar ist.
Sie schreiben nichts: Der Schreibversuch im letzten Test muss von
PostgreSQL abgelehnt werden (CREATE ist in Nur-Lese-Transaktionen verboten,
auch für temporäre Tabellen).
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from datenbanktest_hilfe import postgres_erforderlich  # noqa: E402
from bienen_app.biene_lesen import bestand_lesen, verbindungsangaben  # noqa: E402
from bienen_app.datenzugriff import BeispielDatenquelle  # noqa: E402
from bienen_app.modelle import BEHANDLUNG, DURCHSICHT, FUETTERUNG  # noqa: E402

@postgres_erforderlich(verbindungsangaben())
class BieneLesenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.bestand = bestand_lesen()

    def test_bestand_enthaelt_echte_daten(self) -> None:
        self.assertTrue(self.bestand.voelker)
        self.assertTrue(self.bestand.mengeneinheiten)
        self.assertTrue(self.bestand.staende)
        arten = {e.art for e in self.bestand.eintraege}
        self.assertLessEqual(arten, {DURCHSICHT, BEHANDLUNG, FUETTERUNG})
        self.assertIn("nur lesend", self.bestand.beschreibung)

    def test_zucht_daten_gelesen(self) -> None:
        self.assertTrue(self.bestand.koenigin_datensaetze)
        self.assertTrue(self.bestand.zuchtserien)
        self.assertTrue(self.bestand.zuechter)
        self.assertTrue(self.bestand.paarungsarten)
        # char(30)-Füllzeichen entfernt, damit Werte zur Auswahlliste passen.
        for k in self.bestand.koenigin_datensaetze:
            if k.art_paarung is not None:
                self.assertEqual(k.art_paarung, k.art_paarung.rstrip())
        self.assertEqual(self.bestand.paarungsarten, [a.rstrip() for a in self.bestand.paarungsarten])

    def test_ernte_und_abfuellung_gelesen_ohne_fuellzeichen(self) -> None:
        self.assertTrue(self.bestand.ernten)
        self.assertTrue(self.bestand.abfuellungen)
        self.assertTrue(self.bestand.behaelter)
        for e in self.bestand.ernten:
            for wert in (e.volk, e.honigsorte, e.einheit):
                self.assertTrue(wert is None or wert == wert.rstrip())
        for a in self.bestand.abfuellungen:
            self.assertTrue(a.charge is None or a.charge == a.charge.rstrip())

    def test_kein_eintrag_doppelt(self) -> None:
        # Vererbung: Dank ``ONLY durchsicht`` erscheint kein Datensatz einer
        # Kindtabelle ein zweites Mal. Eindeutig ist nur Tabelle + id: In
        # ``biene`` gibt es (zulässige) Fälle, in denen dieselbe id in
        # durchsicht und behandlung als getrennte Datensätze vorkommt.
        schluessel = [(e.art, e.id) for e in self.bestand.eintraege]
        self.assertEqual(len(schluessel), len(set(schluessel)))

    def test_speichern_aendert_nur_arbeitskopie(self) -> None:
        daten = BeispielDatenquelle(bestand_lesen())
        volk = daten.aktive_voelker()[0]
        vorher = len(bestand_lesen().eintraege)
        from datetime import date
        daten.eintrag_anlegen(DURCHSICHT, {"datum": date.today(), "volk": volk.volk})
        self.assertEqual(len(bestand_lesen().eintraege), vorher)

    def test_verbindung_lehnt_schreiben_ab(self) -> None:
        import psycopg
        with psycopg.connect(verbindungsangaben(),
                             options="-c default_transaction_read_only=on") as verbindung:
            verbindung.read_only = True
            with self.assertRaises(psycopg.errors.ReadOnlySqlTransaction):
                verbindung.execute("CREATE TEMP TABLE schreibprobe (x int)")


if __name__ == "__main__":
    unittest.main()
