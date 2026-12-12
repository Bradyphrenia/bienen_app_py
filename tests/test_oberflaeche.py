"""Kurze Oberflächentests ohne sichtbares Fenster (Qt "offscreen").

Start: .venv/bin/python -m unittest discover -s tests -v
"""

from __future__ import annotations

import os
import sys
import unittest
from unittest.mock import patch
from datetime import date
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtWidgets import QApplication, QMessageBox  # noqa: E402

from bienen_app.datenzugriff import BeispielDatenquelle  # noqa: E402
from bienen_app.modelle import BEHANDLUNG, DURCHSICHT  # noqa: E402
from bienen_app.oberflaeche.eintrag_maske import EintragMaske  # noqa: E402
from bienen_app.oberflaeche.hauptfenster import Hauptfenster  # noqa: E402
from bienen_app.oberflaeche.voelkeruebersicht import Voelkeruebersicht

from bienen_app.oberflaeche.volk_maske import VolkMaske
from bienen_app.oberflaeche.eingabefelder import EingabeFehler, GanzzahlFeld, KommazahlFeld

app = QApplication.instance() or QApplication([])


class MaskenTests(unittest.TestCase):
    def test_ganzzahl_altwert_erhalten_korrigieren_und_neu_pruefen(self) -> None:
        feld = GanzzahlFeld(maximum=32767)
        for alt in (-1, 40000):
            with self.subTest(alt=alt):
                feld.setze_wert(alt)
                self.assertEqual(feld.wert(), alt)
                for ungueltig in ("-2", "40001", "1,5"):
                    feld.setText(ungueltig)
                    with self.assertRaises(EingabeFehler):
                        feld.wert()
                feld.setText("12")
                self.assertEqual(feld.wert(), 12)
                feld.clear()
                self.assertIsNone(feld.wert())
        feld.setze_wert(None)
        feld.setText("-1")
        with self.assertRaises(EingabeFehler):
            feld.wert()

    def setUp(self) -> None:
        self.daten = BeispielDatenquelle()
        self.volk = next(v for v in self.daten.aktive_voelker() if v.volk == "Volk 01")

    def test_neue_maske_leer_und_heute(self) -> None:
        maske = EintragMaske(self.daten, self.volk, DURCHSICHT)
        werte = maske._werte_sammeln()
        self.assertEqual(werte["datum"], date.today())
        self.assertIsNone(werte["sanftmut"])  # keine automatische Übernahme
        self.assertIsNone(werte["koenigin"])

    def test_letzte_bewertung_uebernehmen(self) -> None:
        maske = EintragMaske(self.daten, self.volk, DURCHSICHT)
        maske._letzte_bewertung_uebernehmen()
        werte = maske._werte_sammeln()
        self.assertEqual((werte["sanftmut"], werte["volksstaerke"]), (5, 3))
        self.assertIsNone(werte["stifte"])  # sonst nichts übernommen
        self.assertIn("05.10.2026", maske.uebernahme_hinweis.text())
        self.assertIn("02.09.2026", maske.uebernahme_hinweis.text())

    def test_bearbeiten_erhaelt_werte(self) -> None:
        eintrag = self.daten.eintrag_laden(BEHANDLUNG, 113)
        maske = EintragMaske(self.daten, self.volk, BEHANDLUNG, eintrag)
        maske._speichern()
        gespeichert = self.daten.eintrag_laden(BEHANDLUNG, 113)
        self.assertEqual(gespeichert.werte, eintrag.werte)

    def test_speichern_aktualisiert_uebersicht(self) -> None:
        fenster = Voelkeruebersicht(self.daten)
        fenster.tabelle.selectRow(0)
        maske = EintragMaske(self.daten, fenster.ausgewaehltes_volk(), DURCHSICHT)
        maske.felder["sanftmut"].setze_wert(1)
        maske._speichern()
        fenster.aktualisieren()
        self.assertTrue(fenster.tabelle.item(0, 2).text().startswith("1"))


    def test_fehlendes_erstellungsdatum_wird_nicht_erfunden(self) -> None:
        volk = next(v for v in self.daten.aktive_voelker() if v.erstellt is None)
        maske = VolkMaske(self.daten, volk)
        self.assertIsNone(maske.felder["erstellt"].wert())
        with patch.object(QMessageBox, "warning") as warnung:
            maske._speichern()
            warnung.assert_called_once()
        self.assertIsNone(self.daten.volk_laden(volk.id).erstellt)
        maske.felder["erstellt"].setze_wert(date(2026, 4, 1))
        maske._speichern()
        self.assertEqual(self.daten.volk_laden(volk.id).erstellt, date(2026, 4, 1))

    def test_neues_volk_hat_heutiges_datum(self) -> None:
        maske = VolkMaske(self.daten)
        self.assertEqual(maske.felder["erstellt"].wert(), date.today())

    def test_unvollstaendige_konzentration_speichert_nicht(self) -> None:
        maske = EintragMaske(self.daten, self.volk, BEHANDLUNG)
        vorher = self.daten.eintraege_zum_namen(self.volk.volk)
        maske.felder["konzentration"].setText(",")
        with patch.object(QMessageBox, "warning") as warnung:
            maske._speichern()
            warnung.assert_called_once()
        self.assertEqual(self.daten.eintraege_zum_namen(self.volk.volk), vorher)
        # Auch Abbrechen mit einer ungültigen Zahl darf nicht abstürzen.
        with patch.object(QMessageBox, "question", return_value=QMessageBox.Yes) as frage:
            maske.reject()
            frage.assert_called_once()

    def test_zahlen_grenzen_leer_und_dezimalkomma(self) -> None:
        ganz = GanzzahlFeld(maximum=32767)
        for text in ("32768", "-1", "1,5"):
            ganz.setText(text)
            with self.assertRaises(EingabeFehler):
                ganz.wert()
        ganz.setText("32767")
        self.assertEqual(ganz.wert(), 32767)
        ganz.clear()
        self.assertIsNone(ganz.wert())
        komma = KommazahlFeld()
        for text in (",", "1000000001", "1,1234567"):
            komma.setText(text)
            with self.assertRaises(EingabeFehler):
                komma.wert()
        komma.setText("3,5")
        self.assertEqual(komma.wert(), 3.5)
        original = 3.123456789
        komma.setze_wert(original)
        self.assertEqual(komma.wert(), original)
        komma.clear()
        self.assertIsNone(komma.wert())

    def test_konzentration_in_prozent(self) -> None:
        maske = EintragMaske(self.daten, self.volk, BEHANDLUNG)
        feld = maske.felder["konzentration"]
        for text in ("60", "85", "3,5", "100"):
            feld.setText(text)
            self.assertEqual(feld.wert(), float(text.replace(",", ".")))
        feld.setText("101")
        with self.assertRaises(EingabeFehler):
            feld.wert()

    def test_zu_grosse_volksnummer_speichert_nicht(self) -> None:
        maske = VolkMaske(self.daten, self.volk)
        maske.felder["nummer"].setText("2147483648")
        with patch.object(QMessageBox, "warning") as warnung:
            maske._speichern()
            warnung.assert_called_once()
        self.assertEqual(self.daten.volk_laden(self.volk.id), self.volk)

    def test_volkmaske_schuetzt_ungespeicherte_aenderungen(self) -> None:
        maske = VolkMaske(self.daten, self.volk)
        maske.show()
        maske.felder["nummer"].setText("99")
        with patch.object(QMessageBox, "question", return_value=QMessageBox.No) as frage:
            maske.close()
            frage.assert_called_once()
        self.assertTrue(maske.isVisible())
        with patch.object(QMessageBox, "question", return_value=QMessageBox.Yes):
            maske.reject()
        self.assertFalse(maske.isVisible())
        self.assertEqual(self.daten.volk_laden(self.volk.id), self.volk)

    def test_unveraenderte_volkmaske_schliesst_ohne_rueckfrage(self) -> None:
        maske = VolkMaske(self.daten, self.volk)
        with patch.object(QMessageBox, "question") as frage:
            maske.reject()
            frage.assert_not_called()

    def test_hinweis_auf_beispieldaten_sichtbar(self) -> None:
        fenster = Hauptfenster(self.daten)
        self.assertIn("keine Verbindung zur Datenbank", fenster.datenquelle_hinweis.text())

    def test_modulnavigation_erhaelt_auswahl_und_daten(self) -> None:
        fenster = Hauptfenster(self.daten)
        self.assertIs(fenster.seiten.currentWidget(), fenster.modulauswahl)
        self.assertTrue(fenster.zucht_knopf.isEnabled())
        fenster.voelker_knopf.click()
        uebersicht = fenster.voelkeruebersicht
        self.assertIs(fenster.seiten.currentWidget(), uebersicht)
        uebersicht.tabelle.selectRow(1)
        volk = uebersicht.ausgewaehltes_volk()
        maske = EintragMaske(self.daten, volk, DURCHSICHT)
        maske.felder["sanftmut"].setze_wert(1)
        maske._speichern()
        uebersicht.zurueck_knopf.click()
        self.assertIs(fenster.seiten.currentWidget(), fenster.modulauswahl)
        fenster.voelker_knopf.click()
        self.assertEqual(uebersicht.ausgewaehltes_volk().id, volk.id)
        self.assertTrue(uebersicht.tabelle.item(1, 2).text().startswith("1"))


    def test_menue_oeffnet_module_parallel_als_reiter(self) -> None:
        fenster = Hauptfenster(self.daten)
        menue = fenster.menuBar().actions()[0].menu()
        texte = [a.text() for a in menue.actions() if a.text()]
        self.assertIn("Völker && Durchsichten", texte)
        self.assertIn("Zucht && Königinnen", texte)
        self.assertEqual(fenster.seiten.count(), 1)
        fenster.aktion_voelker.trigger()
        # Beide offen: Modulauswahl und Völker als Reiter nebeneinander.
        self.assertEqual(fenster.seiten.count(), 2)
        self.assertIs(fenster.seiten.currentWidget(), fenster.voelkeruebersicht)
        fenster.aktion_modulauswahl.trigger()
        self.assertIs(fenster.seiten.currentWidget(), fenster.modulauswahl)
        self.assertEqual(fenster.seiten.count(), 2)
        # Erneutes Öffnen legt keinen zweiten Reiter an.
        fenster.aktion_voelker.trigger()
        self.assertEqual(fenster.seiten.count(), 2)
        # Zucht als dritter Reiter parallel, ebenfalls nur einmal.
        fenster.aktion_zucht.trigger()
        self.assertIs(fenster.seiten.currentWidget(), fenster.zucht)
        fenster.zucht_knopf.click()
        self.assertEqual(fenster.seiten.count(), 3)
        self.assertIn("Zucht & Königinnen", fenster.windowTitle())

    def test_modul_schliessen_behaelt_auswahl(self) -> None:
        fenster = Hauptfenster(self.daten)
        fenster.voelker_oeffnen()
        uebersicht = fenster.voelkeruebersicht
        uebersicht.tabelle.selectRow(2)
        volk_id = uebersicht.ausgewaehltes_volk().id
        fenster.aktion_reiter_schliessen.trigger()
        self.assertEqual(fenster.seiten.count(), 1)
        self.assertIs(fenster.seiten.currentWidget(), fenster.modulauswahl)
        fenster.aktion_reiter_schliessen.trigger()  # Modulauswahl bleibt offen
        self.assertEqual(fenster.seiten.count(), 1)
        fenster.aktion_voelker.trigger()
        self.assertEqual(uebersicht.ausgewaehltes_volk().id, volk_id)
        self.assertIn("Völker", fenster.windowTitle())


if __name__ == "__main__":
    unittest.main()
