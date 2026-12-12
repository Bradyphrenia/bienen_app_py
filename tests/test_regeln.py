"""Tests der fachlichen Regeln und des Speicherns mit lokalen Beispieldaten.

Start: .venv/bin/python -m unittest discover -s tests -v
"""

from __future__ import annotations

import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bienen_app.datenzugriff import BeispielDatenquelle, SpeicherFehler  # noqa: E402
from bienen_app.modelle import (BEHANDLUNG, DURCHSICHT, FUETTERUNG,  # noqa: E402
                                Eintrag, Volk, felder_der_art)
from bienen_app.regeln import (eintraege_der_belegung, gehoert_zur_belegung,  # noqa: E402
                               letzte_bewertung, letzte_regulaere_durchsicht)


def volk_nach_name(daten: BeispielDatenquelle, name: str) -> Volk:
    return next(v for v in daten.aktive_voelker() if v.volk == name)


class BewertungsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.daten = BeispielDatenquelle()

    def test_beide_werte_mit_eigenem_quelldatum(self) -> None:
        volk = volk_nach_name(self.daten, "Volk 01")
        eintraege = self.daten.eintraege_zum_namen("Volk 01")
        sanftmut = letzte_bewertung(eintraege, volk, "sanftmut")
        staerke = letzte_bewertung(eintraege, volk, "volksstaerke")
        # Sanftmut stammt aus einer Behandlung, Volksstärke aus einer Durchsicht.
        self.assertEqual((sanftmut.wert, sanftmut.datum, sanftmut.art),
                         (5, date(2026, 10, 5), BEHANDLUNG))
        self.assertEqual((staerke.wert, staerke.datum, staerke.art),
                         (3, date(2026, 9, 2), DURCHSICHT))

    def test_wiederverwendeter_name_nutzt_keine_alten_werte(self) -> None:
        volk = volk_nach_name(self.daten, "Volk 03")
        eintraege = self.daten.eintraege_zum_namen("Volk 03")
        self.assertEqual(letzte_bewertung(eintraege, volk, "sanftmut").wert, 4)
        belegung = eintraege_der_belegung(eintraege, volk)
        self.assertNotIn(101, [e.id for e in belegung])
        self.assertNotIn(102, [e.id for e in belegung])

    def test_aufgeloestes_volk_behaelt_seine_eigenen_eintraege(self) -> None:
        altes = Volk(id=3, volk="Volk 03", erstellt=date(2023, 4, 10),
                     aufgeloest=date(2025, 3, 15))
        eintraege = self.daten.eintraege_zum_namen("Volk 03")
        self.assertEqual([e.id for e in eintraege_der_belegung(eintraege, altes)],
                         [102, 101])

    def test_ohne_bewertung_kein_nullwert(self) -> None:
        volk = volk_nach_name(self.daten, "Apidea 01")
        eintraege = self.daten.eintraege_zum_namen("Apidea 01")
        self.assertIsNone(letzte_bewertung(eintraege, volk, "sanftmut"))
        self.assertIsNone(letzte_bewertung(eintraege, volk, "volksstaerke"))

    def test_ohne_erstellungsdatum_keine_zuordnung(self) -> None:
        volk = volk_nach_name(self.daten, "Schaubeute")
        eintraege = self.daten.eintraege_zum_namen("Schaubeute")
        self.assertEqual(eintraege_der_belegung(eintraege, volk), [])

    def test_datumsgrenzen_einschliesslich(self) -> None:
        volk = Volk(volk="X", erstellt=date(2026, 1, 1), aufgeloest=date(2026, 2, 1))

        def eintrag(d):
            return Eintrag(DURCHSICHT, 1, {"volk": "X", "datum": d})

        self.assertTrue(gehoert_zur_belegung(eintrag(date(2026, 1, 1)), volk))
        self.assertTrue(gehoert_zur_belegung(eintrag(date(2026, 2, 1)), volk))
        self.assertFalse(gehoert_zur_belegung(eintrag(date(2025, 12, 31)), volk))
        self.assertFalse(gehoert_zur_belegung(eintrag(date(2026, 2, 2)), volk))
        self.assertFalse(gehoert_zur_belegung(eintrag(None), volk))

    def test_gleiches_datum_hoehere_id_gewinnt(self) -> None:
        volk = Volk(volk="X", erstellt=date(2026, 1, 1))
        tag = date(2026, 5, 1)
        eintraege = [Eintrag(DURCHSICHT, 20, {"volk": "X", "datum": tag, "sanftmut": 2}),
                     Eintrag(FUETTERUNG, 21, {"volk": "X", "datum": tag, "sanftmut": 4})]
        self.assertEqual(letzte_bewertung(eintraege, volk, "sanftmut").wert, 4)

    def test_letzte_regulaere_durchsicht_ignoriert_kindtabellen(self) -> None:
        volk = volk_nach_name(self.daten, "Volk 01")
        eintraege = self.daten.eintraege_zum_namen("Volk 01")
        self.assertEqual(letzte_regulaere_durchsicht(eintraege, volk), date(2026, 9, 2))


