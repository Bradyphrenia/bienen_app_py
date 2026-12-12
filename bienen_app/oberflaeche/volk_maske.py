"""Maske zum Anlegen und Bearbeiten eines aktiven Volkes."""

from __future__ import annotations

import logging

from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QFormLayout, QLabel,
                               QMessageBox, QVBoxLayout, QWidget)

from ..datenzugriff import BeispielDatenquelle, SpeicherFehler
from ..modelle import VOLK_FELDER, Volk
from .eingabefelder import (EingabeFehler, AuswahlFeld, DatumFeld, GanzzahlFeld,
                            OptionalesDatumFeld)

log = logging.getLogger(__name__)


class VolkMaske(QDialog):
    def __init__(self, daten: BeispielDatenquelle, volk: Volk | None = None,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.daten = daten
        self.volk = volk
        bearbeiten = volk is not None
        self.setWindowTitle("Volk bearbeiten" if bearbeiten else "Neues Volk")
        self.setMinimumWidth(420)

        self.felder = {
            # Keine automatische Namensbildung: nur vorhandene Namen auswählbar.
            "volk": AuswahlFeld(daten.volksnamen()),
            "nummer": GanzzahlFeld(),
            "stand": AuswahlFeld(daten.staende()),
            "koenigin": AuswahlFeld(daten.koeniginnen()),
            "typ": AuswahlFeld(daten.beutentypen()),
            "raehmchenmass": AuswahlFeld(daten.raehmchenmasse()),
            "erstellt": DatumFeld(),  # Pflicht, heute vorbelegt
            "aufgeloest": OptionalesDatumFeld("aufgelöst am"),
        }
        form = QFormLayout()
        form.addRow("Volksname", self.felder["volk"])
        form.addRow("Nummer", self.felder["nummer"])
        form.addRow("Stand" if bearbeiten else "Stand (Pflichtfeld)", self.felder["stand"])
        form.addRow("Zugeordnete Königin", self.felder["koenigin"])
        form.addRow("Beutentyp", self.felder["typ"])
        form.addRow("Rähmchenmaß", self.felder["raehmchenmass"])
        form.addRow("Erstellt", self.felder["erstellt"])
        form.addRow("Aufgelöst", self.felder["aufgeloest"])

        layout = QVBoxLayout(self)
        if bearbeiten:
            for name in VOLK_FELDER:
                self.felder[name].setze_wert(getattr(volk, name))
            # Nach Anlage nicht umbenennbar.
            self.felder["volk"].setEnabled(False)
            hinweis = QLabel("Ein aufgelöstes Volk verschwindet aus der Übersicht "
                             "und wird danach über Navicat verwaltet.")
            hinweis.setWordWrap(True)
            hinweis.setStyleSheet("color: #6b6b6b;")
            layout.addLayout(form)
            layout.addWidget(hinweis)
        else:
            layout.addLayout(form)

        knoepfe = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        knoepfe.button(QDialogButtonBox.Save).setText(
            "Änderungen speichern" if bearbeiten else "Speichern")
        knoepfe.button(QDialogButtonBox.Cancel).setText("Abbrechen")
        knoepfe.accepted.connect(self._speichern)
        knoepfe.rejected.connect(self.reject)
        layout.addWidget(knoepfe)
        self._ausgangswerte = self._werte_sammeln()

    def _werte_sammeln(self) -> dict:
        return {name: feld.wert() for name, feld in self.felder.items()}

    def _speichern(self) -> None:
        try:
            werte = self._werte_sammeln()
            if self.volk is None:
                self.daten.volk_anlegen(werte)
            else:
                self.daten.volk_aendern(self.volk.id, werte)
        except (SpeicherFehler, EingabeFehler) as fehler:
            QMessageBox.warning(self, "Nicht gespeichert", str(fehler))
            return
        except Exception:
            log.exception("Unerwarteter Fehler beim Speichern des Volkes")
            QMessageBox.critical(self, "Nicht gespeichert",
                                 "Das Volk konnte nicht gespeichert werden. "
                                 "Details stehen im Protokoll.")
            return
        self.accept()

    def reject(self) -> None:
        # Abbrechen, Escape und das Fensterschließen schützen dieselben Angaben.
        try:
            geaendert = self._werte_sammeln() != self._ausgangswerte
        except EingabeFehler:
            geaendert = True
        if geaendert:
            antwort = QMessageBox.question(
                self, "Änderungen verwerfen?",
                "Es gibt ungespeicherte Angaben. Wirklich schließen?")
            if antwort != QMessageBox.Yes:
                return
        super().reject()
