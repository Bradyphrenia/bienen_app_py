"""Speichern in die PostgreSQL-Datenbank (Standard: ``biene``).

Vom Nutzer am 4. Dezember 2026 freigegeben: Änderungen in den Masken werden
in die Datenbank geschrieben. Vorher wurde eine vollständige Sicherung von
``biene`` angelegt (``sicherungen/`` im Projektordner). Löschen gibt es in
der Anwendung weiterhin nicht – nur über Navicat.

Nur lesen: ``main.py --nur-lesen``. Andere Datenbank (z. B. Testkopie):
``BIENEN_DB="host=localhost port=5432 dbname=biene_app_test"``.

Speichern und Korrigieren: Jede Speicherung ist eine eigene Transaktion.
Die Tabelle ergibt sich aus der Eintragsart, der Datensatz aus der id.
Trifft ein UPDATE nicht genau einen Datensatz, wird zurückgerollt.
Erst nach erfolgreichem COMMIT wird die Arbeitskopie im Speicher angepasst.
"""

from __future__ import annotations

import logging

from .biene_lesen import Datenbestand, datenbankname
from .datenzugriff import BeispielDatenquelle, SpeicherFehler
from .modelle import VOLK_FELDER, Eintrag, Volk, felder_der_art

log = logging.getLogger(__name__)


