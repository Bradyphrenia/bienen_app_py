"""Völkerübersicht innerhalb des Moduls „Völker & Durchsichten“.

Arbeitsablauf: Volk auswählen -> Durchsicht/Behandlung/Fütterung ->
speichern -> zurück zur Übersicht, die sich dann aktualisiert.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QHBoxLayout,
                               QHeaderView, QLabel, QPushButton,
                               QTableWidget, QTableWidgetItem, QVBoxLayout,
                               QWidget)

from ..datenzugriff import Datenquelle, Volksstand
from .laden import Laden, dialog_laden
from ..modelle import BEHANDLUNG, DURCHSICHT, FUETTERUNG, Bewertung, Volk
from .eingabefelder import datum_text
from .eintraege_liste import EintraegeListe
from .eintrag_maske import EintragMaske
from .volk_maske import VolkMaske

SPALTEN = ["Volk", "Stand", "Sanftmut", "Volksstärke", "Letzte Durchsicht", "Königin"]
GRAU = QColor("#8a8a8a")


def _bewertung_text(bewertung: Bewertung | None) -> str:
    # Wert und Datum gehören zusammen und stehen deshalb in derselben Zelle.
    # Fehlende Werte nicht als 0 zeigen.
    if bewertung is None:
        return "nicht bewertet"
    return f"{bewertung.wert}   ({datum_text(bewertung.datum)})"


class Voelkeruebersicht(QWidget):
    zurueck = Signal()

    def __init__(self, daten: Datenquelle) -> None:
        super().__init__()
        self.daten = daten
        self.laden = Laden(self, daten.hintergrund)
        self.voelker: list[Volk] = []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)

        self.zurueck_knopf = QPushButton("← Modulauswahl")
        self.zurueck_knopf.clicked.connect(self.zurueck.emit)
        layout.addWidget(self.zurueck_knopf, alignment=Qt.AlignLeft)

        kopf = QHBoxLayout()
        titel = QLabel("Völkerübersicht")
        schrift = QFont()
        schrift.setPointSize(18)
        schrift.setBold(True)
        titel.setFont(schrift)
        self.anzahl = QLabel("")
        self.anzahl.setStyleSheet("color: #6b6b6b;")
        neues_volk = QPushButton("Neues Volk …")
        neues_volk.clicked.connect(self._neues_volk)
        kopf.addWidget(titel)
        kopf.addSpacing(12)
        kopf.addWidget(self.anzahl)
        kopf.addStretch(1)
        kopf.addWidget(neues_volk)
        layout.addLayout(kopf)

        self.tabelle = QTableWidget(0, len(SPALTEN))
        self.tabelle.setHorizontalHeaderLabels(SPALTEN)
        self.tabelle.verticalHeader().setVisible(False)
        self.tabelle.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabelle.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tabelle.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabelle.setAlternatingRowColors(True)
        kopfzeile = self.tabelle.horizontalHeader()
        kopfzeile.setSectionResizeMode(QHeaderView.Stretch)
        kopfzeile.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.tabelle.verticalHeader().setDefaultSectionSize(34)
        self.tabelle.itemSelectionChanged.connect(self._auswahl_geaendert)
        layout.addWidget(self.tabelle, 1)

        self.auswahl_text = QLabel("Bitte ein Volk auswählen.")
        layout.addWidget(self.auswahl_text)

        leiste = QHBoxLayout()
        self.knoepfe: list[QPushButton] = []
        for text, aktion in (
            ("Durchsicht", lambda: self._eintrag_neu(DURCHSICHT)),
            ("Behandlung", lambda: self._eintrag_neu(BEHANDLUNG)),
            ("Fütterung", lambda: self._eintrag_neu(FUETTERUNG)),
            ("Einträge", self._eintraege_zeigen),
            ("Volk bearbeiten …", self._volk_bearbeiten),
        ):
            knopf = QPushButton(text)
            knopf.setMinimumHeight(36)
            knopf.clicked.connect(aktion)
            leiste.addWidget(knopf)
            self.knoepfe.append(knopf)
            if text == "Fütterung":
                leiste.addSpacing(24)
        leiste.addStretch(1)
        layout.addLayout(leiste)

        self._auswahl_geaendert()

    # ------------------------------------------------------------------
    def aktualisieren(self, volk_id: int | None = None) -> None:
        """Nur dasselbe Volk wieder auswählen, sonst zurück zur Modulauswahl."""
        if volk_id is None and self.ausgewaehltes_volk():
            volk_id = self.ausgewaehltes_volk().id
        self.laden.starten(self.daten.uebersicht,
                           lambda liste: self._anzeigen(liste, volk_id))

    def _anzeigen(self, liste: list[Volksstand], volk_id: int | None) -> None:
        self.tabelle.selectionModel().clear()
        self.voelker = [stand.volk for stand in liste]
        self.tabelle.setRowCount(len(self.voelker))
        for zeile, stand in enumerate(liste):
            volk = stand.volk
            if volk.erstellt is None:
                # Ohne Erstellungsdatum keine sichere Zuordnung -> nichts raten.
                zellen = [volk.volk, volk.stand or "—", "Erstellungsdatum fehlt",
                          "Erstellungsdatum fehlt", "—", volk.koenigin or "—"]
            else:
                zellen = [
                    volk.volk,
                    volk.stand or "—",
                    _bewertung_text(stand.sanftmut),
                    _bewertung_text(stand.volksstaerke),
                    datum_text(stand.durchsicht),
                    volk.koenigin or "—",
                ]
            for spalte, text in enumerate(zellen):
                item = QTableWidgetItem(text)
                if spalte == 0:
                    schrift = item.font()
                    schrift.setBold(True)
                    item.setFont(schrift)
                if text in ("nicht bewertet", "—", "Erstellungsdatum fehlt"):
                    item.setForeground(GRAU)
                self.tabelle.setItem(zeile, spalte, item)
        staende = {v.stand.strip() for v in self.voelker if v.stand and v.stand.strip()}
        stand_text = "1 Stand" if len(staende) == 1 else f"{len(staende)} Stände"
        self.anzahl.setText(f"{len(self.voelker)} aktive Völker · {stand_text}")
        ziel = next((i for i, v in enumerate(self.voelker) if v.id == volk_id), None)
        if ziel is not None:
            self.tabelle.selectRow(ziel)
        self._auswahl_geaendert()
        if volk_id is not None and ziel is None:
            self.zurueck.emit()

    def ausgewaehltes_volk(self) -> Volk | None:
        zeilen = self.tabelle.selectionModel().selectedRows() if self.tabelle else []
        if not zeilen or zeilen[0].row() >= len(self.voelker):
            return None
        return self.voelker[zeilen[0].row()]

    def _auswahl_geaendert(self) -> None:
        volk = self.ausgewaehltes_volk()
        for knopf in self.knoepfe:
            knopf.setEnabled(volk is not None)
        if volk is None:
            self.auswahl_text.setText("Bitte ein Volk auswählen.")
        else:
            self.auswahl_text.setText(
                f"Ausgewählt: <b>{volk.volk}</b> · Stand {volk.stand or '—'} · "
                f"{volk.typ or '—'} / {volk.raehmchenmass or '—'} · "
                f"seit {datum_text(volk.erstellt)}")

    # ------------------------------------------------------------------
    @dialog_laden
    def _eintrag_neu(self, art: str) -> None:
        volk = self.ausgewaehltes_volk()
        if volk is None:
            return
        if EintragMaske(self.daten, volk, art, None, self).exec() == QDialog.Accepted:
            self.aktualisieren(volk.id)

    def _eintraege_zeigen(self) -> None:
        volk = self.ausgewaehltes_volk()
        if volk is None:
            return
        liste = EintraegeListe(self.daten, volk, self)
        liste.exec()
        if liste.geaendert:
            self.aktualisieren(volk.id)

    @dialog_laden
    def _volk_bearbeiten(self) -> None:
        volk = self.ausgewaehltes_volk()
        if volk is None:
            return
        volk = self.daten.volk_laden(volk.id)
        if VolkMaske(self.daten, volk, self).exec() == QDialog.Accepted:
            self.aktualisieren(volk.id)

    @dialog_laden
    def _neues_volk(self) -> None:
        if VolkMaske(self.daten, None, self).exec() == QDialog.Accepted:
            self.aktualisieren()
