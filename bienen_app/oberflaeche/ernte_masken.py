"""Masken für Ernte, Schleuderung und Abfüllung – Neuanlage und Korrektur.

Felder werden hier und in den Feldlisten in ``modelle.py`` geändert. Alle Masken folgen demselben
Muster wie die Volkmaske: Speichern prüft, Abbrechen fragt bei Änderungen nach.
"""

from __future__ import annotations

import logging

from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QFormLayout, QMessageBox,
                               QVBoxLayout, QWidget)

from ..datenzugriff import Datenquelle, SpeicherFehler
from ..modelle import (ABFUELLUNG_FELDER, ERNTE_FELDER, SCHLEUDERUNG_FELDER,
                       Abfuellung, Ernte, Schleuderung)
from .eingabefelder import (EingabeFehler, AuswahlFeld, DatumFeld, GanzzahlFeld,
                            KommazahlFeld, TextFeld)
from .eintrag_maske import MemoFeld

log = logging.getLogger(__name__)


class _Maske(QDialog):
    """Gemeinsamer Ablauf: Felder anzeigen, speichern, Verwerfen nachfragen."""

    def _aufbauen(self, beschriftungen: list[tuple[str, str]], datensatz,
                  feldnamen: list[str]) -> None:
        form = QFormLayout()
        for name, beschriftung in beschriftungen:
            form.addRow(beschriftung, self.felder[name])
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        if datensatz is not None:
            for name in feldnamen:
                self.felder[name].setze_wert(getattr(datensatz, name))
        knoepfe = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        knoepfe.button(QDialogButtonBox.Save).setText(
            "Änderungen speichern" if datensatz is not None else "Speichern")
        knoepfe.button(QDialogButtonBox.Cancel).setText("Abbrechen")
        knoepfe.accepted.connect(self._speichern)
        knoepfe.rejected.connect(self.reject)
        layout.addWidget(knoepfe)
        self._ausgangswerte = self._werte_sammeln()

    def _werte_sammeln(self) -> dict:
        return {name: feld.wert() for name, feld in self.felder.items()}

    def _sichern(self, werte: dict) -> None:
        raise NotImplementedError

    def _speichern(self) -> None:
        try:
            self._sichern(self._werte_sammeln())
        except (SpeicherFehler, EingabeFehler) as fehler:
            QMessageBox.warning(self, "Nicht gespeichert", str(fehler))
            return
        except Exception:
            log.exception("Unerwarteter Fehler beim Speichern (%s)", self.windowTitle())
            QMessageBox.critical(self, "Nicht gespeichert",
                                 "Die Angaben konnten nicht gespeichert werden. "
                                 "Details stehen im Protokoll.")
            return
        self.accept()

    def reject(self) -> None:
        try:
            geaendert = self._werte_sammeln() != self._ausgangswerte
        except EingabeFehler:
            geaendert = True  # auch eine unvollständige Zahl ist eine Änderung
        if geaendert:
            antwort = QMessageBox.question(
                self, "Änderungen verwerfen?",
                "Es gibt ungespeicherte Angaben. Wirklich schließen?")
            if antwort != QMessageBox.Yes:
                return
        super().reject()


class ErnteMaske(_Maske):
    def __init__(self, daten: Datenquelle, ernte: Ernte | None = None,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.daten = daten
        self.ernte = ernte
        self.setWindowTitle("Ernte bearbeiten" if ernte else "Neue Ernte")
        self.setMinimumWidth(400)
        self.felder = {
            "datum": DatumFeld(),  # Pflicht, heute vorbelegt
            "volk": AuswahlFeld(daten.volksnamen()),
            "honigsorte": AuswahlFeld(daten.ernte_honigsorten()),
            "menge": GanzzahlFeld(),
            "einheit": AuswahlFeld(daten.ernte_einheiten()),
        }
        if ernte is None:
            # Alle Ernten in „biene“ sind in kg erfasst – als Vorschlag, änderbar.
            if "kg" in daten.ernte_einheiten():
                self.felder["einheit"].setze_wert("kg")
        self._aufbauen([("datum", "Datum"), ("volk", "Volk"),
                        ("honigsorte", "Honigsorte"), ("menge", "Menge"),
                        ("einheit", "Einheit")], ernte, ERNTE_FELDER)

    def _sichern(self, werte: dict) -> None:
        if self.ernte is None:
            self.neue_id = self.daten.ernte_anlegen(werte)
        else:
            self.daten.ernte_aendern(self.ernte.id, werte)


class SchleuderungMaske(_Maske):
    def __init__(self, daten: Datenquelle, schleuderung: Schleuderung | None = None,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.daten = daten
        self.schleuderung = schleuderung
        self.setWindowTitle("Schleuderung bearbeiten" if schleuderung else "Neue Schleuderung")
        self.setMinimumWidth(440)
        self.felder = {
            "datum": DatumFeld(),
            "stand": AuswahlFeld(daten.schleuderung_staende()),
            "honigsorte": AuswahlFeld(daten.schleuderung_honigsorten()),
            "charge": TextFeld(max_laenge=10),
            "menge": GanzzahlFeld(maximum=32767),
            "wassergehalt": KommazahlFeld(maximum=100, bezeichnung="Wassergehalt"),
            "memo": MemoFeld(),
        }
        self._aufbauen([("datum", "Datum"), ("stand", "Stand"),
                        ("honigsorte", "Honigsorte"), ("charge", "Charge"),
                        ("menge", "Menge"), ("wassergehalt", "Wassergehalt (%)"),
                        ("memo", "Notiz")], schleuderung, SCHLEUDERUNG_FELDER)

    def _sichern(self, werte: dict) -> None:
        if self.schleuderung is None:
            self.neue_id = self.daten.schleuderung_anlegen(werte)
        else:
            self.daten.schleuderung_aendern(self.schleuderung.id, werte)


class AbfuellungMaske(_Maske):
    def __init__(self, daten: Datenquelle, abfuellung: Abfuellung | None = None,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.daten = daten
        self.abfuellung = abfuellung
        self.setWindowTitle("Abfüllung bearbeiten" if abfuellung else "Neue Abfüllung")
        self.setMinimumWidth(400)
        self.felder = {
            "datum": DatumFeld(),  # Pflicht, heute vorbelegt
            # Charge: Freitext, in den Daten römische Zahlen („III“), char(10).
            "charge": TextFeld(max_laenge=10),
            "honigsorte": AuswahlFeld(daten.abfuellung_honigsorten()),
            "honigbehaelter": AuswahlFeld(daten.honigbehaelter()),
            "anzahl": GanzzahlFeld(maximum=32767),
            "wassergehalt": KommazahlFeld(maximum=100, bezeichnung="Wassergehalt"),
        }
        self._aufbauen([("datum", "Datum"), ("charge", "Charge"),
                        ("honigsorte", "Honigsorte"), ("honigbehaelter", "Behälter"),
                        ("anzahl", "Anzahl"), ("wassergehalt", "Wassergehalt (%)")],
                       abfuellung, ABFUELLUNG_FELDER)

    def _sichern(self, werte: dict) -> None:
        if self.abfuellung is None:
            self.neue_id = self.daten.abfuellung_anlegen(werte)
        else:
            self.daten.abfuellung_aendern(self.abfuellung.id, werte)
