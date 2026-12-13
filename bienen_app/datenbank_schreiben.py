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
Nach dem Commit lesen die Ansichten den aktuellen Stand erneut.
"""

from __future__ import annotations

import logging

from psycopg_pool import ConnectionPool

from .datenzugriff import Eingabepruefung, SpeicherFehler
from .datenbank_lesen import DatenbankLeser
from .modelle import (ABFUELLUNG_FELDER, ERNTE_FELDER, KOENIGIN_FELDER, VOLK_FELDER,
                      ZUCHTSERIE_BERECHNET, ZUCHTSERIE_FELDER, SCHLEUDERUNG_FELDER,
                      GEWICHT_FELDER, felder_der_art)

log = logging.getLogger(__name__)


class DatenbankDatenquelle(DatenbankLeser, Eingabepruefung):
    def __init__(self, pool: ConnectionPool, name: str) -> None:
        super().__init__(pool)
        self._datenbankname = name
        self.beschreibung = (f"Datenbank „{self._datenbankname}“ – Speichern schreibt in die "
                             "Datenbank. Löschen nur über Navicat.")

    # ------------------------------------------------------------------
    def _schreiben(self, sql: str, parameter: list) -> tuple | None:
        """Führt genau eine schreibende Anweisung in einer Transaktion aus.

        Für UPDATE (Anlegen siehe ``_einfuegen``). Mit ``RETURNING`` wird die
        zurückgegebene Zeile geliefert, sonst None. Bei jedem Fehler
        rollt psycopg die Transaktion zurück.
        """
        import psycopg

        try:
            with self.verbindung() as verbindung:
                with verbindung.transaction():
                    cur = verbindung.execute(sql, parameter)
                    if cur.rowcount != 1:
                        # Erzwingt ROLLBACK: lieber nichts als den falschen Datensatz.
                        raise SpeicherFehler(
                            f"Erwartet war genau ein Datensatz, betroffen: {cur.rowcount}.")
                    return cur.fetchone() if cur.description else None
        except SpeicherFehler:
            log.error("Speichern zurückgerollt: falsche Anzahl Datensätze")
            raise
        except psycopg.Error as fehler:
            log.error("Speichern in %s fehlgeschlagen: %s – %s",
                      self._datenbankname, type(fehler).__name__,
                      getattr(fehler.diag, "message_primary", ""))
            raise SpeicherFehler("Nicht in der Datenbank gespeichert. "
                                 "Details stehen im Protokoll.") from fehler

    # ------------------------------------------------------------------
    # Freie id aus der Sequenz
    # ------------------------------------------------------------------
    # Die Zähler (Sequenzen) sollen laut Nutzer nur doppelte ids verhindern;
    # Lücken und zurückliegende Stände sind egal (z. B. nach dem Löschen in
    # Navicat) und werden nicht korrigiert (12. Dezember 2026).
    # Befund in „biene“ (4. Dezember 2026): volk_seq und durchsicht_seq liegen
    # hinter den größten vorhandenen ids (z. B. durch Einträge mit fester id
    # über Navicat). Ein einfaches nextval() würde dann eine schon vergebene
    # id liefern – bei volk ein Fehler wegen des Primärschlüssels.
    #
    # Tabellenvererbung: behandlung und fuetterung erben von durchsicht, haben
    # aber jeweils einen EIGENEN Primärschlüssel. Gleiche ids in durchsicht und
    # behandlung sind daher zulässig (vom Nutzer bestätigt, 12. Dezember 2026);
    # eindeutig ist ein Eintrag über Tabelle + id. Die App vergibt für NEUE
    # Einträge trotzdem eine in der ganzen Familie freie id (vorläufige,
    # umkehrbare Entscheidung): So bleibt auch eine Abfrage auf durchsicht
    # ohne ONLY eindeutig. nextval() wird so oft aufgerufen, bis die id frei
    # ist; Sequenz-Einstellungen und Schema werden nicht verändert.
    def _freie_id(self, verbindung, sequenz: str, tabelle: str) -> int:
        for _ in range(10_000):
            neue_id = verbindung.execute("SELECT nextval(%s::regclass)",
                                         [f"public.{sequenz}"]).fetchone()[0]
            # Ohne ONLY: durchsicht schließt behandlung und fuetterung ein.
            belegt = verbindung.execute(f"SELECT 1 FROM public.{tabelle} WHERE id = %s",
                                        [neue_id]).fetchone()
            if not belegt:
                return neue_id
        raise SpeicherFehler(f"Keine freie id in {sequenz} gefunden.")

    def _einfuegen(self, tabelle: str, felder: list[str], werte: dict,
                   sequenz: str, familie: str,
                   rueckgabe: list[str] | tuple[str, ...] = ()) -> tuple:
        """INSERT mit geprüft freier id in einer Transaktion.

        Liefert ``(id, *rueckgabe)``: die neue id und die Spalten aus
        ``rueckgabe`` so, wie die Datenbank sie gespeichert hat (z. B. vom
        Trigger berechnete Termine einer Zuchtserie).
        """
        import psycopg

        sql = (f"INSERT INTO public.{tabelle} (id, {', '.join(felder)}) "
               f"VALUES (%s, {', '.join(['%s'] * len(felder))}) "
               f"RETURNING {', '.join(['id', *rueckgabe])}")
        try:
            with self.verbindung() as verbindung:
                with verbindung.transaction():
                    neue_id = self._freie_id(verbindung, sequenz, familie)
                    zeile = verbindung.execute(
                        sql, [neue_id] + [werte.get(f) for f in felder]).fetchone()
                    if zeile is None:
                        raise SpeicherFehler("Die Datenbank hat keinen Datensatz angelegt.")
                    return zeile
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
        neue_id = self._einfuegen(art, felder, werte, "durchsicht_seq", "durchsicht")[0]
        return neue_id

    def eintrag_aendern(self, art: str, eintrag_id: int, werte: dict) -> None:
        """UPDATE ONLY <art>: trifft nie gleich nummerierte Datensätze anderer Tabellen.

        Wichtig, weil es in ``biene`` Durchsichten und Behandlungen mit
        derselben id gibt. Nur übergebene Felder werden geändert.
        """
        self._werte_pruefen(art, werte, neu=False)
        felder = [f for f in felder_der_art(art) if f in werte]
        if not felder:
            return
        sql = (f"UPDATE ONLY public.{art} SET {', '.join(f + ' = %s' for f in felder)} "
               "WHERE id = %s")
        self._schreiben(sql, [werte[f] for f in felder] + [eintrag_id])

    # ------------------------------------------------------------------
    # Völker
    # ------------------------------------------------------------------
    def volk_anlegen(self, werte: dict) -> int:
        self._neues_volk_pruefen(werte)
        neue_id = self._einfuegen("volk", VOLK_FELDER, werte, "volk_seq", "volk")[0]
        return neue_id

    def volk_aendern(self, volk_id: int, werte: dict) -> None:
        self._erstellt_pruefen(werte)
        # Der Volksname ist nach Anlage nicht umbenennbar.
        felder = [f for f in VOLK_FELDER if f != "volk" and f in werte]
        if not felder:
            return
        sql = (f"UPDATE ONLY public.volk SET {', '.join(f + ' = %s' for f in felder)} "
               "WHERE id = %s")
        self._schreiben(sql, [werte[f] for f in felder] + [volk_id])

    # ------------------------------------------------------------------
    # Modul „Zucht“
    # ------------------------------------------------------------------
    # Auch koenigin_seq (23) und zuchtserie_seq (9) liegen in „biene“ hinter
    # den größten ids (68 bzw. 18; gelesen am 12. Dezember 2026). Deshalb
    # dieselbe Suche nach einer freien id wie bei Völkern und Einträgen.
    def koenigin_anlegen(self, werte: dict) -> int:
        self._koenigin_pruefen(werte, neu=True)
        neue_id = self._einfuegen("koenigin", KOENIGIN_FELDER, werte,
                                  "koenigin_seq", "koenigin")[0]
        return neue_id

    def koenigin_aendern(self, koenigin_id: int, werte: dict) -> None:
        koenigin = self.koenigin_laden(koenigin_id)
        self._koenigin_pruefen(werte, neu=False, vorhanden=koenigin)
        felder = self._koenigin_felder(werte)  # ohne Namen: nach Anlage gesperrt
        if not felder:
            return
        sql = (f"UPDATE ONLY public.koenigin SET {', '.join(f + ' = %s' for f in felder)} "
               "WHERE id = %s")
        self._schreiben(sql, [werte[f] for f in felder] + [koenigin_id])

    def zuchtserie_anlegen(self, werte: dict) -> int:
        """INSERT; Verschulen und Schlupf übernimmt die App aus der Datenbank.

        Der Trigger ``trg_setze_zucht_daten`` berechnet beide Termine. Die
        App schreibt sie nie selbst und liest sie per ``RETURNING`` zurück,
        damit die Anzeige genau dem gespeicherten Stand entspricht.
        """
        self._zuchtserie_pruefen(werte)
        neue_id, *_ = self._einfuegen(
            "zuchtserie", ZUCHTSERIE_FELDER, werte, "zuchtserie_seq", "zuchtserie",
            rueckgabe=ZUCHTSERIE_BERECHNET)
        return neue_id

    def zuchtserie_aendern(self, serie_id: int, werte: dict) -> None:
        """UPDATE; der Trigger berechnet Verschulen und Schlupf dabei neu.

        Achtung bei alten Serien: Auch wenn Datum und Rasse gleich bleiben,
        ersetzt die Datenbank die gespeicherten Termine durch berechnete.
        Die Maske weist vorher darauf hin.
        """
        serie = self.zuchtserie_laden(serie_id)
        self._zuchtserie_pruefen(werte, serie)
        felder = [f for f in ZUCHTSERIE_FELDER if f in werte]
        if not felder:
            return
        sql = (f"UPDATE ONLY public.zuchtserie SET {', '.join(f + ' = %s' for f in felder)} "
               f"WHERE id = %s RETURNING {', '.join(ZUCHTSERIE_BERECHNET)}")
        self._schreiben(sql, [werte[f] for f in felder] + [serie_id])

    # ------------------------------------------------------------------
    # Module „Gewichte“ und „Ernte, Schleudern & Abfüllen“
    # ------------------------------------------------------------------
    def _aendern(self, tabelle: str, felder: list[str], datensatz_id: int, werte: dict) -> None:
        """UPDATE ONLY <tabelle> mit den übergebenen Feldern."""
        felder = [f for f in felder if f in werte]
        if not felder:
            return
        sql = (f"UPDATE ONLY public.{tabelle} SET {', '.join(f + ' = %s' for f in felder)} "
               "WHERE id = %s")
        self._schreiben(sql, [werte[f] for f in felder] + [datensatz_id])

    def gewicht_anlegen(self, werte: dict) -> int:
        self._gewicht_pruefen(werte, neu=True)
        zeile = self._einfuegen("gewichte", GEWICHT_FELDER, werte, "gewichte_seq",
                                "gewichte", GEWICHT_FELDER)
        return zeile[0]

    def gewicht_aendern(self, gewicht_id: int, werte: dict) -> None:
        self._gewicht_pruefen(werte, neu=False)
        self._aendern("gewichte", GEWICHT_FELDER, gewicht_id, werte)

    def ernte_anlegen(self, werte: dict) -> int:
        """id aus ernte_seq – am 12. Dezember 2026 auf Wunsch des Nutzers angelegt.

        Vorher hatte ernte keine Sequenz. Ohne ernte_seq (z. B. eine alte
        Testkopie) schlägt das Anlegen mit einer Meldung fehl; Anlage siehe
        Entwurf Abschnitt 15.
        """
        self._datum_pruefen(werte, neu=True)
        neue_id = self._einfuegen("ernte", ERNTE_FELDER, werte, "ernte_seq", "ernte")[0]
        return neue_id

    def ernte_aendern(self, ernte_id: int, werte: dict) -> None:
        self._datum_pruefen(werte, neu=False)
        self._aendern("ernte", ERNTE_FELDER, ernte_id, werte)

    def schleuderung_anlegen(self, werte: dict) -> int:
        self._datum_pruefen(werte, neu=True)
        neue_id = self._einfuegen("schleuderung", SCHLEUDERUNG_FELDER, werte,
                                  "schleuderung_seq", "schleuderung")[0]
        return neue_id

    def schleuderung_aendern(self, schleuderung_id: int, werte: dict) -> None:
        self._datum_pruefen(werte, neu=False)
        self._aendern("schleuderung", SCHLEUDERUNG_FELDER, schleuderung_id, werte)

    def abfuellung_anlegen(self, werte: dict) -> int:
        # abfuellung_seq (1) liegt weit hinter der größten id (25; 12. Dezember 2026).
        self._datum_pruefen(werte, neu=True)
        neue_id = self._einfuegen("abfuellung", ABFUELLUNG_FELDER, werte,
                                  "abfuellung_seq", "abfuellung")[0]
        return neue_id

    def abfuellung_aendern(self, abfuellung_id: int, werte: dict) -> None:
        self._datum_pruefen(werte, neu=False)
        self._aendern("abfuellung", ABFUELLUNG_FELDER, abfuellung_id, werte)
