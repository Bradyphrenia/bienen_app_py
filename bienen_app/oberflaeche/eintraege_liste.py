"""Eintragsliste eines Volkes: Datum und Art, neueste zuerst.

Ein Klick öffnet den Eintrag in derselben Maske wie bei der Neuanlage.
Keine Löschfunktion – Löschen nur über Navicat.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QLabel, QListWidget,
                               QListWidgetItem, QVBoxLayout, QWidget)

from ..datenzugriff import BeispielDatenquelle
from ..modelle import ART_ANZEIGE, Volk
from ..regeln import eintraege_der_belegung
from .eingabefelder import datum_text
from .eintrag_maske import EintragMaske


class EintraegeListe(QDialog):
    def __init__(self, daten: BeispielDatenquelle, volk: Volk,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.daten = daten
        self.volk = volk
        self.geaendert = False
        self._maske_offen = False
        self.setWindowTitle(f"Einträge – {volk.volk}")
        self.resize(420, 460)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f"<b>Einträge von {volk.volk}</b> "
                                f"(seit {datum_text(volk.erstellt)}) – "
                                "zum Bearbeiten anklicken"))
        self.liste = QListWidget()
        self.liste.itemActivated.connect(self._oeffnen)
        self.liste.itemClicked.connect(self._oeffnen)
        layout.addWidget(self.liste)
        knoepfe = QDialogButtonBox(QDialogButtonBox.Close)
        knoepfe.button(QDialogButtonBox.Close).setText("Schließen")
        knoepfe.rejected.connect(self.reject)
        layout.addWidget(knoepfe)
        self._fuellen()

    def _fuellen(self) -> None:
        self.liste.clear()
        # Nur Einträge der aktuellen Belegung – frühere Völker gleichen Namens
        # gehören nicht dazu.
        eintraege = eintraege_der_belegung(
            self.daten.eintraege_zum_namen(self.volk.volk), self.volk)
        for eintrag in eintraege:
            text = f"{datum_text(eintrag.wert('datum'))}    {ART_ANZEIGE[eintrag.art]}"
            item = QListWidgetItem(text)
            # Art + id merken (id bleibt im Hintergrund, wird nicht angezeigt).
            item.setData(Qt.UserRole, (eintrag.art, eintrag.id))
            self.liste.addItem(item)
        if not eintraege:
            self.liste.addItem("Noch keine Einträge für dieses Volk.")

    def _oeffnen(self, item: QListWidgetItem) -> None:
        schluessel = item.data(Qt.UserRole)
        # Klick und Aktivieren (Enter/Doppelklick) sollen die Maske nur einmal öffnen.
        if not schluessel or self._maske_offen:
            return
        self._maske_offen = True
        try:
            art, eintrag_id = schluessel
            eintrag = self.daten.eintrag_laden(art, eintrag_id)
            maske = EintragMaske(self.daten, self.volk, art, eintrag, self)
            if maske.exec() == QDialog.Accepted:
                self.geaendert = True
                self._fuellen()
        finally:
            self._maske_offen = False
