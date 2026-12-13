"""Maske für Durchsicht, Behandlung und Fütterung – Neuanlage und Korrektur.

Eine Maske für alle drei Arten: oben die gemeinsamen Felder (von
``durchsicht`` geerbt), darunter die Zusatzfelder der jeweiligen Art.
Felder werden in ``_gemeinsame_felder_anlegen`` bzw.
``_behandlung_felder_anlegen``/``_fuetterung_felder_anlegen`` geändert.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QFormLayout,
                               QGroupBox, QHBoxLayout, QLabel, QMessageBox,
                               QPlainTextEdit, QPushButton, QToolButton,
                               QVBoxLayout, QWidget)

from ..datenzugriff import Datenquelle, SpeicherFehler
from .laden import Laden
from ..modelle import (ART_ANZEIGE, BEHANDLUNG, FUETTERUNG, Eintrag, Volk,
                       felder_der_art)
from ..regeln import eintragsdatum_pruefen, letzte_bewertung
from .eingabefelder import (EingabeFehler, AuswahlFeld, BewertungsFeld, DatumFeld,
                            GanzzahlFeld, JaNeinFeld, KommazahlFeld, TextFeld,
                            datum_text)

log = logging.getLogger(__name__)


class MemoFeld(QPlainTextEdit):
    def __init__(self) -> None:
        super().__init__()
        self.setFixedHeight(64)
        self.setTabChangesFocus(True)

    def wert(self) -> str | None:
        return self.toPlainText().strip() or None

    def setze_wert(self, wert: str | None) -> None:
        self.setPlainText(wert or "")


class EintragMaske(QDialog):
    def __init__(self, daten: Datenquelle, volk: Volk, art: str,
                 vorhandener_eintrag: Eintrag | None = None,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.daten = daten
        self.laden = Laden(self, daten.hintergrund)
        self.volk = volk
        self.art = art
        self.eintrag = vorhandener_eintrag
        self.felder: dict[str, QWidget] = {}
        bearbeiten = vorhandener_eintrag is not None

        titel = "Eintrag bearbeiten" if bearbeiten else f"Neue {ART_ANZEIGE[art]}"
        self.setWindowTitle(f"{titel} – {volk.volk}")
        self.setMinimumWidth(520)

        layout = QVBoxLayout(self)
        kopf = QLabel(f"<b>{titel}</b>: {ART_ANZEIGE[art]} · {volk.volk}"
                      f" · Stand {volk.stand or '—'}")
        layout.addWidget(kopf)

        layout.addWidget(self._gemeinsame_felder_anlegen())
        if art == BEHANDLUNG:
            layout.addWidget(self._behandlung_felder_anlegen())
        elif art == FUETTERUNG:
            layout.addWidget(self._fuetterung_felder_anlegen())

        knoepfe = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        knoepfe.button(QDialogButtonBox.Save).setText(
            "Änderungen speichern" if bearbeiten else "Speichern")
        knoepfe.button(QDialogButtonBox.Cancel).setText("Abbrechen")
        knoepfe.accepted.connect(self._speichern)
        knoepfe.rejected.connect(self.reject)
        layout.addWidget(knoepfe)

        if bearbeiten:
            for name in felder_der_art(art):
                if name in self.felder:
                    self.felder[name].setze_wert(vorhandener_eintrag.wert(name))
        # Stand nach dem Laden merken, um ungespeicherte Änderungen zu erkennen.
        self._ausgangswerte = self._werte_sammeln()

    # ------------------------------------------------------------------
    # Feldgruppen
    # ------------------------------------------------------------------
    def _gemeinsame_felder_anlegen(self) -> QGroupBox:
        gruppe = QGroupBox("Beobachtungen und Bewertung")
        form = QFormLayout(gruppe)
        f = self.felder
        f["datum"] = DatumFeld()  # heute vorbelegt, für Nachträge änderbar
        f["koenigin"] = JaNeinFeld()
        f["stifte"] = JaNeinFeld()
        f["offene"] = JaNeinFeld()
        f["verdeckelte"] = JaNeinFeld()
        f["weiselzelle"] = JaNeinFeld()
        f["spielnaepfe"] = JaNeinFeld()
        f["anz_brutwaben"] = GanzzahlFeld(maximum=32767)
        f["sanftmut"] = BewertungsFeld()
        f["volksstaerke"] = BewertungsFeld()
        f["memo"] = MemoFeld()

        form.addRow("Datum", f["datum"])
        form.addRow("Königin gesehen", f["koenigin"])
        form.addRow("Stifte", f["stifte"])
        form.addRow("Offene Brut", f["offene"])
        form.addRow("Verdeckelte Brut", f["verdeckelte"])
        form.addRow("Weiselzelle", f["weiselzelle"])
        form.addRow("Spielnäpfe", f["spielnaepfe"])
        form.addRow("Anzahl Brutwaben", f["anz_brutwaben"])
        form.addRow("Sanftmut (1–5)", f["sanftmut"])
        form.addRow("Volksstärke (1–5)", f["volksstaerke"])

        uebernehmen = QPushButton("Letzte Bewertung übernehmen")
        uebernehmen.clicked.connect(self._letzte_bewertung_uebernehmen)
        self.uebernahme_hinweis = QLabel("")
        self.uebernahme_hinweis.setStyleSheet("color: #6b6b6b;")
        zeile = QHBoxLayout()
        zeile.addWidget(uebernehmen)
        zeile.addWidget(self.uebernahme_hinweis, 1)
        form.addRow("", zeile)
        form.addRow("Notiz", f["memo"])
        return gruppe

    def _behandlung_felder_anlegen(self) -> QGroupBox:
        gruppe = QGroupBox("Behandlung")
        form = QFormLayout(gruppe)
        f = self.felder
        # Für Krankheit ist noch keine feste Auswahlliste vereinbart -> Freitext.
        f["krankheit"] = TextFeld(max_laenge=30)
        f["behandlung"] = AuswahlFeld(self.daten.behandlungsmittel())
        f["anwendungsform"] = AuswahlFeld(self.daten.anwendungsformen())
        f["menge"] = GanzzahlFeld()
        f["mengeneinheit"] = AuswahlFeld(self.daten.mengeneinheiten())
        # Konzentration in Prozent, z. B. Oxalsäure 3,5 % oder Ameisensäure 60 %
        # bzw. 85 % (organische Säuren in unterschiedlichen Konzentrationen;
        # Hinweis des Nutzers, 12. Dezember 2026). Spalte behandlung.konzentration.
        f["konzentration"] = KommazahlFeld(maximum=100, bezeichnung="Konzentration")
        form.addRow("Krankheit", f["krankheit"])
        form.addRow("Behandlungsmittel", f["behandlung"])
        form.addRow("Anwendungsform", f["anwendungsform"])
        form.addRow("Menge", f["menge"])
        form.addRow("Mengeneinheit", f["mengeneinheit"])
        form.addRow("Konzentration (%)", f["konzentration"])

        # Selten genutzte Angaben: zunächst eingeklappt.
        aufklappen = QToolButton()
        aufklappen.setText("Weitere Arzneimittelangaben")
        aufklappen.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        aufklappen.setArrowType(Qt.RightArrow)
        aufklappen.setCheckable(True)
        bereich = QWidget()
        bereich_form = QFormLayout(bereich)
        bereich_form.setContentsMargins(16, 0, 0, 0)
        # Wartezeit in Tagen zwischen Behandlung und Ernte (vom Nutzer, 12.12.2026).
        f["wartezeit"] = GanzzahlFeld(maximum=32767)
        f["zulassungsnummer"] = GanzzahlFeld()
        f["meldepflicht"] = JaNeinFeld()
        bereich_form.addRow("Wartezeit (Tage)", f["wartezeit"])
        bereich_form.addRow("Zulassungsnummer", f["zulassungsnummer"])
        bereich_form.addRow("Meldepflicht", f["meldepflicht"])
        bereich.setVisible(False)

        def umschalten(offen: bool) -> None:
            bereich.setVisible(offen)
            aufklappen.setArrowType(Qt.DownArrow if offen else Qt.RightArrow)
            self.adjustSize()

        aufklappen.toggled.connect(umschalten)
        form.addRow(aufklappen)
        form.addRow(bereich)
        return gruppe

    def _fuetterung_felder_anlegen(self) -> QGroupBox:
        gruppe = QGroupBox("Fütterung")
        form = QFormLayout(gruppe)
        f = self.felder
        f["futter"] = AuswahlFeld(self.daten.futtersorten())
        f["menge"] = GanzzahlFeld(maximum=32767)
        f["mengeneinheit"] = AuswahlFeld(self.daten.mengeneinheiten())
        f["winterfutter"] = JaNeinFeld()
        form.addRow("Futter", f["futter"])
        form.addRow("Menge", f["menge"])
        form.addRow("Mengeneinheit", f["mengeneinheit"])
        form.addRow("Winterfutter", f["winterfutter"])
        return gruppe

    # ------------------------------------------------------------------
    # Abläufe
    # ------------------------------------------------------------------
    def _letzte_bewertung_uebernehmen(self) -> None:
        """Füllt nur Sanftmut und Volksstärke, jeweils aus eigener Quelle."""
        daten, volk = self.daten, self.volk
        vorher = {feld: self.felder[feld].wert() for feld in ("sanftmut", "volksstaerke")}
        self.laden.starten(lambda: daten.eintraege(volk),
                           lambda liste: self._bewertung_setzen(liste, vorher))

    def _bewertung_setzen(self, eintraege: list[Eintrag], vorher: dict) -> None:
        if self.eintrag is not None:
            # Den gerade bearbeiteten Eintrag nicht als seine eigene Quelle nutzen.
            eintraege = [e for e in eintraege
                         if not (e.art == self.eintrag.art and e.id == self.eintrag.id)]
        hinweise = []
        for feld, name in (("sanftmut", "Sanftmut"), ("volksstaerke", "Volksstärke")):
            if self.felder[feld].wert() != vorher[feld]:
                # Während der Abfrage eingegebene Werte haben Vorrang.
                hinweise.append(f"{name}: Eingabe beibehalten")
                continue
            bewertung = letzte_bewertung(eintraege, self.volk, feld)
            if bewertung is None:
                hinweise.append(f"{name}: keine")
                continue
            self.felder[feld].setze_wert(bewertung.wert)
            hinweise.append(f"{name} {bewertung.wert} vom {datum_text(bewertung.datum)}")
        self.uebernahme_hinweis.setText(" · ".join(hinweise))

    def _werte_sammeln(self) -> dict:
        werte = {name: feld.wert() for name, feld in self.felder.items()}
        werte["volk"] = self.volk.volk  # ausgewähltes Volk wird übernommen
        return werte

    def _speichern(self) -> None:
        try:
            werte = self._werte_sammeln()
            # Nur die gewählte Belegung zählt, nicht ein früheres gleichnamiges Volk.
            meldung = eintragsdatum_pruefen(werte["datum"], self.volk)
            if meldung:
                self.felder["datum"].setFocus()
                raise EingabeFehler(meldung)
            if self.eintrag is None:
                self.daten.eintrag_anlegen(self.art, werte)
            else:
                self.daten.eintrag_aendern(self.art, self.eintrag.id, werte)
        except (SpeicherFehler, EingabeFehler) as fehler:
            QMessageBox.warning(self, "Nicht gespeichert", str(fehler))
            return
        except Exception:
            log.exception("Unerwarteter Fehler beim Speichern")
            QMessageBox.critical(self, "Nicht gespeichert",
                                 "Der Eintrag konnte nicht gespeichert werden. "
                                 "Details stehen im Protokoll.")
            return
        self.accept()

    def reject(self) -> None:
        # Vorläufige Entscheidung: vor dem Verwerfen von Änderungen nachfragen.
        try:
            geaendert = self._werte_sammeln() != self._ausgangswerte
        except EingabeFehler:
            # Auch eine unvollständige Zahl ist eine ungespeicherte Änderung.
            geaendert = True
        if geaendert:
            antwort = QMessageBox.question(
                self, "Änderungen verwerfen?",
                "Es gibt ungespeicherte Angaben. Wirklich schließen?")
            if antwort != QMessageBox.Yes:
                return
        super().reject()
