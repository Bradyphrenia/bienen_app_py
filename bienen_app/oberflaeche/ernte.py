"""Modul „Ernte, Schleudern & Abfüllen“.

Drei Unterseiten (Reiter) mit je einer Liste, neueste zuerst: auswählen und
„Bearbeiten“ (oder Doppelklick) öffnet die Maske, „Neu“ legt einen
Datensatz an. Kein Löschen – Löschen nur über Navicat.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QPushButton, QTabWidget,
                               QVBoxLayout, QWidget)

from ..datenzugriff import BeispielDatenquelle
from .eingabefelder import datum_text
from .ernte_masken import AbfuellungMaske, ErnteMaske, SchleuderungMaske
from .listenhilfen import (ausgewaehlte_id, tabelle_anlegen, zeile_auswaehlen,
                           zeile_fuellen, zellentext)

TITEL_ERNTE = "Ernte, Schleudern & Abfüllen"


def _menge_text(menge: int | None, einheit: str | None) -> str:
    if menge is None:
        return "—"
    return f"{menge} {einheit or ''}".strip()


def _prozent_text(wert: float | None) -> str:
    return "—" if wert is None else f"{wert:g} %".replace(".", ",")


class _ListenSeite(QWidget):
    """Liste mit „Neu …“ oben und „… bearbeiten“ unten (gemeinsamer Aufbau)."""

    SPALTEN: list[str] = []
    NEU_TEXT = ""
    BEARBEITEN_TEXT = ""

    def __init__(self, daten: BeispielDatenquelle) -> None:
        super().__init__()
        self.daten = daten
        layout = QVBoxLayout(self)
        kopf = QHBoxLayout()
        self.anzahl = QLabel("")
        self.anzahl.setStyleSheet("color: #6b6b6b;")
        neu = QPushButton(self.NEU_TEXT)
        neu.clicked.connect(self.neu)
        kopf.addWidget(self.anzahl)
        kopf.addStretch(1)
        kopf.addWidget(neu)
        layout.addLayout(kopf)

        self.tabelle = tabelle_anlegen(self.SPALTEN)
        self.tabelle.itemSelectionChanged.connect(self._auswahl_geaendert)
        self.tabelle.itemDoubleClicked.connect(lambda _item: self.bearbeiten())
        layout.addWidget(self.tabelle, 1)

        leiste = QHBoxLayout()
        self.bearbeiten_knopf = QPushButton(self.BEARBEITEN_TEXT)
        self.bearbeiten_knopf.setMinimumHeight(36)
        self.bearbeiten_knopf.clicked.connect(self.bearbeiten)
        leiste.addWidget(self.bearbeiten_knopf)
        leiste.addStretch(1)
        layout.addLayout(leiste)
        self.aktualisieren()

    def _auswahl_geaendert(self) -> None:
        self.bearbeiten_knopf.setEnabled(ausgewaehlte_id(self.tabelle) is not None)

    def _maske_oeffnen(self, maske: QDialog, datensatz_id: int | None) -> None:
        if maske.exec() == QDialog.Accepted:
            self.aktualisieren(datensatz_id)

    def aktualisieren(self, datensatz_id: int | None = None) -> None:
        raise NotImplementedError

    def neu(self) -> None:
        raise NotImplementedError

    def bearbeiten(self) -> None:
        raise NotImplementedError


class ErntenSeite(_ListenSeite):
    SPALTEN = ["Datum", "Volk", "Honigsorte", "Menge"]
    NEU_TEXT = "Neue Ernte …"
    BEARBEITEN_TEXT = "Ernte bearbeiten …"

    def aktualisieren(self, datensatz_id: int | None = None) -> None:
        if datensatz_id is None:
            datensatz_id = ausgewaehlte_id(self.tabelle)
        ernten = self.daten.ernten_liste()
        self.tabelle.setRowCount(len(ernten))
        for zeile, e in enumerate(ernten):
            zeile_fuellen(self.tabelle, zeile, [
                datum_text(e.datum), zellentext(e.volk), zellentext(e.honigsorte),
                _menge_text(e.menge, e.einheit)], e.id)
        self.anzahl.setText(f"{len(ernten)} Ernten, neueste zuerst")
        zeile_auswaehlen(self.tabelle, datensatz_id)
        self._auswahl_geaendert()

    def neu(self) -> None:
        self._maske_oeffnen(ErnteMaske(self.daten, None, self), None)

    def bearbeiten(self) -> None:
        ernte_id = ausgewaehlte_id(self.tabelle)
        if ernte_id is not None:
            self._maske_oeffnen(ErnteMaske(self.daten, self.daten.ernte_laden(ernte_id),
                                           self), ernte_id)


class SchleuderungenSeite(_ListenSeite):
    SPALTEN = ["Datum", "Stand", "Honigsorte", "Charge", "Menge", "Wassergehalt", "Notiz"]
    NEU_TEXT = "Neue Schleuderung …"
    BEARBEITEN_TEXT = "Schleuderung bearbeiten …"

    def aktualisieren(self, datensatz_id: int | None = None) -> None:
        if datensatz_id is None:
            datensatz_id = ausgewaehlte_id(self.tabelle)
        schleuderungen = self.daten.schleuderungen_liste()
        self.tabelle.setRowCount(len(schleuderungen))
        for zeile, s in enumerate(schleuderungen):
            zeile_fuellen(self.tabelle, zeile, [
                datum_text(s.datum), zellentext(s.stand), zellentext(s.honigsorte),
                zellentext(s.charge), zellentext(s.menge), _prozent_text(s.wassergehalt),
                zellentext(s.memo)], s.id)
            if s.memo:
                self.tabelle.item(zeile, 6).setToolTip(s.memo)
        self.anzahl.setText(f"{len(schleuderungen)} Schleuderungen, neueste zuerst")
        zeile_auswaehlen(self.tabelle, datensatz_id)
        self._auswahl_geaendert()

    def neu(self) -> None:
        self._maske_oeffnen(SchleuderungMaske(self.daten, None, self), None)

    def bearbeiten(self) -> None:
        schleuderung_id = ausgewaehlte_id(self.tabelle)
        if schleuderung_id is not None:
            eintrag = self.daten.schleuderung_laden(schleuderung_id)
            self._maske_oeffnen(SchleuderungMaske(self.daten, eintrag, self), schleuderung_id)


class AbfuellungenSeite(_ListenSeite):
    SPALTEN = ["Datum", "Charge", "Honigsorte", "Behälter", "Anzahl", "Wassergehalt"]
    NEU_TEXT = "Neue Abfüllung …"
    BEARBEITEN_TEXT = "Abfüllung bearbeiten …"

    def aktualisieren(self, datensatz_id: int | None = None) -> None:
        if datensatz_id is None:
            datensatz_id = ausgewaehlte_id(self.tabelle)
        abfuellungen = self.daten.abfuellungen_liste()
        self.tabelle.setRowCount(len(abfuellungen))
        for zeile, a in enumerate(abfuellungen):
            zeile_fuellen(self.tabelle, zeile, [
                datum_text(a.datum), zellentext(a.charge), zellentext(a.honigsorte),
                zellentext(a.honigbehaelter), zellentext(a.anzahl),
                _prozent_text(a.wassergehalt)], a.id)
        self.anzahl.setText(f"{len(abfuellungen)} Abfüllungen, neueste zuerst")
        zeile_auswaehlen(self.tabelle, datensatz_id)
        self._auswahl_geaendert()

    def neu(self) -> None:
        self._maske_oeffnen(AbfuellungMaske(self.daten, None, self), None)

    def bearbeiten(self) -> None:
        abfuellung_id = ausgewaehlte_id(self.tabelle)
        if abfuellung_id is not None:
            self._maske_oeffnen(AbfuellungMaske(
                self.daten, self.daten.abfuellung_laden(abfuellung_id), self), abfuellung_id)


class ErnteModul(QWidget):
    zurueck = Signal()

    def __init__(self, daten: BeispielDatenquelle) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)

        self.zurueck_knopf = QPushButton("← Modulauswahl")
        self.zurueck_knopf.clicked.connect(self.zurueck.emit)
        layout.addWidget(self.zurueck_knopf, alignment=Qt.AlignLeft)

        titel = QLabel(TITEL_ERNTE)
        schrift = QFont()
        schrift.setPointSize(18)
        schrift.setBold(True)
        titel.setFont(schrift)
        layout.addWidget(titel)

        self.ernten = ErntenSeite(daten)
        self.schleuderungen = SchleuderungenSeite(daten)
        self.abfuellungen = AbfuellungenSeite(daten)
        self.unterseiten = QTabWidget()
        self.unterseiten.addTab(self.ernten, "Ernte")
        self.unterseiten.addTab(self.schleuderungen, "Schleuderung")
        self.unterseiten.addTab(self.abfuellungen, "Abfüllung")
        layout.addWidget(self.unterseiten, 1)

    def aktualisieren(self) -> None:
        self.ernten.aktualisieren()
        self.schleuderungen.aktualisieren()
        self.abfuellungen.aktualisieren()
