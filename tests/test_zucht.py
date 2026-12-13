"""Modul „Zucht“: Regeln, Arbeitskopie und Masken – ohne Datenbank.

Start: .venv/bin/python -m unittest discover -s tests -p test_zucht.py -v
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
from bienen_app.biene_lesen import Datenbestand  # noqa: E402
from bienen_app.datenbank_schreiben import DatenbankDatenquelle  # noqa: E402
from bienen_app.modelle import Koenigin  # noqa: E402
from bienen_app.oberflaeche.eingabefelder import EingabeFehler, JahrFeld  # noqa: E402
from bienen_app.oberflaeche.koenigin_maske import KoeniginMaske  # noqa: E402
from bienen_app.oberflaeche.volk_maske import VolkMaske  # noqa: E402
from bienen_app.oberflaeche.zucht import ZuchtModul  # noqa: E402
from bienen_app.oberflaeche.zuchtserie_maske import ZuchtserieMaske  # noqa: E402
from bienen_app.regeln import zuchtplan, zuchttermine  # noqa: E402

app = QApplication.instance() or QApplication([])


class ZuchtterminTests(unittest.TestCase):
    """Nachbildung des Datenbank-Triggers setze_zuchttermine()."""

    def test_buckfast_11_tage_sonst_12(self) -> None:
        start = date(2026, 5, 11)
        self.assertEqual(zuchttermine(start, "Buckfast"),
                         (date(2026, 5, 16), date(2026, 5, 22)))
        self.assertEqual(zuchttermine(start, "buckfast"),
                         (date(2026, 5, 16), date(2026, 5, 22)))
        self.assertEqual(zuchttermine(start, "Carnica"),
                         (date(2026, 5, 16), date(2026, 5, 23)))
        # Andere Rassen (auch Tippfehler wie „Buckafst“) wie Carnica.
        self.assertEqual(zuchttermine(start, "Buckafst")[1], date(2026, 5, 23))

    def test_ohne_datum_oder_rasse_leer(self) -> None:
        self.assertEqual(zuchttermine(None, "Carnica"), (None, None))
        self.assertEqual(zuchttermine(date(2026, 5, 11), None), (None, None))
        self.assertIsNone(zuchtplan(None, "Buckfast"))


class ZuchtplanTests(unittest.TestCase):
    """Vorgabe des Nutzers (Programm „queen“): Buckfast +5/+10/+11 Tage,
    Carnica Umsetzen und Schlupf je 1 Tag später."""

    def test_buckfast_wie_programm_queen(self) -> None:
        # Gleiche Termine wie in der Notiz von Serie „14“ in „biene“.
        plan = zuchtplan(date(2025, 7, 14), "Buckfast")
        self.assertEqual((plan.umlarven, plan.kaefigen, plan.umsetzen, plan.schlupf),
                         (date(2025, 7, 14), date(2025, 7, 19), date(2025, 7, 24),
                          date(2025, 7, 25)))

    def test_carnica_umsetzen_und_schlupf_einen_tag_spaeter(self) -> None:
        plan = zuchtplan(date(2026, 5, 11), "Carnica")
        self.assertEqual((plan.kaefigen, plan.umsetzen, plan.schlupf),
                         (date(2026, 5, 16), date(2026, 5, 22), date(2026, 5, 23)))

    def test_plan_passt_zum_datenbank_trigger(self) -> None:
        for rasse in ("Buckfast", "Carnica", "Buckafst"):
            plan = zuchtplan(date(2026, 6, 1), rasse)
            self.assertEqual(zuchttermine(date(2026, 6, 1), rasse),
                             (plan.kaefigen, plan.schlupf))


class ArbeitskopieTests(unittest.TestCase):
    def test_jahrespruefung_in_beiden_datenquellen(self) -> None:
        for datenbank in (False, True):
            with self.subTest(datenbank=datenbank):
                bestand = Datenbestand(koenigin_datensaetze=[
                    Koenigin(id=999, koenigin="Alt", jahr="24")])
                daten = (DatenbankDatenquelle(None, "biene_app_test")
                         if datenbank else BeispielDatenquelle(bestand))
                # Einzelabruf und Commit auf demselben lokalen Datensatz simulieren.
                lokal = BeispielDatenquelle(bestand)

                def speichern(sql, parameter):
                    self.assertIn("jahr = %s", sql)
                    werte = {"jahr": parameter[0]}
                    if "bemerkungen = %s" in sql:
                        werte["bemerkungen"] = parameter[1]
                    lokal.koenigin_aendern(parameter[-1], werte)

                with patch.object(DatenbankDatenquelle, "koenigin_laden", lokal.koenigin_laden), \
                        patch.object(DatenbankDatenquelle, "_schreiben", side_effect=speichern) as schreiben:
                    daten.koenigin_aendern(999, {"jahr": "24", "bemerkungen": "Notiz"})
                    self.assertEqual(daten.koenigin_laden(999).jahr, "24")
                    self.assertEqual(daten.koenigin_laden(999).bemerkungen, "Notiz")
                    if datenbank:
                        schreiben.assert_called_once()
                    schreiben.reset_mock()
                    with self.assertRaises(SpeicherFehler):
                        daten.koenigin_aendern(999, {"jahr": "25"})
                    schreiben.assert_not_called()
                    self.assertEqual(daten.koenigin_laden(999).jahr, "24")
                    daten.koenigin_aendern(999, {"jahr": "2024"})
                    self.assertEqual(daten.koenigin_laden(999).jahr, "2024")
                    with self.assertRaises(SpeicherFehler):
                        daten.koenigin_aendern(999, {"jahr": "24"})
                    daten.koenigin_aendern(999, {"jahr": None})
                    self.assertIsNone(daten.koenigin_laden(999).jahr)
                    with self.assertRaises(SpeicherFehler):
                        daten.koenigin_anlegen({"koenigin": "Neu", "jahr": "24"})

    def setUp(self) -> None:
        self.daten = BeispielDatenquelle()

    def test_koenigin_anlegen_erscheint_in_volk_auswahl(self) -> None:
        neu = self.daten.koenigin_anlegen({"koenigin": "K-2026-09", "jahr": "2026",
                                           "status": "aktiv"})
        self.assertEqual(self.daten.koenigin_laden(neu).koenigin, "K-2026-09")
        self.assertIn("K-2026-09", self.daten.koeniginnen())
        # Die Volkmaske bietet die neue Königin als „Zugeordnete Königin“ an.
        maske = VolkMaske(self.daten)
        self.assertGreaterEqual(maske.felder["koenigin"].findData("K-2026-09"), 0)

    def test_koenigin_ohne_namen_oder_mit_falschem_jahr_abgelehnt(self) -> None:
        anzahl = len(self.daten.koenigin_liste())
        with self.assertRaises(SpeicherFehler):
            self.daten.koenigin_anlegen({"jahr": "2026"})
        with self.assertRaises(SpeicherFehler):
            self.daten.koenigin_anlegen({"koenigin": "X", "jahr": "26"})
        self.assertEqual(len(self.daten.koenigin_liste()), anzahl)

    def test_koenigin_name_nach_anlage_gesperrt(self) -> None:
        self.daten.koenigin_aendern(2, {"koenigin": "Umbenannt", "zeichnung": "blau"})
        k = self.daten.koenigin_laden(2)
        self.assertEqual((k.koenigin, k.zeichnung), ("K-2024-01", "blau"))

    def test_nur_aktive_und_sortierung(self) -> None:
        alle = self.daten.koenigin_liste()
        aktive = self.daten.koenigin_liste(nur_aktive=True)
        self.assertIn("inaktiv", {k.status for k in alle})
        self.assertEqual({k.status for k in aktive}, {"aktiv"})
        self.assertEqual(alle[0].jahr, "2026")  # neuester Jahrgang zuerst

    def test_zuchtserie_termine_wie_datenbank(self) -> None:
        neu = self.daten.zuchtserie_anlegen({"zuchtserie": "03", "rasse": "Buckfast",
                                             "datum": date(2026, 6, 1), "angesetzt": 6})
        serie = self.daten.zuchtserie_laden(neu)
        self.assertEqual((serie.verschulen, serie.schlupf),
                         (date(2026, 6, 6), date(2026, 6, 12)))
        self.assertEqual(self.daten.zuchtserien_liste()[0].id, neu)  # neueste zuerst
        # Ändern berechnet neu – auch bei einer alten Serie mit abweichendem Schlupf.
        self.daten.zuchtserie_aendern(1, {"memo": "nachgetragen"})
        alt = self.daten.zuchtserie_laden(1)
        self.assertEqual(alt.schlupf, date(2025, 6, 21))
        self.assertEqual(alt.memo, "nachgetragen")

    def test_zuchtserie_pflichtangaben(self) -> None:
        with self.assertRaises(SpeicherFehler):
            self.daten.zuchtserie_anlegen({"zuchtserie": "03"})  # ohne Datum
        with self.assertRaises(SpeicherFehler):
            self.daten.zuchtserie_anlegen({"datum": date(2026, 6, 1)})  # ohne Bezeichnung

    def test_umlarvdatum_beide_grenztage_erlaubt(self) -> None:
        neu = self.daten.zuchtserie_anlegen({
            "zuchtserie": "Grenze", "datum": date(1900, 1, 1), "rasse": "Carnica"})
        self.assertEqual(self.daten.zuchtserie_laden(neu).schlupf, date(1900, 1, 13))
        self.daten.zuchtserie_aendern(neu, {"datum": date(2100, 12, 31)})
        self.assertEqual(self.daten.zuchtserie_laden(neu).schlupf, date(2101, 1, 12))

    def test_ungueltiges_umlarvdatum_verhindert_auch_teilaenderungen(self) -> None:
        vorher = self.daten.zuchtserien_liste()
        for datum in (date(1899, 12, 31), date(2101, 1, 1), date.max):
            with self.subTest(datum=datum):
                with self.assertRaisesRegex(SpeicherFehler, "1900.*2100"):
                    self.daten.zuchtserie_anlegen({"zuchtserie": "Neu", "datum": datum})
                with self.assertRaisesRegex(SpeicherFehler, "1900.*2100"):
                    self.daten.zuchtserie_aendern(2, {"datum": datum, "memo": "Geändert"})
                self.assertEqual(self.daten.zuchtserien_liste(), vorher)


class ZuchtMaskenTests(unittest.TestCase):
    def test_umlarvdatum_korrigieren_ohne_notizverlust(self) -> None:
        vorher = self.daten.zuchtserie_laden(2)
        maske = ZuchtserieMaske(self.daten, vorher)
        maske.felder["memo"].setze_wert("Nachtrag")
        maske.felder["datum"].setze_wert(date.max)
        self.assertIn("31.12.2100", maske.termine.text())
        with patch.object(QMessageBox, "warning") as warnung:
            maske._speichern()
            warnung.assert_called_once()
        self.assertEqual(self.daten.zuchtserie_laden(2), vorher)
        maske.felder["datum"].setze_wert(date(2026, 6, 1))
        maske._speichern()
        self.assertEqual(self.daten.zuchtserie_laden(2).memo, "Nachtrag")

    def test_altes_jahr_in_maske_erhalten_und_korrigieren(self) -> None:
        for jahr in ("24", "?", " 24 "):
            with self.subTest(jahr=jahr):
                daten = BeispielDatenquelle(Datenbestand(koenigin_datensaetze=[
                    Koenigin(id=999, koenigin="Alt", jahr=jahr)]))
                maske = KoeniginMaske(daten, daten.koenigin_laden(999))
                maske.felder["bemerkungen"].setze_wert("Nachtrag")
                with patch.object(QMessageBox, "warning") as warnung:
                    maske._speichern()
                    warnung.assert_not_called()
                self.assertEqual(daten.koenigin_laden(999).jahr, jahr)
                self.assertEqual(daten.koenigin_laden(999).bemerkungen, "Nachtrag")
                maske = KoeniginMaske(daten, daten.koenigin_laden(999))
                maske.felder["jahr"].setText("2024")
                maske._speichern()
                self.assertEqual(daten.koenigin_laden(999).jahr, "2024")

    def setUp(self) -> None:
        self.daten = BeispielDatenquelle()

    def test_neue_koenigin_ist_aktiv_und_name_frei(self) -> None:
        maske = KoeniginMaske(self.daten)
        self.assertEqual(maske.felder["status"].wert(), "aktiv")
        self.assertTrue(maske.felder["koenigin"].isEnabled())
        maske.felder["koenigin"].setText("K-2026-10")
        maske._speichern()
        self.assertIn("K-2026-10", self.daten.koeniginnen())

    def test_koenigin_bearbeiten_erhaelt_werte(self) -> None:
        vorher = self.daten.koenigin_laden(2)
        maske = KoeniginMaske(self.daten, vorher)
        self.assertFalse(maske.felder["koenigin"].isEnabled())
        maske._speichern()
        self.assertEqual(self.daten.koenigin_laden(2), vorher)

    def test_jahrfeld(self) -> None:
        feld = JahrFeld()
        feld.setText("26")
        with self.assertRaises(EingabeFehler):
            feld.wert()
        feld.setText("2026")
        self.assertEqual(feld.wert(), "2026")
        feld.clear()
        self.assertIsNone(feld.wert())

    def test_zuchtserie_maske_zeigt_termine_und_warnt_bei_altdaten(self) -> None:
        alt = self.daten.zuchtserie_laden(1)
        maske = ZuchtserieMaske(self.daten, alt)
        self.assertIn("gespeichert", maske.termine.text())
        self.assertIn("22.06.2025", maske.termine.text())
        self.assertFalse(maske.warnung.isHidden())
        self.assertIn("22.06.2025", maske.warnung.text())
        aktuell = ZuchtserieMaske(self.daten, self.daten.zuchtserie_laden(2))
        self.assertTrue(aktuell.warnung.isHidden())

    def test_berechnen_zeigt_termine_und_schreibt_notiz(self) -> None:
        maske = ZuchtserieMaske(self.daten)
        maske.felder["datum"].setze_wert(date(2026, 5, 11))
        maske.felder["memo"].setze_wert("Zuchtstoff gekauft")
        with patch.object(QMessageBox, "information") as hinweis:
            maske._berechnen()  # ohne Rasse: Hinweis, nichts geändert
            hinweis.assert_called_once()
        self.assertEqual(maske.felder["memo"].wert(), "Zuchtstoff gekauft")
        maske.felder["rasse"].setze_wert("Carnica")
        maske._berechnen()
        self.assertIn("Zellen umsetzen ab 22.05.2026", maske.termine.text())
        self.assertEqual(maske.felder["memo"].wert(),
                         "Umlarven am 11.05.2026. Käfigen am 16.05.2026. "
                         "Zellen umsetzen ab 22.05.2026. Schlupf am 23.05.2026.\n"
                         "Zuchtstoff gekauft")
        # Rasse ändern: Vorschau und Plan ändern sich ohne weiteren Klick.
        maske.felder["rasse"].setze_wert("Buckfast")
        self.assertIn("Schlupf 22.05.2026", maske.termine.text())
        notiz = maske.felder["memo"].wert()
        self.assertEqual(notiz.count("Umlarven am"), 1)
        self.assertIn("Zellen umsetzen ab 21.05.2026. Schlupf am 22.05.2026.", notiz)
        self.assertTrue(notiz.endswith("Zuchtstoff gekauft"))
        maske.berechnen_knopf.click()
        self.assertEqual(maske.felder["memo"].wert(), notiz)

    def test_plan_nach_erneutem_oeffnen_und_datumswechsel(self) -> None:
        maske = ZuchtserieMaske(self.daten, self.daten.zuchtserie_laden(2))
        text = "Umlarven am Mittwoch abgebrochen\n\n  Umlarven am Freitag prüfen  \n"
        maske.felder["memo"].setze_wert(text)
        maske.berechnen_knopf.click()
        maske._speichern()
        vorher = self.daten.zuchtserie_laden(2)
        self.assertEqual(vorher.memo.partition("\n")[2], text)
        maske = ZuchtserieMaske(self.daten, vorher)
        maske.felder["datum"].setze_wert(date(2026, 6, 1))
        self.assertIn("Zellen umsetzen ab 12.06.2026", maske.termine.text())
        self.assertEqual(self.daten.zuchtserie_laden(2), vorher)
        maske._speichern()
        nachher = self.daten.zuchtserie_laden(2)
        self.assertEqual(nachher.schlupf, date(2026, 6, 13))
        self.assertEqual(nachher.memo, "Umlarven am 01.06.2026. Käfigen am 06.06.2026. "
                         "Zellen umsetzen ab 12.06.2026. Schlupf am 13.06.2026.\n" + text)

    def test_plan_nur_auf_wunsch_und_bei_fehlender_rasse(self) -> None:
        maske = ZuchtserieMaske(self.daten)
        memo = maske.felder["memo"]
        memo.setze_wert("  Handnotiz\n")
        maske.felder["datum"].setze_wert(date(2026, 5, 11))
        maske.felder["rasse"].setze_wert("Carnica")
        self.assertIn("23.05.2026", maske.termine.text())
        self.assertEqual(memo.wert(), "  Handnotiz\n")
        maske._berechnen()
        maske.felder["rasse"].setze_wert(None)
        self.assertEqual(memo.wert(), "  Handnotiz\n")
        maske.felder["rasse"].setze_wert("Buckfast")
        self.assertTrue(memo.wert().endswith("Schlupf am 22.05.2026.\n  Handnotiz\n"))

    def test_alte_planzeile_erst_beim_speichern_abgleichen(self) -> None:
        maske = ZuchtserieMaske(self.daten, self.daten.zuchtserie_laden(2))
        maske._berechnen()
        maske._speichern()
        self.daten.zuchtserie_aendern(2, {"rasse": "Buckfast"})
        alt = self.daten.zuchtserie_laden(2)
        maske = ZuchtserieMaske(self.daten, alt)
        self.assertEqual(maske.felder["memo"].wert(), alt.memo)
        self.assertIn("Schlupf am 23.05.2026.", alt.memo)
        maske._speichern()
        self.assertIn("Schlupf am 22.05.2026.", self.daten.zuchtserie_laden(2).memo)

    def test_zuchtserie_bearbeiten_erhaelt_werte(self) -> None:
        vorher = self.daten.zuchtserie_laden(2)
        ZuchtserieMaske(self.daten, vorher)._speichern()
        self.assertEqual(self.daten.zuchtserie_laden(2), vorher)

    def test_nummer_je_serienname_beim_verlassen_und_speichern(self) -> None:
        for name in ("Buckfast 03", "Buckfast 01", "Carnica 09", "Buckfast F1 12", "²"):
            self.daten.zuchtserie_anlegen({"zuchtserie": name, "datum": date.today()})
        maske = ZuchtserieMaske(self.daten)
        feld = maske.felder["zuchtserie"]
        self.assertIn("03", feld.placeholderText())
        feld.setText("Buckfast")
        feld.editingFinished.emit()
        self.assertEqual(feld.text(), "Buckfast 04")
        maske._speichern()
        self.assertIn("Buckfast 04", [s.zuchtserie for s in self.daten.zuchtserien_liste()])
        for text, erwartet in (("Buckfast", "Buckfast 05"), ("Carnica", "Carnica 10"),
                               ("Sommerzucht", "Sommerzucht 01")):
            maske = ZuchtserieMaske(self.daten)
            maske.felder["zuchtserie"].setText(text)
            maske._speichern()
            self.assertEqual(self.daten.zuchtserien_liste()[0].zuchtserie, erwartet)

    def test_serienjahr_und_eigene_nummern(self) -> None:
        for text, erwartet in (("Buckfast 2026", "Buckfast 2026-01"),
                               ("Buckfast 2026", "Buckfast 2026-02"),
                               ("Buckfast 2027", "Buckfast 2027-01"),
                               ("Buckfast 42", "Buckfast 42"), ("07", "07"),
                               ("A" * 29, "A" * 29)):
            with self.subTest(text=text):
                maske = ZuchtserieMaske(self.daten)
                maske.felder["zuchtserie"].setText(text)
                maske._speichern()
                self.assertEqual(self.daten.zuchtserien_liste()[0].zuchtserie, erwartet)

    def test_bestehende_serie_erhaelt_keine_nummer(self) -> None:
        self.daten.zuchtserie_aendern(2, {"zuchtserie": "Sommerzucht"})
        maske = ZuchtserieMaske(self.daten, self.daten.zuchtserie_laden(2))
        maske.felder["zuchtserie"].editingFinished.emit()
        maske._speichern()
        self.assertEqual(self.daten.zuchtserie_laden(2).zuchtserie, "Sommerzucht")

    def test_neue_zuchtserie_ohne_bezeichnung_speichert_nicht(self) -> None:
        anzahl = len(self.daten.zuchtserien_liste())
        maske = ZuchtserieMaske(self.daten)
        self.assertEqual(maske.felder["datum"].wert(), date.today())
        self.assertIn("03", maske.felder["zuchtserie"].placeholderText())
        with patch.object(QMessageBox, "warning") as warnung:
            maske._speichern()
            warnung.assert_called_once()
        self.assertEqual(len(self.daten.zuchtserien_liste()), anzahl)

    def test_modul_listen_und_filter(self) -> None:
        modul = ZuchtModul(self.daten)
        modul.aktualisieren()
        self.assertEqual(modul.zuchtserien.tabelle.rowCount(), 2)
        self.assertEqual(modul.zuchtserien.tabelle.item(0, 0).text(), "02")
        seite = modul.koeniginnen
        self.assertEqual(seite.tabelle.rowCount(), 0)
        modul.unterseiten.setCurrentWidget(seite)
        self.assertEqual(seite.tabelle.rowCount(), 4)  # ohne die inaktive
        seite.nur_aktive.setChecked(False)
        self.assertEqual(seite.tabelle.rowCount(), 5)
        self.assertFalse(seite.bearbeiten_knopf.isEnabled())
        seite.tabelle.selectRow(0)
        self.assertTrue(seite.bearbeiten_knopf.isEnabled())


if __name__ == "__main__":
    unittest.main()
