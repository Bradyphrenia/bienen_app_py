"""Modul „Ernte & Abfüllen“: Arbeitskopie und Masken – ohne Datenbank.

Start: .venv/bin/python -m unittest discover -s tests -p test_ernte.py -v
"""

from __future__ import annotations

import os
import sys
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtWidgets import QApplication, QMessageBox  # noqa: E402

from bienen_app.datenzugriff import BeispielDatenquelle, SpeicherFehler  # noqa: E402
from bienen_app.oberflaeche.ernte import ErnteModul  # noqa: E402
from bienen_app.oberflaeche.ernte_masken import AbfuellungMaske, ErnteMaske  # noqa: E402
from bienen_app.oberflaeche.hauptfenster import Hauptfenster  # noqa: E402

app = QApplication.instance() or QApplication([])


class ArbeitskopieTests(unittest.TestCase):
    def setUp(self) -> None:
        self.daten = BeispielDatenquelle()

    def test_ernte_anlegen_naechste_id_und_neueste_zuerst(self) -> None:
        neu = self.daten.ernte_anlegen({"datum": date(2026, 8, 15), "volk": "Volk 02",
                                        "honigsorte": "Sommer", "menge": 12,
                                        "einheit": "kg"})
        self.assertEqual(neu, 8)  # Nachbildung der Sequenz: größte id 7 + 1
        self.assertEqual(self.daten.ernten_liste()[0].id, neu)

    def test_ohne_datum_wird_nicht_gespeichert(self) -> None:
        with self.assertRaises(SpeicherFehler):
            self.daten.ernte_anlegen({"volk": "Volk 01"})
        with self.assertRaises(SpeicherFehler):
            self.daten.abfuellung_anlegen({"charge": "III"})
        with self.assertRaises(SpeicherFehler):
            self.daten.abfuellung_aendern(1, {"datum": None})

    def test_abfuellung_aendern_nur_uebergebene_felder(self) -> None:
        self.daten.abfuellung_aendern(1, {"anzahl": 41})
        a = self.daten.abfuellung_laden(1)
        self.assertEqual((a.anzahl, a.wassergehalt, a.charge), (41, 17.6, "I"))

    def test_auswahllisten_je_tabelle(self) -> None:
        self.assertEqual(self.daten.ernte_honigsorten(), ["Früh", "Sommer"])
        self.assertEqual(self.daten.abfuellung_honigsorten(), ["Frühtracht"])
        self.assertIn("kg", self.daten.ernte_einheiten())
        self.assertIn("Hobbock 22 kg", self.daten.honigbehaelter())


class MaskenTests(unittest.TestCase):
    def test_negative_altmenge_oeffnen_erhalten_und_korrigieren(self) -> None:
        self.daten.ernte_aendern(2, {"menge": -1})
        maske = ErnteMaske(self.daten, self.daten.ernte_laden(2))
        with patch.object(QMessageBox, "question") as frage:
            maske.reject()
            frage.assert_not_called()  # Laden allein ist keine Änderung.
        maske = ErnteMaske(self.daten, self.daten.ernte_laden(2))
        maske.felder["datum"].setze_wert(date(2026, 8, 1))
        with patch.object(QMessageBox, "warning") as warnung:
            maske._speichern()
            warnung.assert_not_called()
        self.assertEqual(self.daten.ernte_laden(2).menge, -1)
        self.assertEqual(self.daten.ernte_laden(2).datum, date(2026, 8, 1))
        maske = ErnteMaske(self.daten, self.daten.ernte_laden(2))
        maske.felder["menge"].setText("12")
        maske._speichern()
        self.assertEqual(self.daten.ernte_laden(2).menge, 12)

    def test_geaenderte_negative_menge_wird_abgelehnt(self) -> None:
        self.daten.ernte_aendern(2, {"menge": -1})
        maske = ErnteMaske(self.daten, self.daten.ernte_laden(2))
        maske.felder["menge"].setText("-2")
        with patch.object(QMessageBox, "warning") as warnung:
            maske._speichern()
            warnung.assert_called_once()
        self.assertEqual(self.daten.ernte_laden(2).menge, -1)
        with patch.object(QMessageBox, "question", return_value=QMessageBox.No) as frage:
            maske.reject()
            frage.assert_called_once()

    def setUp(self) -> None:
        self.daten = BeispielDatenquelle()

    def test_neue_ernte_heute_und_kg(self) -> None:
        maske = ErnteMaske(self.daten)
        werte = maske._werte_sammeln()
        self.assertEqual((werte["datum"], werte["einheit"], werte["menge"]),
                         (date.today(), "kg", None))

    def test_bearbeiten_erhaelt_werte(self) -> None:
        ernte = self.daten.ernte_laden(2)
        ErnteMaske(self.daten, ernte)._speichern()
        self.assertEqual(self.daten.ernte_laden(2), ernte)
        abfuellung = self.daten.abfuellung_laden(1)
        AbfuellungMaske(self.daten, abfuellung)._speichern()
        self.assertEqual(self.daten.abfuellung_laden(1), abfuellung)

    def test_ungueltiger_wassergehalt_speichert_nicht(self) -> None:
        maske = AbfuellungMaske(self.daten, self.daten.abfuellung_laden(1))
        maske.felder["wassergehalt"].setText(",")
        with patch.object(QMessageBox, "warning") as warnung:
            maske._speichern()
            warnung.assert_called_once()
        self.assertEqual(self.daten.abfuellung_laden(1).wassergehalt, 17.6)

    def test_modul_listen_und_hauptmenue(self) -> None:
        modul = ErnteModul(self.daten)
        self.assertEqual(modul.ernten.tabelle.rowCount(), 4)
        self.assertEqual(modul.abfuellungen.tabelle.item(0, 5).text(), "—")
        self.assertEqual(modul.abfuellungen.tabelle.item(1, 5).text(), "17,6 %")
        fenster = Hauptfenster(self.daten)
        self.assertEqual(fenster.ernte_knopf.text(), "Ernte && Abfüllen")
        fenster.aktion_ernte.trigger()
        self.assertIs(fenster.seiten.currentWidget(), fenster.ernte)
        self.assertIn("Ernte & Abfüllen", fenster.windowTitle())


if __name__ == "__main__":
    unittest.main()
