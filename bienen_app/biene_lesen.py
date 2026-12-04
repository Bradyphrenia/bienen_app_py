"""Daten aus der PostgreSQL-Datenbank ``biene`` AUSSCHLIESSLICH LESEND laden.

Die Anwendung arbeitet danach mit einer Arbeitskopie im Arbeitsspeicher
(``BeispielDatenquelle``). Speichern in der Oberfläche ändert nur diese
Kopie – in die Datenbank wird nichts geschrieben (Entwurf, Abschnitt 11:
keine Änderungen an bestehenden Datenbanken).

Doppelte Absicherung gegen Schreibzugriffe:
1. ``default_transaction_read_only=on`` für die ganze Sitzung,
2. ``verbindung.read_only = True`` in psycopg.
Selbst ein versehentliches INSERT/UPDATE würde von PostgreSQL abgelehnt.

Zugangsdaten: Es steht kein Passwort im Code. libpq liest sie wie bei psql
aus ``~/.pgpass`` bzw. den üblichen Umgebungsvariablen (PGUSER, ...).
Die Verbindung lässt sich mit der Umgebungsvariablen ``BIENEN_DB`` ändern,
z. B. ``BIENEN_DB="host=localhost port=5432 dbname=biene_kopie"``.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field

from .modelle import (BEHANDLUNG, DURCHSICHT, FUETTERUNG, GEMEINSAME_FELDER,
                      VOLK_FELDER, ZUSATZFELDER, Eintrag, Volk)

log = logging.getLogger(__name__)

STANDARD_VERBINDUNG = "host=localhost port=5432 dbname=biene connect_timeout=5"


class LeseFehler(Exception):
    """Die Datenbank konnte nicht gelesen werden (Meldung ohne Zugangsdaten)."""


@dataclass
class Datenbestand:
    """Alles, was die Oberfläche braucht – unabhängig von der Herkunft."""

    voelker: list[Volk] = field(default_factory=list)
    eintraege: list[Eintrag] = field(default_factory=list)
    koeniginnen: list[str] = field(default_factory=list)
    mengeneinheiten: list[str] = field(default_factory=list)
    staende: list[str] = field(default_factory=list)
    zusaetzliche_volksnamen: list[str] = field(default_factory=list)
    beschreibung: str = ""


def verbindungsangaben() -> str:
    return os.environ.get("BIENEN_DB", STANDARD_VERBINDUNG)


def datenbankname(angaben: str) -> str:
    """Nur den Datenbanknamen für Anzeige und Protokoll (nie das Passwort)."""
    for teil in angaben.split():
        if teil.startswith("dbname="):
            return teil.split("=", 1)[1]
    return "?"


def bestand_lesen(angaben: str | None = None) -> Datenbestand:
    """Liest Völker, Einträge und Auswahllisten in einer Nur-Lese-Transaktion."""
    try:
        import psycopg
    except ImportError as fehler:
        raise LeseFehler("Der Datenbanktreiber psycopg ist nicht installiert.") from fehler

    angaben = angaben or verbindungsangaben()
    name = datenbankname(angaben)
    try:
        with psycopg.connect(angaben,
                             options="-c default_transaction_read_only=on") as verbindung:
            verbindung.read_only = True
            with verbindung.cursor() as cur:
                bestand = Datenbestand(
                    voelker=_voelker_lesen(cur),
                    eintraege=_eintraege_lesen(cur),
                    koeniginnen=_spalte_lesen(
                        cur, "SELECT DISTINCT koenigin FROM koenigin "
                             "WHERE koenigin IS NOT NULL ORDER BY koenigin"),
                    mengeneinheiten=_spalte_lesen(
                        cur, "SELECT mengeneinheit FROM mengeneinheit "
                             "WHERE mengeneinheit IS NOT NULL ORDER BY mengeneinheit"),
                    staende=_spalte_lesen(
                        cur, "SELECT kuerzel FROM stand "
                             "WHERE kuerzel IS NOT NULL ORDER BY kuerzel"),
                )
            verbindung.rollback()  # Nur gelesen – nichts festzuschreiben.
    except psycopg.Error as fehler:
        # Fehlermeldung von libpq enthält kein Passwort; trotzdem nur kurz protokollieren.
        log.error("Lesen aus Datenbank %s fehlgeschlagen: %s", name,
                  type(fehler).__name__)
        raise LeseFehler(f"Die Datenbank „{name}“ konnte nicht gelesen werden.") from fehler

    bestand.beschreibung = (
        f"Daten aus „{name}“ nur lesend geladen – Speichern ändert nur die "
        "Arbeitskopie, nicht die Datenbank. Änderungen gehen beim Beenden verloren.")
    log.info("Aus %s gelesen: %d Völker, %d Einträge", name,
             len(bestand.voelker), len(bestand.eintraege))
    return bestand


# Hinweis zu den SQL-Texten: Spalten- und Tabellennamen stammen ausschließlich
# aus den festen Listen in modelle.py, nie aus Eingaben. Werte werden hier
# nicht übergeben; spätere Abfragen mit Werten immer mit %s-Parametern.


def _spalte_lesen(cur, sql: str) -> list[str]:
    cur.execute(sql)
    return [zeile[0] for zeile in cur.fetchall()]


def _voelker_lesen(cur) -> list[Volk]:
    # Alle Völker, auch aufgelöste: Sie werden für die Namensauswahl und die
    # zeitliche Trennung früherer Belegungen gebraucht.
    cur.execute(f"SELECT id, {', '.join(VOLK_FELDER)} FROM volk ORDER BY id")
    return [Volk(id=zeile[0], **dict(zip(VOLK_FELDER, zeile[1:])))
            for zeile in cur.fetchall()]


def _eintraege_lesen(cur) -> list[Eintrag]:
    """Liest alle drei Eintragsarten mit ihrer tatsächlichen Herkunftstabelle.

    Tabellenvererbung: ``FROM ONLY durchsicht`` liefert nur reguläre
    Durchsichten. Behandlungen und Fütterungen werden aus ihren eigenen
    Tabellen gelesen, damit auch ihre Zusatzfelder vorhanden sind und kein
    Datensatz doppelt erscheint.
    """
    eintraege: list[Eintrag] = []
    quellen = ((DURCHSICHT, "ONLY durchsicht"), (BEHANDLUNG, "behandlung"),
               (FUETTERUNG, "fuetterung"))
    for art, tabelle in quellen:
        felder = GEMEINSAME_FELDER + ZUSATZFELDER[art]
        cur.execute(f"SELECT id, {', '.join(felder)} FROM {tabelle} ORDER BY id")
        for zeile in cur.fetchall():
            eintraege.append(Eintrag(art=art, id=zeile[0],
                                     werte=dict(zip(felder, zeile[1:]))))
    return eintraege
