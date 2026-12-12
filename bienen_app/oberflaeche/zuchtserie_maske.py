"""Maske zum Anlegen und Bearbeiten einer Zuchtserie (Tabelle ``zuchtserie``).

Verschulen und Schlupf sind keine Eingabefelder: Die Datenbank berechnet
sie beim Speichern selbst aus Datum und Rasse (Trigger
``trg_setze_zucht_daten``).

„Berechnen“ zeigt alle Termine nach dem Umlarven (Käfigen, Zellen umsetzen,
Schlupf; Regel in ``regeln.zuchtplan``) und schreibt sie als erste Zeile in
die Notiz – das Umsetzen der Zellen hat keine eigene Spalte.
Felder werden hier und in ``modelle.ZUCHTSERIE_FELDER`` geändert.
"""

from __future__ import annotations

import logging

from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout,
                               QLabel, QMessageBox, QPushButton, QVBoxLayout,
                               QWidget)

from ..datenzugriff import BeispielDatenquelle, SpeicherFehler
from ..modelle import ZUCHTSERIE_FELDER, Zuchtplan, Zuchtserie
from ..regeln import zuchtplan, zuchttermine
from .eingabefelder import (EingabeFehler, AuswahlFeld, DatumFeld, GanzzahlFeld,
                            TextFeld, datum_text)
from .eintrag_maske import MemoFeld

log = logging.getLogger(__name__)

# Anfang der Notizzeile, die „Berechnen“ schreibt. Erneutes Berechnen ersetzt
# genau diese Zeile; anderer Notiztext bleibt erhalten.
PLAN_ANFANG = "Umlarven am "


def zuchtplan_text(plan: Zuchtplan) -> str:
    return (f"{PLAN_ANFANG}{datum_text(plan.umlarven)}. "
            f"Käfigen am {datum_text(plan.kaefigen)}. "
            f"Zellen umsetzen ab {datum_text(plan.umsetzen)}. "
            f"Schlupf am {datum_text(plan.schlupf)}.")


def notiz_mit_plan(notiz: str | None, plan_zeile: str) -> str:
    """Planzeile an den Anfang der Notiz; eine ältere Planzeile wird ersetzt."""
    uebrige = [z for z in (notiz or "").splitlines() if not z.startswith(PLAN_ANFANG)]
    return "\n".join([plan_zeile] + uebrige).rstrip()