class DatenbankDatenquelle(BeispielDatenquelle):
    """Wie die Arbeitskopie, aber jede Speicherung geht zuerst in die Datenbank."""

    def __init__(self, bestand: Datenbestand, angaben: str) -> None:
        super().__init__(bestand)
        self._angaben = angaben
        name = datenbankname(angaben)
        self.beschreibung = (f"Datenbank „{name}“ – Speichern schreibt in die "
                             "Datenbank. Löschen nur über Navicat.")

    # ------------------------------------------------------------------
    def _schreiben(self, sql: str, parameter: list) -> int | None:
        """Führt genau eine schreibende Anweisung in einer Transaktion aus.

        Für UPDATE (Anlegen siehe ``_einfuegen``). Bei jedem Fehler
        rollt psycopg die Transaktion zurück; die Arbeitskopie bleibt unverändert.
        """
        import psycopg

        try:
            with psycopg.connect(self._angaben) as verbindung:
                with verbindung.transaction():
                    cur = verbindung.execute(sql, parameter)
                    if cur.rowcount != 1:
                        # Erzwingt ROLLBACK: lieber nichts als den falschen Datensatz.
                        raise SpeicherFehler(
                            f"Erwartet war genau ein Datensatz, betroffen: {cur.rowcount}.")
                    zeile = cur.fetchone() if cur.description else None
                    return zeile[0] if zeile else None
        except SpeicherFehler:
            log.error("Speichern zurückgerollt: falsche Anzahl Datensätze")
            raise
        except psycopg.Error as fehler:
            log.error("Speichern in %s fehlgeschlagen: %s – %s",
                      datenbankname(self._angaben), type(fehler).__name__,
                      getattr(fehler.diag, "message_primary", ""))
            raise SpeicherFehler("Nicht in der Datenbank gespeichert. "
                                 "Details stehen im Protokoll.") from fehler

    # ------------------------------------------------------------------
    # Freie id aus der Sequenz
    # ------------------------------------------------------------------
    # Befund in „biene“ (4. Dezember 2026): volk_seq und durchsicht_seq liegen
    # hinter den größten vorhandenen ids (z. B. durch Einträge mit fester id
    # über Navicat). Ein einfaches nextval() würde dann eine schon vergebene
    # id liefern: bei volk ein Fehler, bei behandlung/fuetterung sogar
    # stillschweigend eine id, die es in durchsicht schon gibt (so sind
    # vermutlich die doppelten ids entstanden). Deshalb wird nextval() so oft
    # aufgerufen, bis die id in der ganzen Tabellenfamilie frei ist. Die
    # Datenbank selbst (Sequenz-Einstellungen, Schema) wird nicht verändert.
    def _freie_id(self, verbindung, sequenz: str, tabelle: str) -> int:
        for _ in range(10_000):
            neue_id = verbindung.execute(f"SELECT nextval('{sequenz}')").fetchone()[0]
            # Ohne ONLY: durchsicht schließt behandlung und fuetterung ein.
            belegt = verbindung.execute(f"SELECT 1 FROM {tabelle} WHERE id = %s",
                                        [neue_id]).fetchone()
            if not belegt:
                return neue_id
        raise SpeicherFehler(f"Keine freie id in {sequenz} gefunden.")

    def _einfuegen(self, tabelle: str, felder: list[str], werte: dict,
                   sequenz: str, familie: str) -> int:
        """INSERT mit geprüft freier id in einer Transaktion."""
        import psycopg

        sql = (f"INSERT INTO {tabelle} (id, {', '.join(felder)}) "
               f"VALUES (%s, {', '.join(['%s'] * len(felder))})")
        try:
            with psycopg.connect(self._angaben) as verbindung:
                with verbindung.transaction():
                    neue_id = self._freie_id(verbindung, sequenz, familie)
                    verbindung.execute(sql, [neue_id] + [werte.get(f) for f in felder])
                    return neue_id
        except psycopg.Error as fehler:
            log.error("Anlegen in %s fehlgeschlagen: %s – %s", tabelle,
                      type(fehler).__name__, getattr(fehler.diag, "message_primary", ""))
            raise SpeicherFehler("Nicht in der Datenbank gespeichert. "
                                 "Details stehen im Protokoll.") from fehler

    # ------------------------------------------------------------------
    # Einträge
    # ------------------------------------------------------------------
    def eintrag_anlegen(self, art: str, werte: dict) -> int:
        """INSERT nur in die Tabelle der Art – kein zusätzlicher Durchsicht-Datensatz.

        Die id stammt aus ``durchsicht_seq`` und ist in durchsicht, behandlung
        und fuetterung noch nicht vergeben.
        """
        self._werte_pruefen(art, werte, neu=True)
        felder = felder_der_art(art)
        neue_id = self._einfuegen(art, felder, werte, "durchsicht_seq", "durchsicht")
        self._eintraege.append(Eintrag(art=art, id=neue_id,
                                       werte={f: werte.get(f) for f in felder}))
        return neue_id

    def eintrag_aendern(self, art: str, eintrag_id: int, werte: dict) -> None:
        """UPDATE ONLY <art>: trifft nie gleich nummerierte Datensätze anderer Tabellen.

        Wichtig, weil es in ``biene`` Durchsichten und Behandlungen mit
        derselben id gibt. Nur übergebene Felder werden geändert.
        """
        self._werte_pruefen(art, werte, neu=False)
        eintrag = self._eintrag_finden(art, eintrag_id)
        felder = [f for f in felder_der_art(art) if f in werte]
        if not felder:
            return
        sql = (f"UPDATE ONLY {art} SET {', '.join(f + ' = %s' for f in felder)} "
               "WHERE id = %s")
        self._schreiben(sql, [werte[f] for f in felder] + [eintrag_id])
        for f in felder:
            eintrag.werte[f] = werte[f]

    # ------------------------------------------------------------------
    # Völker
    # ------------------------------------------------------------------
    def volk_anlegen(self, werte: dict) -> int:
        if not werte.get("volk"):
            raise SpeicherFehler("Bitte einen Volksnamen auswählen.")
        self._erstellt_pruefen(werte)
        neue_id = self._einfuegen("volk", VOLK_FELDER, werte, "volk_seq", "volk")
        self._voelker.append(Volk(id=neue_id, **{f: werte.get(f) for f in VOLK_FELDER}))
        return neue_id

    def volk_aendern(self, volk_id: int, werte: dict) -> None:
        self._erstellt_pruefen(werte)
        volk = self._volk_finden(volk_id)
        # Der Volksname ist nach Anlage nicht umbenennbar.
        felder = [f for f in VOLK_FELDER if f != "volk" and f in werte]
        if not felder:
            return
        sql = (f"UPDATE ONLY volk SET {', '.join(f + ' = %s' for f in felder)} "
               "WHERE id = %s")
        self._schreiben(sql, [werte[f] for f in felder] + [volk_id])
        for f in felder:
            setattr(volk, f, werte[f])
