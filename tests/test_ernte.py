"""Modul „Ernte, Schleudern & Abfüllen“: Arbeitskopie und Masken – ohne Datenbank.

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
from bienen_app.biene_lesen import Datenbestand
from bienen_app.modelle import Ernte, Schleuderung, Abfuellung
from bienen_app.oberflaeche.ernte import ErnteModul  # noqa: E402
from bienen_app.oberflaeche.ernte_masken import (AbfuellungMaske, ErnteMaske,  # noqa: E402
                                               SchleuderungMaske)
from bienen_app.oberflaeche.hauptfenster import Hauptfenster  # noqa: E402

app = QApplication.instance() or QApplication([])


class ArbeitskopieTests(unittest.TestCase):
    def test_jahresfilter_je_unterseite_und_ohne_datum(self):
        def zeilen(typ):
            return [typ(id=1), typ(id=2, datum=date(1999, 1, 1)),
                    typ(id=3, datum=date(2026, 12, 31))]
        modul = ErnteModul(BeispielDatenquelle(Datenbestand(
            ernten=zeilen(Ernte), schleuderungen=zeilen(Schleuderung),
            abfuellungen=zeilen(Abfuellung))))
        modul.aktualisieren()
        for seite in (modul.ernten, modul.schleuderungen, modul.abfuellungen):
            modul.unterseiten.setCurrentWidget(seite)
            self.assertEqual(seite.tabelle.rowCount(), 3)
            seite.jahr_filter.setCurrentText("1999")
            self.assertEqual(seite.tabelle.rowCount(), 1)
            self.assertIn("1999", seite.tabelle.item(0, 0).text())
            seite.jahr_filter.setCurrentText("Ohne Datum")
            self.assertEqual(seite.tabelle.rowCount(), 1)
            self.assertEqual(seite.tabelle.item(0, 0).text(), "—")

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
            self.daten.schleuderung_anlegen({"charge": "II"})
        with self.assertRaises(SpeicherFehler):
            self.daten.schleuderung_aendern(1, {"datum": None})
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
        self.assertEqual(self.daten.schleuderung_honigsorten(), ["Frühtracht", "Sommertracht"])
        self.assertIn("HG & WA", self.daten.schleuderung_staende())
        self.assertNotIn("HG & WA", self.daten.staende())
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

    def test_schleuderung_anlegen_und_bearbeiten(self) -> None:
        maske = SchleuderungMaske(self.daten)
        self.assertEqual(maske.felder["datum"].wert(), date.today())
        maske.felder["datum"].setze_wert(date(2026, 9, 1))
        maske.felder["stand"].setze_wert("HG & WA")
        maske.felder["honigsorte"].setze_wert("Sommertracht")
        maske.felder["charge"].setText("III")
        maske.felder["menge"].setText("23")
        maske.felder["wassergehalt"].setText("17,3")
        maske.felder["memo"].setze_wert("Beide Stände")
        maske._speichern()
        neu = self.daten.schleuderungen_liste()[0]
        self.assertEqual((neu.stand, neu.honigsorte, neu.charge, neu.menge, neu.wassergehalt),
                         ("HG & WA", "Sommertracht", "III", 23, 17.3))
        seite = ErnteModul(self.daten)
        seite.unterseiten.setCurrentWidget(seite.schleuderungen)
        tabelle = seite.schleuderungen.tabelle
        self.assertEqual(tabelle.item(0, 5).text(), "17,3 %")
        tabelle.selectRow(0)
        maske = SchleuderungMaske(self.daten, neu)
        maske.felder["datum"].setze_wert(date(2025, 1, 1))
        maske._speichern()
        seite.aktualisieren()
        self.assertEqual(tabelle.currentRow(), 2)
        self.assertEqual(self.daten.schleuderung_laden(neu.id).memo, "Beide Stände")

    def test_schleuderung_ungueltige_angaben_und_abbruch(self) -> None:
        vorher = self.daten.schleuderung_laden(2)
        maske = SchleuderungMaske(self.daten, vorher)
        for feld, text in (("menge", "32768"), ("wassergehalt", "101")):
            with patch.object(QMessageBox, "warning") as warnung:
                maske.felder[feld].setText(text)
                maske._speichern()
                warnung.assert_called_once()
            maske.felder[feld].clear()
        with patch.object(QMessageBox, "question", return_value=QMessageBox.Yes) as frage:
            maske.reject()
            frage.assert_called_once()
        self.assertEqual(self.daten.schleuderung_laden(2), vorher)

    def test_modul_listen_und_hauptmenue(self) -> None:
        modul = ErnteModul(self.daten)
        modul.aktualisieren()
        self.assertEqual([modul.unterseiten.tabText(i) for i in range(modul.unterseiten.count())],
                         ["Ernte", "Schleuderung", "Abfüllung"])
        self.assertEqual(modul.ernten.tabelle.rowCount(), 4)
        self.assertEqual(modul.abfuellungen.tabelle.rowCount(), 0)
        modul.unterseiten.setCurrentWidget(modul.abfuellungen)
        self.assertEqual(modul.abfuellungen.tabelle.item(0, 5).text(), "—")
        self.assertEqual(modul.abfuellungen.tabelle.item(1, 5).text(), "17,6 %")
        fenster = Hauptfenster(self.daten)
        self.assertEqual(fenster.ernte_knopf.text(), "Ernte, Schleudern && Abfüllen")
        self.assertEqual(fenster.aktion_ernte.text(), fenster.ernte_knopf.text())
        fenster.aktion_ernte.trigger()
        self.assertIs(fenster.seiten.currentWidget(), fenster.ernte)
        self.assertIn("Ernte, Schleudern & Abfüllen", fenster.windowTitle())


if __name__ == "__main__":
    unittest.main()