class ZuchtserieMaske(QDialog):
    def __init__(self, daten: BeispielDatenquelle, serie: Zuchtserie | None = None,
                 parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.daten = daten
        self.serie = serie
        bearbeiten = serie is not None
        self.setWindowTitle("Zuchtserie bearbeiten" if bearbeiten else "Neue Zuchtserie")
        self.setMinimumWidth(460)

        self.felder = {
            "zuchtserie": TextFeld(max_laenge=30),
            "datum": DatumFeld(),  # heute vorbelegt, für Nachträge änderbar
            "rasse": AuswahlFeld(daten.rassen()),
            "zuechter": AuswahlFeld(daten.zuechter_kuerzel()),
            # Herkunft der Larven: ein Volk oder z. B. gekaufter Zuchtstoff,
            # daher Freitext (in den Daten auch „Volk 01 und Volk 02“).
            "zuchtstoff": TextFeld(max_laenge=30),
            "pflegevolk": AuswahlFeld(daten.volksnamen()),
            "angesetzt": GanzzahlFeld(maximum=32767),
            "gepflegt": GanzzahlFeld(maximum=32767),
            "geschluepft": GanzzahlFeld(maximum=32767),
            "memo": MemoFeld(),
        }
        self.termine = QLabel("")
        self.termine.setWordWrap(True)
        self.berechnen_knopf = QPushButton("Berechnen")
        self.berechnen_knopf.clicked.connect(self._berechnen)
        self._berechnet = False
        termine_zeile = QHBoxLayout()
        termine_zeile.addWidget(self.berechnen_knopf)
        termine_zeile.addWidget(self.termine, 1)
        self.warnung = QLabel("")
        self.warnung.setWordWrap(True)
        self.warnung.setStyleSheet("color: #8a5a00;")
        self.warnung.setVisible(False)

        form = QFormLayout()
        form.addRow("Serie", self.felder["zuchtserie"])
        form.addRow("Datum", self.felder["datum"])
        form.addRow("Rasse", self.felder["rasse"])
        form.addRow("Termine", termine_zeile)
        form.addRow("Züchter", self.felder["zuechter"])
        form.addRow("Zuchtstoff", self.felder["zuchtstoff"])
        form.addRow("Pflegevolk", self.felder["pflegevolk"])
        form.addRow("Angesetzt", self.felder["angesetzt"])
        form.addRow("Gepflegt", self.felder["gepflegt"])
        form.addRow("Geschlüpft", self.felder["geschluepft"])
        form.addRow("Notiz", self.felder["memo"])

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.warnung)

        if bearbeiten:
            for name in ZUCHTSERIE_FELDER:
                self.felder[name].setze_wert(getattr(serie, name))
        else:
            self.felder["zuchtserie"].setPlaceholderText(self._vorschlag())

        knoepfe = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        knoepfe.button(QDialogButtonBox.Save).setText(
            "Änderungen speichern" if bearbeiten else "Speichern")
        knoepfe.button(QDialogButtonBox.Cancel).setText("Abbrechen")
        knoepfe.accepted.connect(self._speichern)
        knoepfe.rejected.connect(self.reject)
        layout.addWidget(knoepfe)

        self.felder["datum"].dateChanged.connect(self._termine_anzeigen)
        self.felder["rasse"].currentIndexChanged.connect(self._termine_anzeigen)
        self._termine_anzeigen()
        self._ausgangswerte = self._werte_sammeln()

    def _vorschlag(self) -> str:
        # Nur ein grauer Hinweis im leeren Feld, kein automatisch gesetzter Wert.
        nummern = [int(z.zuchtserie) for z in self.daten.zuchtserien_liste()
                   if z.zuchtserie and z.zuchtserie.isdigit()]
        return f"z. B. {max(nummern) + 1:02d}" if nummern else "z. B. 01"

    def _berechnen(self) -> None:
        """Termine nach dem Umlarven berechnen, anzeigen und in die Notiz schreiben."""
        plan = zuchtplan(self.felder["datum"].wert(), self.felder["rasse"].wert())
        if plan is None:
            QMessageBox.information(self, "Nicht berechnet",
                                    "Bitte zuerst Datum (Umlarven) und Rasse angeben.")
            return
        self.termine.setText(f"Käfigen {datum_text(plan.kaefigen)} · Zellen umsetzen ab "
                             f"{datum_text(plan.umsetzen)} · Schlupf "
                             f"{datum_text(plan.schlupf)}")
        memo = self.felder["memo"]
        memo.setze_wert(notiz_mit_plan(memo.wert(), zuchtplan_text(plan)))
        self._berechnet = True

    def _termine_anzeigen(self) -> None:
        verschulen, schlupf = zuchttermine(self.felder["datum"].wert(),
                                           self.felder["rasse"].wert())
        if self._berechnet:
            # Angezeigter Plan und Notiz passen nicht mehr zu Datum/Rasse.
            self.termine.setText("Datum oder Rasse geändert – bitte erneut „Berechnen“.")
        elif self.serie is not None and self.serie.schlupf is not None:
            self.termine.setText(f"gespeichert: Verschulen {datum_text(self.serie.verschulen)}"
                                 f" · Schlupf {datum_text(self.serie.schlupf)}")
        else:
            self.termine.setText("Datum (Umlarven) und Rasse wählen, dann „Berechnen“.")
        # Alte Serien: Die Datenbank ersetzt gespeicherte Termine beim Speichern.
        if self.serie is not None and (self.serie.verschulen, self.serie.schlupf) != (
                verschulen, schlupf):
            self.warnung.setText(
                "Hinweis: Gespeichert sind Verschulen "
                f"{datum_text(self.serie.verschulen)} und Schlupf "
                f"{datum_text(self.serie.schlupf)}. Beim Speichern ersetzt die "
                "Datenbank diese Termine durch die berechneten.")
            self.warnung.setVisible(True)
        else:
            self.warnung.setVisible(False)

    def _werte_sammeln(self) -> dict:
        return {name: feld.wert() for name, feld in self.felder.items()}

    def _speichern(self) -> None:
        try:
            werte = self._werte_sammeln()
            if self.serie is None:
                self.daten.zuchtserie_anlegen(werte)
            else:
                self.daten.zuchtserie_aendern(self.serie.id, werte)
        except (SpeicherFehler, EingabeFehler) as fehler:
            QMessageBox.warning(self, "Nicht gespeichert", str(fehler))
            return
        except Exception:
            log.exception("Unerwarteter Fehler beim Speichern der Zuchtserie")
            QMessageBox.critical(self, "Nicht gespeichert",
                                 "Die Zuchtserie konnte nicht gespeichert werden. "
                                 "Details stehen im Protokoll.")
            return
        self.accept()

    def reject(self) -> None:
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
