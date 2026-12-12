"""Daten aus der PostgreSQL-Datenbank ``biene`` beim Start LESEND laden.

Dieses Modul liest nur. Die Anwendung arbeitet danach mit dem geladenen
Bestand im Arbeitsspeicher. Geschrieben wird ausschließlich beim Speichern
einer Maske, und zwar in ``datenbank_schreiben.py`` (vom Nutzer freigegeben,
siehe Entwurf Abschnitt 12); mit ``--nur-lesen`` gar nicht.

Doppelte Absicherung gegen Schreibzugriffe beim Laden:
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

from .modelle import (ABFUELLUNG_FELDER, BEHANDLUNG, DURCHSICHT, ERNTE_FELDER,
                      FUETTERUNG, GEMEINSAME_FELDER, KOENIGIN_FELDER, VOLK_FELDER,
                      ZUCHTSERIE_BERECHNET, ZUCHTSERIE_FELDER, ZUSATZFELDER,
                      Abfuellung, Eintrag, Ernte, Koenigin, Volk, Zuchtserie)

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
    # Modul „Zucht“
    koenigin_datensaetze: list[Koenigin] = field(default_factory=list)
    zuchtserien: list[Zuchtserie] = field(default_factory=list)
    zuechter: list[str] = field(default_factory=list)  # zuechter.kuerzel
    paarungsarten: list[str] = field(default_factory=list)  # paarung.art
    # Modul „Ernte & Abfüllen“
    ernten: list[Ernte] = field(default_factory=list)
    abfuellungen: list[Abfuellung] = field(default_factory=list)
    honigsorten: list[str] = field(default_factory=list)  # Tabelle honigsorte
    behaelter: list[str] = field(default_factory=list)  # behaelter.honigbehaelter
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
                    koenigin_datensaetze=_koeniginnen_lesen(cur),
                    zuchtserien=_zuchtserien_lesen(cur),
                    zuechter=_spalte_lesen(
                        cur, "SELECT DISTINCT kuerzel FROM zuechter "
                             "WHERE kuerzel IS NOT NULL ORDER BY kuerzel"),
                    # paarung.art ist char(30) und daher mit Leerzeichen
                    # aufgefüllt – für die Auswahl ohne diese Leerzeichen.
                    paarungsarten=_spalte_lesen(
                        cur, "SELECT DISTINCT rtrim(art) FROM paarung "
                             "WHERE art IS NOT NULL ORDER BY 1"),
                    ernten=_ernten_lesen(cur),
                    abfuellungen=_abfuellungen_lesen(cur),
                    honigsorten=_spalte_lesen(
                        cur, "SELECT DISTINCT rtrim(honigsorte) FROM honigsorte "
                             "WHERE honigsorte IS NOT NULL ORDER BY 1"),
                    behaelter=_spalte_lesen(
                        cur, "SELECT DISTINCT rtrim(honigbehaelter) FROM behaelter "
                             "WHERE honigbehaelter IS NOT NULL ORDER BY 1"),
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
    log.info("Aus %s gelesen: %d Völker, %d Einträge, %d Königinnen, %d Zuchtserien, "
             "%d Ernten, %d Abfüllungen",
             name, len(bestand.voelker), len(bestand.eintraege),
             len(bestand.koenigin_datensaetze), len(bestand.zuchtserien),
             len(bestand.ernten), len(bestand.abfuellungen))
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


def _koeniginnen_lesen(cur) -> list[Koenigin]:
    # Alle Königinnen, auch inaktive: Die Übersicht kann sie einblenden.
    cur.execute(f"SELECT id, {', '.join(KOENIGIN_FELDER)} FROM koenigin ORDER BY id")
    koeniginnen = []
    for zeile in cur.fetchall():
        werte = dict(zip(KOENIGIN_FELDER, zeile[1:]))
        # Einige Altwerte wurden aus der char(30)-Spalte paarung.art kopiert
        # und enden auf Leerzeichen („Stand      …“). Ohne sie passen sie zur
        # Auswahlliste. Beim nächsten Speichern dieser Königin wird der Wert
        # ohne Leerzeichen geschrieben (vorläufige Entscheidung, FORTSCHRITT.md).
        if werte["art_paarung"] is not None:
            werte["art_paarung"] = werte["art_paarung"].rstrip()
        koeniginnen.append(Koenigin(id=zeile[0], **werte))
    return koeniginnen


def _zuchtserien_lesen(cur) -> list[Zuchtserie]:
    felder = ZUCHTSERIE_FELDER + ZUCHTSERIE_BERECHNET
    cur.execute(f"SELECT id, {', '.join(felder)} FROM zuchtserie ORDER BY id")
    return [Zuchtserie(id=zeile[0], **dict(zip(felder, zeile[1:])))
            for zeile in cur.fetchall()]


# char(n)-Spalten (Füll-Leerzeichen) ohne die Leerzeichen lesen; siehe modelle.py.
_ERNTE_CHAR = {"volk", "honigsorte", "einheit"}
_ABFUELLUNG_CHAR = {"charge", "honigsorte", "honigbehaelter"}


def _spaltenliste(felder: list[str], char_spalten: set[str]) -> str:
    return ", ".join(f"rtrim({f})" if f in char_spalten else f for f in felder)


def _ernten_lesen(cur) -> list[Ernte]:
    cur.execute(f"SELECT id, {_spaltenliste(ERNTE_FELDER, _ERNTE_CHAR)} "
                "FROM ernte ORDER BY id")
    return [Ernte(id=zeile[0], **dict(zip(ERNTE_FELDER, zeile[1:])))
            for zeile in cur.fetchall()]


def _abfuellungen_lesen(cur) -> list[Abfuellung]:
    cur.execute(f"SELECT id, {_spaltenliste(ABFUELLUNG_FELDER, _ABFUELLUNG_CHAR)} "
                "FROM abfuellung ORDER BY id")
    return [Abfuellung(id=zeile[0], **dict(zip(ABFUELLUNG_FELDER, zeile[1:])))
            for zeile in cur.fetchall()]
