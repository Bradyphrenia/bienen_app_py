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
import os
import sys
from pathlib import Path

import psycopg
from psycopg_pool import ConnectionPool
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from bienen_app.biene_lesen import (STANDARD_VERBINDUNG, LeseFehler,
                                     verbindungsangaben)
from bienen_app.datenbank_schreiben import DatenbankDatenquelle
from bienen_app.datenzugriff import BeispielDatenquelle, Datenquelle
from bienen_app.oberflaeche.hauptfenster import Hauptfenster
from bienen_app.sitzung import Sitzung

PROTOKOLL = Path(__file__).resolve().parent / "bienen_app.log"


def protokoll_einrichten() -> None:
    # Technische Details ins Protokoll; Zugangsdaten werden nie protokolliert.
    logging.basicConfig(
        filename=PROTOKOLL,
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def pool_oeffnen(angaben: str, nur_lesen: bool) -> tuple[ConnectionPool, str]:
    optionen = {"options": "-c default_transaction_read_only=on"} if nur_lesen else {}
    pool = ConnectionPool(angaben, min_size=1, max_size=4, timeout=5,
                          kwargs=optionen, open=False)
    try:
        psycopg.conninfo.conninfo_to_dict(angaben)
        pool.open()
        with pool.connection() as db:
            name = db.info.dbname
            if not name:
                raise LeseFehler("Der Datenbankname fehlt.")
        return pool, name
    except (psycopg.Error, LeseFehler) as fehler:
        pool.close()
        logging.error("Verbindungsprüfung fehlgeschlagen: %s", type(fehler).__name__)
        raise LeseFehler("Die Datenbank ist nicht erreichbar.") from fehler


def datenquelle_oeffnen(nur_beispieldaten: bool,
                        nur_lesen: bool = False) -> Datenquelle:
    """Verbindung prüfen, ohne Fachtabellen zu lesen (Standard: „biene“).

    Standard (vom Nutzer freigegeben): Speichern schreibt in die Datenbank.
    Mit ``nur_lesen`` ändert Speichern nur die Arbeitskopie. Der Aufrufer
    behandelt Ladefehler, damit Beispieldaten eine bewusste Wahl bleiben.
    """
    if nur_beispieldaten:
        return BeispielDatenquelle()
    angaben = verbindungsangaben()
    pool, name = pool_oeffnen(angaben, nur_lesen)
    return Sitzung(pool, name) if nur_lesen else DatenbankDatenquelle(pool, name)


def datenquelle_beim_start(beispieldaten: bool, nur_lesen: bool) -> Datenquelle | None:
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
    fotos = parser.add_mutually_exclusive_group()
    fotos.add_argument("--screenshot", metavar="DATEI.png",
                       help="Fenster zeichnen, als PNG speichern und beenden")
    fotos.add_argument("--screenshot-alle", type=Path, metavar="ZIELORDNER",
                       help="Alle Ansichten nacheinander als PNG speichern und beenden")
    parser.add_argument("--beispieldaten", action="store_true",
                        help="erfundene Beispieldaten statt der Datenbank verwenden")
    parser.add_argument("--nur-lesen", action="store_true",
                        help="Datenbank nur lesen; Speichern ändert nur die Arbeitskopie")
    argumente = parser.parse_args()

    protokoll_einrichten()
    if argumente.screenshot_alle:
        # Auch auf macOS das Menü im Qt-Fenster statt in der Systemleiste zeichnen.
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        QApplication.setAttribute(Qt.AA_DontUseNativeMenuBar)
    app = QApplication(sys.argv[:1])
    app.setApplicationName("Bienen-App")
    # Weiterzeichnen, auch wenn das Fenster nicht im Vordergrund ist.
    app.setQuitOnLastWindowClosed(True)

    if argumente.screenshot or argumente.screenshot_alle:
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
    app.aboutToQuit.connect(daten.schliessen)
    fenster = Hauptfenster(daten)
    if argumente.screenshot_alle:
        from bienen_app.oberflaeche.bildschirmfotos import alle_aufnehmen
        alle_aufnehmen(app, fenster, daten, argumente.screenshot_alle)
    elif argumente.screenshot:
        Path(argumente.screenshot).parent.mkdir(parents=True, exist_ok=True)
        bildschirmfoto_aufnehmen(fenster, argumente.screenshot, app)
    else:
        fenster.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
