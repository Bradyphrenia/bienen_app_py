"""Maske zum Anlegen und Bearbeiten einer Zuchtserie (Tabelle ``zuchtserie``).

Verschulen und Schlupf sind keine Eingabefelder: Die Datenbank berechnet
sie beim Speichern selbst aus Datum und Rasse (Trigger
``trg_setze_zucht_daten``).

„Berechnen“ zeigt alle Termine nach dem Umlarven (Käfigen, Zellen umsetzen,
Schlupf; Regel in ``regeln.zuchtplan``) und schreibt sie als erste Zeile in
die Notiz. Datum und Rasse aktualisieren eine vorhandene Planzeile automatisch.
Felder werden hier und in ``modelle.ZUCHTSERIE_FELDER`` geändert.
"""

from __future__ import annotations

import logging
import re

from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout,
                               QLabel, QMessageBox, QPushButton, QVBoxLayout,
                               QWidget)

from ..datenzugriff import BeispielDatenquelle, SpeicherFehler
from ..modelle import ZUCHTSERIE_FELDER, Zuchtplan, Zuchtserie
from ..regeln import serienvorschlag, zuchtplan
from .eingabefelder import (EingabeFehler, AuswahlFeld, DatumFeld, GanzzahlFeld,
                            TextFeld, datum_text)
from .eintrag_maske import MemoFeld

log = logging.getLogger(__name__)

# Auch ältere Pläne haben keine eigene Markierung. Nur eine vollständige
# erste Planzeile erkennen, nie freien Text wie „Umlarven am Montag abgesagt“.
_DATUM = r"\d{2}\.\d{2}\.\d{1,4}"
_PLANZEILE = re.compile(
    rf"Umlarven am {_DATUM}\. Käfigen am {_DATUM}\. "
    rf"Zellen umsetzen ab {_DATUM}\. Schlupf am {_DATUM}\."
)


def zuchtplan_text(plan: Zuchtplan) -> str:
    return (f"Umlarven am {datum_text(plan.umlarven)}. "
            f"Käfigen am {datum_text(plan.kaefigen)}. "
            f"Zellen umsetzen ab {datum_text(plan.umsetzen)}. "
            f"Schlupf am {datum_text(plan.schlupf)}.")


class Zuchtnotiz(MemoFeld):
    def __init__(self) -> None:
        super().__init__()
        self._plan_entfernt = False

    def wert(self) -> str | None:
        # Auch Einrückungen und Leerzeilen der handgeschriebenen Notiz erhalten.
        return self.toPlainText() or None

    def plan_aktualisieren(self, plan: Zuchtplan | None, einfuegen: bool) -> None:
        text = self.toPlainText()
        erste, trennung, rest = text.partition("\n")
        if _PLANZEILE.fullmatch(erste):
            neu = zuchtplan_text(plan) + trennung + rest if plan else rest
        elif plan and (einfuegen or self._plan_entfernt):
            neu = zuchtplan_text(plan) + ("\n" + text if text else "")
        else:
            return
        # Bei vorübergehend leerer Rasse nach erneuter Wahl den Plan zurückholen.
        self._plan_entfernt = plan is None
        if neu != text:
            self.setPlainText(neu)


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
            "memo": Zuchtnotiz(),
        }
        self.termine = QLabel("")
        self.termine.setWordWrap(True)
        self.berechnen_knopf = QPushButton("Berechnen")
        self.berechnen_knopf.clicked.connect(self._berechnen)
        termine_zeile = QHBoxLayout()
        termine_zeile.addWidget(self.berechnen_knopf)
        termine_zeile.addWidget(self.termine, 1)
        self.warnung = QLabel("")
        self.warnung.setWordWrap(True)
        self.warnung.setStyleSheet("color: #8a5a00;")
        self.warnung.setVisible(False)

        form = QFormLayout()
        form.addRow("Serie", self.felder["zuchtserie"])
        form.addRow("Datum (1900–2100)", self.felder["datum"])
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
            self._seriennamen = [s.zuchtserie for s in daten.zuchtserien_liste()
                                 if s.zuchtserie]
            feld = self.felder["zuchtserie"]
            feld.setPlaceholderText(f"z. B. {serienvorschlag('', self._seriennamen)} "
                                    "oder Name für automatische Nummer")
            feld.editingFinished.connect(self._nummer_ergaenzen)

        knoepfe = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        knoepfe.button(QDialogButtonBox.Save).setText(
            "Änderungen speichern" if bearbeiten else "Speichern")
        knoepfe.button(QDialogButtonBox.Cancel).setText("Abbrechen")
        knoepfe.accepted.connect(self._speichern)
        knoepfe.rejected.connect(self.reject)
        layout.addWidget(knoepfe)

        self.felder["datum"].dateChanged.connect(self._termine_anzeigen)
        self.felder["rasse"].currentIndexChanged.connect(self._termine_anzeigen)
        self._termine_anzeigen(laden=True)
        self._ausgangswerte = self._werte_sammeln()

    def _nummer_ergaenzen(self) -> None:
        feld = self.felder["zuchtserie"]
        text = feld.wert()
        if not text:
            return
        vorschlag = serienvorschlag(text, self._seriennamen)
        # QLineEdit würde eine zu lange Nummer beim Setzen still abschneiden.
        if vorschlag != text and len(vorschlag.encode("utf-16-le")) // 2 <= feld.maxLength():
            feld.setze_wert(vorschlag)

    def _berechnen(self) -> None:
        if not self._termine_anzeigen(einfuegen=True):
            QMessageBox.information(self, "Nicht berechnet",
                                    self.termine.text())

    def _termine_anzeigen(self, *, laden: bool = False, einfuegen: bool = False) -> bool:
        try:
            plan = zuchtplan(self.felder["datum"].wert(), self.felder["rasse"].wert())
        except ValueError as fehler:
            self.termine.setText(str(fehler))
            self.warnung.hide()
            return False
        if not laden:
            self.felder["memo"].plan_aktualisieren(plan, einfuegen)
        if laden and self.serie is not None and self.serie.schlupf is not None:
            self.termine.setText(f"gespeichert: Verschulen {datum_text(self.serie.verschulen)}"
                                 f" · Schlupf {datum_text(self.serie.schlupf)}")
        elif plan:
            self.termine.setText(f"Käfigen {datum_text(plan.kaefigen)} · Zellen umsetzen ab "
                                 f"{datum_text(plan.umsetzen)} · Schlupf "
                                 f"{datum_text(plan.schlupf)}")
        else:
            self.termine.setText("Bitte zuerst Datum (Umlarven) und Rasse angeben.")
        # Alte Serien: Die Datenbank ersetzt gespeicherte Termine beim Speichern.
        verschulen, schlupf = (plan.kaefigen, plan.schlupf) if plan else (None, None)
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
        return plan is not None

    def _werte_sammeln(self) -> dict:
        return {name: feld.wert() for name, feld in self.felder.items()}

    def _speichern(self) -> None:
        try:
            if self.serie is None:
                # Auch bei direktem Speichern ohne vorherigen Fokuswechsel.
                self._nummer_ergaenzen()
            self._termine_anzeigen()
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