class SpeicherTests(unittest.TestCase):
    def setUp(self) -> None:
        self.daten = BeispielDatenquelle()

    def test_optionale_angaben_bleiben_leer(self) -> None:
        neu = self.daten.eintrag_anlegen(DURCHSICHT, {"datum": date(2026, 12, 4),
                                                      "volk": "Volk 02"})
        eintrag = self.daten.eintrag_laden(DURCHSICHT, neu)
        for feld in felder_der_art(DURCHSICHT):
            if feld not in ("datum", "volk"):
                self.assertIsNone(eintrag.wert(feld), feld)

    def test_nein_und_nicht_geprueft_bleiben_verschieden(self) -> None:
        neu = self.daten.eintrag_anlegen(DURCHSICHT, {
            "datum": date(2026, 12, 4), "volk": "Volk 02",
            "stifte": False, "koenigin": None})
        eintrag = self.daten.eintrag_laden(DURCHSICHT, neu)
        self.assertIs(eintrag.wert("stifte"), False)
        self.assertIsNone(eintrag.wert("koenigin"))

    def test_behandlung_nur_in_eigener_tabelle(self) -> None:
        vorher = len(self.daten.eintraege_zum_namen("Volk 04"))
        neu = self.daten.eintrag_anlegen(BEHANDLUNG, {"datum": date(2026, 12, 4),
                                                      "volk": "Volk 04", "menge": 30})
        eintraege = self.daten.eintraege_zum_namen("Volk 04")
        self.assertEqual(len(eintraege), vorher + 1)
        self.assertEqual([e.art for e in eintraege if e.id == neu], [BEHANDLUNG])

    def test_aendern_trifft_nur_tabelle_und_id(self) -> None:
        self.daten.eintrag_aendern(BEHANDLUNG, 113, {"menge": 60})
        self.assertEqual(self.daten.eintrag_laden(BEHANDLUNG, 113).wert("menge"), 60)
        # Unveränderte Felder bleiben erhalten.
        self.assertEqual(self.daten.eintrag_laden(BEHANDLUNG, 113).wert("konzentration"), 3.5)
        with self.assertRaises(SpeicherFehler):
            self.daten.eintrag_aendern(DURCHSICHT, 113, {"menge": 1})

    def test_ungueltige_bewertung_wird_abgelehnt(self) -> None:
        with self.assertRaises(SpeicherFehler):
            self.daten.eintrag_anlegen(DURCHSICHT, {"datum": date(2026, 12, 4),
                                                    "volk": "Volk 02", "sanftmut": 6})

    def test_datum_ist_pflicht(self) -> None:
        with self.assertRaises(SpeicherFehler):
            self.daten.eintrag_anlegen(DURCHSICHT, {"volk": "Volk 02"})
        with self.assertRaises(SpeicherFehler):
            self.daten.volk_anlegen({"volk": "Volk 05", "stand": "HG"})

    def test_volksname_nicht_umbenennbar(self) -> None:
        self.daten.volk_aendern(1, {"volk": "Volk 99", "erstellt": date(2024, 5, 2),
                                    "stand": "WA"})
        volk = self.daten.volk_laden(1)
        self.assertEqual((volk.volk, volk.stand), ("Volk 01", "WA"))

    def test_aufgeloestes_volk_verschwindet_aus_uebersicht(self) -> None:
        self.daten.volk_aendern(1, {"erstellt": date(2024, 5, 2),
                                    "aufgeloest": date(2026, 12, 1)})
        self.assertNotIn("Volk 01", [v.volk for v in self.daten.aktive_voelker()])

    def test_fehler_rollt_zurueck(self) -> None:
        anzahl = len(self.daten.eintraege_zum_namen("Volk 02"))
        with self.assertRaises(RuntimeError):
            with self.daten._transaktion():
                self.daten._eintraege.append(Eintrag(DURCHSICHT, 999, {"volk": "Volk 02"}))
                raise RuntimeError("Test")
        self.assertEqual(len(self.daten.eintraege_zum_namen("Volk 02")), anzahl)


if __name__ == "__main__":
    unittest.main()
