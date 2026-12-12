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

from bienen_app.biene_lesen import (LeseFehler, bestand_lesen,  # noqa: E402
                                    verbindungsangaben)
from bienen_app.datenzugriff import BeispielDatenquelle  # noqa: E402
from bienen_app.modelle import BEHANDLUNG, DURCHSICHT, FUETTERUNG  # noqa: E402

try:
    BESTAND = bestand_lesen()
except LeseFehler:
    BESTAND = None


@unittest.skipIf(BESTAND is None, "Datenbank biene nicht erreichbar")
class BieneLesenTests(unittest.TestCase):
    def test_bestand_enthaelt_echte_daten(self) -> None:
        self.assertTrue(BESTAND.voelker)
        self.assertTrue(BESTAND.mengeneinheiten)
        self.assertTrue(BESTAND.staende)
        arten = {e.art for e in BESTAND.eintraege}
        self.assertLessEqual(arten, {DURCHSICHT, BEHANDLUNG, FUETTERUNG})
        self.assertIn("nur lesend", BESTAND.beschreibung)

    def test_zucht_daten_gelesen(self) -> None:
        self.assertTrue(BESTAND.koenigin_datensaetze)
        self.assertTrue(BESTAND.zuchtserien)
        self.assertTrue(BESTAND.zuechter)
        self.assertTrue(BESTAND.paarungsarten)
        # char(30)-Füllzeichen entfernt, damit Werte zur Auswahlliste passen.
        for k in BESTAND.koenigin_datensaetze:
            if k.art_paarung is not None:
                self.assertEqual(k.art_paarung, k.art_paarung.rstrip())
        self.assertEqual(BESTAND.paarungsarten, [a.rstrip() for a in BESTAND.paarungsarten])

    def test_ernte_und_abfuellung_gelesen_ohne_fuellzeichen(self) -> None:
        self.assertTrue(BESTAND.ernten)
        self.assertTrue(BESTAND.abfuellungen)
        self.assertTrue(BESTAND.behaelter)
        for e in BESTAND.ernten:
            for wert in (e.volk, e.honigsorte, e.einheit):
                self.assertTrue(wert is None or wert == wert.rstrip())
        for a in BESTAND.abfuellungen:
            self.assertTrue(a.charge is None or a.charge == a.charge.rstrip())

    def test_kein_eintrag_doppelt(self) -> None:
        # Vererbung: Dank ``ONLY durchsicht`` erscheint kein Datensatz einer
        # Kindtabelle ein zweites Mal. Eindeutig ist nur Tabelle + id: In
        # ``biene`` gibt es (zulässige) Fälle, in denen dieselbe id in
        # durchsicht und behandlung als getrennte Datensätze vorkommt.
        schluessel = [(e.art, e.id) for e in BESTAND.eintraege]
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
