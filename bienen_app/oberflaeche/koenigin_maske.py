"""Maske zum Anlegen und Bearbeiten einer Königin (Tabelle ``koenigin``).

Felder werden hier und in ``modelle.KOENIGIN_FELDER`` geändert.
"""

from __future__ import annotations

import logging

from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QFormLayout, QLabel,
                               QMessageBox, QVBoxLayout, QWidget)

from ..datenzugriff import BeispielDatenquelle, SpeicherFehler
from ..modelle import KOENIGIN_FELDER, Koenigin
from .eingabefelder import (EingabeFehler, AuswahlFeld, GanzzahlFeld, JahrFeld,
                            OptionalesDatumFeld, TextFeld)
from .eintrag_maske import MemoFeld

log = logging.getLogger(__name__)


class KoeniginMaske(QDialog):
    def __init__(self, daten: BeispielDatenquelle, koenigin: Koenigin | None = None,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.daten = daten
        self.koenigin = koenigin
        bearbeiten = koenigin is not None
        self.setWindowTitle("Königin bearbeiten" if bearbeiten else "Neue Königin")
        self.setMinimumWidth(460)

        self.felder = {
            "koenigin": TextFeld(max_laenge=30),
            "jahr": JahrFeld(),
            "status": AuswahlFeld(daten.koenigin_status()),
            "rasse": AuswahlFeld(daten.rassen()),
            "generation": GanzzahlFeld(),
            "stamm": TextFeld(max_laenge=30),
            "linie": TextFeld(max_laenge=30),
            "zeichnung": AuswahlFeld(daten.zeichnungen()),
            "nummer": GanzzahlFeld(maximum=32767),
            # Wo die Königin sitzt; vorhandene Volksnamen, keine freie Eingabe.
            "volk": AuswahlFeld(daten.volksnamen()),
            "schlupftag": OptionalesDatumFeld("geschlüpft am"),
            "eiablage": OptionalesDatumFeld("Eiablage am"),
            "art_paarung": AuswahlFeld(daten.paarungsarten()),
            "belegstelle": TextFeld(max_laenge=30),
            "zuechter": AuswahlFeld(daten.zuechter_kuerzel()),
            "bemerkungen": MemoFeld(),
        }
        form = QFormLayout()
        form.addRow("Name", self.felder["koenigin"])
        form.addRow("Jahr", self.felder["jahr"])
        form.addRow("Status", self.felder["status"])
        form.addRow("Rasse", self.felder["rasse"])
        form.addRow("Generation", self.felder["generation"])
        form.addRow("Stamm", self.felder["stamm"])
        form.addRow("Linie", self.felder["linie"])
        form.addRow("Zeichnung", self.felder["zeichnung"])
        form.addRow("Plättchennummer", self.felder["nummer"])
        form.addRow("Volk", self.felder["volk"])
        form.addRow("Schlupftag", self.felder["schlupftag"])
        form.addRow("Eiablage", self.felder["eiablage"])
        form.addRow("Art der Paarung", self.felder["art_paarung"])
        form.addRow("Belegstelle", self.felder["belegstelle"])
        form.addRow("Züchter", self.felder["zuechter"])
        form.addRow("Bemerkungen", self.felder["bemerkungen"])

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        if bearbeiten:
            for name in KOENIGIN_FELDER:
                self.felder[name].setze_wert(getattr(koenigin, name))
            # Der Name steht in volk.koenigin – nach Anlage nicht umbenennbar.
            self.felder["koenigin"].setEnabled(False)
            hinweis = QLabel("Der Name ist gesperrt, weil Völker über ihn ihrer "
                             "Königin zugeordnet sind. Umbenennen nur über Navicat.")
            hinweis.setWordWrap(True)
            hinweis.setStyleSheet("color: #6b6b6b;")
            layout.addWidget(hinweis)
        else:
            # Wie die Vorgabe der Datenbank (status DEFAULT 'aktiv').
            self.felder["status"].setze_wert("aktiv")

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
            if self.koenigin is None:
                self.daten.koenigin_anlegen(werte)
            else:
                self.daten.koenigin_aendern(self.koenigin.id, werte)
        except (SpeicherFehler, EingabeFehler) as fehler:
            QMessageBox.warning(self, "Nicht gespeichert", str(fehler))
            return
        except Exception:
            log.exception("Unerwarteter Fehler beim Speichern der Königin")
            QMessageBox.critical(self, "Nicht gespeichert",
                                 "Die Königin konnte nicht gespeichert werden. "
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
