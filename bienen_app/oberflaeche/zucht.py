"""Modul „Zucht & Königinnen“: Zuchtserien und Königinnen.

Zwei Unterseiten (Reiter) mit je einer Liste: auswählen und „Bearbeiten“
(oder Doppelklick) öffnet die Maske, „Neu“ legt einen Datensatz an.
Kein Löschen – Löschen nur über Navicat.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (QCheckBox, QDialog, QHBoxLayout, QLabel, QPushButton,
                               QTabWidget, QVBoxLayout, QWidget)

from ..datenzugriff import Datenquelle
from .laden import Laden, dialog_laden
from .eingabefelder import datum_text
from .koenigin_maske import KoeniginMaske
from .listenhilfen import (ausgewaehlte_id, tabelle_anlegen, zeile_auswaehlen,
                           zeile_fuellen, zellentext)
from .zuchtserie_maske import ZuchtserieMaske

class ZuchtserienSeite(QWidget):
    SPALTEN = ["Serie", "Datum", "Rasse", "Zuchtstoff", "Pflegevolk",
               "Zellen", "Verschulen", "Schlupf"]

    def __init__(self, daten: Datenquelle) -> None:
        super().__init__()
        self.daten = daten
        self.laden = Laden(self, daten.hintergrund)
        layout = QVBoxLayout(self)
        kopf = QHBoxLayout()
        self.anzahl = QLabel("")
        self.anzahl.setStyleSheet("color: #6b6b6b;")
        neu = QPushButton("Neue Zuchtserie …")
        neu.clicked.connect(self.neu)
        kopf.addWidget(self.anzahl)
        kopf.addStretch(1)
        kopf.addWidget(neu)
        layout.addLayout(kopf)

        self.tabelle = tabelle_anlegen(self.SPALTEN)
        self.tabelle.horizontalHeaderItem(5).setToolTip(
            "Angesetzte / gepflegte / geschlüpfte Zellen")
        self.tabelle.itemSelectionChanged.connect(self._auswahl_geaendert)
        self.tabelle.itemDoubleClicked.connect(lambda _item: self.bearbeiten())
        layout.addWidget(self.tabelle, 1)

        leiste = QHBoxLayout()
        self.bearbeiten_knopf = QPushButton("Zuchtserie bearbeiten …")
        self.bearbeiten_knopf.setEnabled(False)
        self.bearbeiten_knopf.setMinimumHeight(36)
        self.bearbeiten_knopf.clicked.connect(self.bearbeiten)
        leiste.addWidget(self.bearbeiten_knopf)
        leiste.addStretch(1)
        layout.addLayout(leiste)

    def aktualisieren(self, serie_id: int | None = None) -> None:
        if serie_id is None:
            serie_id = ausgewaehlte_id(self.tabelle)
        self.laden.starten(self.daten.zuchtserien_liste,
                           lambda liste: self._anzeigen(liste, serie_id))

    def _anzeigen(self, serien: list, serie_id: int | None) -> None:
        self.tabelle.setRowCount(len(serien))
        for zeile, s in enumerate(serien):
            zahlen = " / ".join(zellentext(z) for z in (s.angesetzt, s.gepflegt, s.geschluepft))
            zeile_fuellen(self.tabelle, zeile, [
                zellentext(s.zuchtserie), datum_text(s.datum), zellentext(s.rasse),
                zellentext(s.zuchtstoff), zellentext(s.pflegevolk), zahlen,
                datum_text(s.verschulen), datum_text(s.schlupf)], s.id)
        self.anzahl.setText(f"{len(serien)} Zuchtserien, neueste zuerst")
        zeile_auswaehlen(self.tabelle, serie_id)
        self._auswahl_geaendert()

    def _auswahl_geaendert(self) -> None:
        self.bearbeiten_knopf.setEnabled(ausgewaehlte_id(self.tabelle) is not None)

    @dialog_laden
    def neu(self) -> None:
        maske = ZuchtserieMaske(self.daten, None, self)
        if maske.exec() == QDialog.Accepted:
            # Erst nach dem Commit liefert die Liste die tatsächlichen Triggertermine.
            self.aktualisieren(maske.neue_id)

    @dialog_laden
    def bearbeiten(self) -> None:
        serie_id = ausgewaehlte_id(self.tabelle)
        if serie_id is None:
            return
        serie = self.daten.zuchtserie_laden(serie_id)
        if ZuchtserieMaske(self.daten, serie, self).exec() == QDialog.Accepted:
            self.aktualisieren(serie_id)


class KoeniginnenSeite(QWidget):
    auswahl_ausgeblendet = Signal()

    SPALTEN = ["Königin", "Jahr", "Rasse", "Zeichnung", "Volk", "Paarung",
               "Züchter", "Status"]

    def __init__(self, daten: Datenquelle) -> None:
        super().__init__()
        self.daten = daten
        self.laden = Laden(self, daten.hintergrund)
        layout = QVBoxLayout(self)
        kopf = QHBoxLayout()
        self.nur_aktive = QCheckBox("Nur aktive Königinnen")
        self.nur_aktive.setChecked(True)
        self.nur_aktive.toggled.connect(lambda _an: self.aktualisieren())
        self.anzahl = QLabel("")
        self.anzahl.setStyleSheet("color: #6b6b6b;")
        neu = QPushButton("Neue Königin …")
        neu.clicked.connect(self.neu)
        kopf.addWidget(self.nur_aktive)
        kopf.addSpacing(12)
        kopf.addWidget(self.anzahl)
        kopf.addStretch(1)
        kopf.addWidget(neu)
        layout.addLayout(kopf)

        self.tabelle = tabelle_anlegen(self.SPALTEN)
        self.tabelle.itemSelectionChanged.connect(self._auswahl_geaendert)
        self.tabelle.itemDoubleClicked.connect(lambda _item: self.bearbeiten())
        layout.addWidget(self.tabelle, 1)

        leiste = QHBoxLayout()
        self.bearbeiten_knopf = QPushButton("Königin bearbeiten …")
        self.bearbeiten_knopf.setEnabled(False)
        self.bearbeiten_knopf.setMinimumHeight(36)
        self.bearbeiten_knopf.clicked.connect(self.bearbeiten)
        leiste.addWidget(self.bearbeiten_knopf)
        leiste.addStretch(1)
        layout.addLayout(leiste)

    def aktualisieren(self, koenigin_id: int | None = None) -> None:
        if koenigin_id is None:
            koenigin_id = ausgewaehlte_id(self.tabelle)
        aktiv = self.nur_aktive.isChecked()
        daten = self.daten
        self.laden.starten(lambda: daten.koenigin_liste(aktiv),
                           lambda liste: self._anzeigen(liste, koenigin_id))

    def _anzeigen(self, koeniginnen: list, koenigin_id: int | None) -> None:
        # Die bisherige Zeilennummer kann nach dem Filtern einer anderen Königin gehören.
        self.tabelle.selectionModel().clear()
        self.tabelle.setRowCount(len(koeniginnen))
        for zeile, k in enumerate(koeniginnen):
            zeile_fuellen(self.tabelle, zeile, [
                zellentext(k.koenigin), zellentext(k.jahr), zellentext(k.rasse), zellentext(k.zeichnung),
                zellentext(k.volk), zellentext(k.art_paarung), zellentext(k.zuechter),
                zellentext(k.status)], k.id)
        art = "aktive Königinnen" if self.nur_aktive.isChecked() else "Königinnen"
        self.anzahl.setText(f"{len(koeniginnen)} {art}, neuester Jahrgang zuerst")
        zeile_auswaehlen(self.tabelle, koenigin_id)
        self._auswahl_geaendert()
        if koenigin_id is not None and ausgewaehlte_id(self.tabelle) is None:
            self.auswahl_ausgeblendet.emit()

    def _auswahl_geaendert(self) -> None:
        self.bearbeiten_knopf.setEnabled(ausgewaehlte_id(self.tabelle) is not None)

    @dialog_laden
    def neu(self) -> None:
        maske = KoeniginMaske(self.daten, None, self)
        if maske.exec() == QDialog.Accepted:
            self.aktualisieren(maske.neue_id)

    @dialog_laden
    def bearbeiten(self) -> None:
        koenigin_id = ausgewaehlte_id(self.tabelle)
        if koenigin_id is None:
            return
        koenigin = self.daten.koenigin_laden(koenigin_id)
        if KoeniginMaske(self.daten, koenigin, self).exec() == QDialog.Accepted:
            # Eine gerade auf „inaktiv“ gesetzte Königin verschwindet bei
            # „Nur aktive“ aus der Liste; das ist gewollt.
            self.aktualisieren(koenigin_id)


class ZuchtModul(QWidget):
    zurueck = Signal()

    def __init__(self, daten: Datenquelle) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)

        self.zurueck_knopf = QPushButton("← Modulauswahl")
        self.zurueck_knopf.clicked.connect(self.zurueck.emit)
        layout.addWidget(self.zurueck_knopf, alignment=Qt.AlignLeft)

        titel = QLabel("Zucht & Königinnen")
        schrift = QFont()
        schrift.setPointSize(18)
        schrift.setBold(True)
        titel.setFont(schrift)
        layout.addWidget(titel)

        self.zuchtserien = ZuchtserienSeite(daten)
        self.koeniginnen = KoeniginnenSeite(daten)
        self.koeniginnen.auswahl_ausgeblendet.connect(self.zurueck.emit)
        self.unterseiten = QTabWidget()
        self.unterseiten.addTab(self.zuchtserien, "Zuchtserien")
        self.unterseiten.addTab(self.koeniginnen, "Königinnen")
        self.unterseiten.currentChanged.connect(self.aktualisieren)
        layout.addWidget(self.unterseiten, 1)

    def aktualisieren(self) -> None:
        self.unterseiten.currentWidget().aktualisieren()
