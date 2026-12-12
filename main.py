"""Startpunkt der Bienen-App.

Start:          .venv/bin/python main.py
Bildschirmfoto: .venv/bin/python main.py --screenshot bild.png
Beispieldaten:  .venv/bin/python main.py --beispieldaten
Nur lesen:      .venv/bin/python main.py --nur-lesen
Testkopie:      BIENEN_DB="host=localhost port=5432 dbname=biene_app_test" .venv/bin/python main.py
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from bienen_app.biene_lesen import (STANDARD_VERBINDUNG, LeseFehler, bestand_lesen,
                                     verbindungsangaben)
from bienen_app.datenbank_schreiben import DatenbankDatenquelle
from bienen_app.datenzugriff import BeispielDatenquelle
from bienen_app.oberflaeche.hauptfenster import Hauptfenster

PROTOKOLL = Path(__file__).resolve().parent / "bienen_app.log"


def protokoll_einrichten() -> None:
    # Technische Details ins Protokoll; Zugangsdaten werden nie protokolliert.
    logging.basicConfig(
        filename=PROTOKOLL,
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def datenquelle_oeffnen(nur_beispieldaten: bool,
                        nur_lesen: bool = False) -> BeispielDatenquelle:
    """Daten aus der Datenbank laden (Standard: „biene“).

    Standard (vom Nutzer freigegeben): Speichern schreibt in die Datenbank.
    Mit ``nur_lesen`` ändert Speichern nur die Arbeitskopie. Der Aufrufer
    behandelt Ladefehler, damit Beispieldaten eine bewusste Wahl bleiben.
    """
    if nur_beispieldaten:
        return BeispielDatenquelle()
    angaben = verbindungsangaben()
    bestand = bestand_lesen(angaben)
    if nur_lesen:
        return BeispielDatenquelle(bestand)
    return DatenbankDatenquelle(bestand, angaben)


def datenquelle_beim_start(beispieldaten: bool, nur_lesen: bool) -> BeispielDatenquelle | None:
    while True:
        try:
            return datenquelle_oeffnen(beispieldaten, nur_lesen)
        except LeseFehler as fehler:
            dialog = QMessageBox()
            dialog.setIcon(QMessageBox.Warning)
            dialog.setWindowTitle("Bienen-App – Datenbank nicht verfügbar")
            ziel = ("die Produktivdatenbank „biene“"
                    if verbindungsangaben() == STANDARD_VERBINDUNG
                    else "die konfigurierte Datenbank")
            dialog.setText(f"Die App konnte {ziel} nicht laden.")
            dialog.setInformativeText(
                "Bitte prüfen Sie, ob PostgreSQL läuft, und versuchen Sie es erneut.\n\n"
                "Beispieldaten sind erfunden. Änderungen daran gehen beim Beenden verloren.")
            dialog.setDetailedText(f"{fehler}\nWeitere Informationen: bienen_app.log")
            erneut = dialog.addButton("Erneut versuchen", QMessageBox.AcceptRole)
            beispiele = dialog.addButton("Beispieldaten verwenden", QMessageBox.ActionRole)
            ende = dialog.addButton("Beenden", QMessageBox.RejectRole)
            dialog.setDefaultButton(erneut)
            dialog.setEscapeButton(ende)
            dialog.exec()
            if dialog.clickedButton() is beispiele:
                return BeispielDatenquelle()
            if dialog.clickedButton() is not erneut:
                return None


def bildschirmfoto_aufnehmen(fenster: Hauptfenster, ziel: str, app: QApplication) -> None:
    """Fenster ohne Fokus zeigen, ~120 Bilder zeichnen, als PNG speichern, beenden."""
    fenster.setAttribute(Qt.WA_ShowWithoutActivating, True)
    if sys.platform == "win32":
        fenster.setWindowFlag(Qt.WindowStaysOnBottomHint, True)
    fenster.show()
    bilder = {"anzahl": 0}
    takt = QTimer()

    def naechstes_bild() -> None:
        bilder["anzahl"] += 1
        fenster.update()
        if bilder["anzahl"] >= 120:
            takt.stop()
            ok = fenster.grab().save(ziel, "PNG")
            app.exit(0 if ok else 1)

    takt.timeout.connect(naechstes_bild)
    takt.start(16)
    fenster._bildschirmfoto_takt = takt  # Referenz halten


def main() -> int:
    parser = argparse.ArgumentParser(description="Bienen-App")
    parser.add_argument("--screenshot", metavar="DATEI.png",
                        help="Fenster zeichnen, als PNG speichern und beenden")
    parser.add_argument("--beispieldaten", action="store_true",
                        help="erfundene Beispieldaten statt der Datenbank verwenden")
    parser.add_argument("--nur-lesen", action="store_true",
                        help="Datenbank nur lesen; Speichern ändert nur die Arbeitskopie")
    argumente = parser.parse_args()

    protokoll_einrichten()
    app = QApplication(sys.argv[:1])
    app.setApplicationName("Bienen-App")
    # Weiterzeichnen, auch wenn das Fenster nicht im Vordergrund ist.
    app.setQuitOnLastWindowClosed(True)

    if argumente.screenshot:
        # Unbeaufsichtigte Bildschirmfotos dürfen nicht auf einen Klick warten.
        try:
            daten = datenquelle_oeffnen(argumente.beispieldaten, argumente.nur_lesen)
        except LeseFehler as fehler:
            print(fehler, file=sys.stderr)
            return 1
    else:
        daten = datenquelle_beim_start(argumente.beispieldaten, argumente.nur_lesen)
        if daten is None:
            return 0
    fenster = Hauptfenster(daten)
    if argumente.screenshot:
        Path(argumente.screenshot).parent.mkdir(parents=True, exist_ok=True)
        bildschirmfoto_aufnehmen(fenster, argumente.screenshot, app)
    else:
        fenster.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
