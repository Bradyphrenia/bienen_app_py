"""Datenzugriff – die einzige Stelle, die Daten liest und schreibt.

Die Anwendung arbeitet mit einer Arbeitskopie im Arbeitsspeicher
(``BeispielDatenquelle``): entweder nur lesend aus ``biene`` geladen
(siehe ``biene_lesen.py``) oder mit erfundenen Beispieldaten. Änderungen
gehen beim Beenden verloren; in die Datenbank ``biene`` wird nicht geschrieben.

Für die spätere PostgreSQL-Anbindung wird eine zweite Klasse mit denselben
Methodennamen geschrieben. Oberfläche und Regeln bleiben dann unverändert.
Hinweise für diese spätere Klasse stehen jeweils in den Kommentaren
("PostgreSQL:").
"""

from __future__ import annotations

import copy
import logging
from contextlib import contextmanager
from dataclasses import fields

from . import beispieldaten
from .biene_lesen import Datenbestand
from .modelle import (BEHANDLUNG, DURCHSICHT, FUETTERUNG, VOLK_FELDER, Eintrag,
                      Volk, felder_der_art)
from .regeln import bewertung_pruefen, ist_aktiv

log = logging.getLogger(__name__)


class SpeicherFehler(Exception):
    """Verständliche Meldung für die Oberfläche, wenn Speichern scheitert."""


class BeispielDatenquelle:
    # Wird in der Statuszeile angezeigt, damit jederzeit erkennbar ist, dass
    # nicht mit der produktiven Datenbank "biene" gearbeitet wird.
    BESCHREIBUNG = ("Beispieldaten – keine Verbindung zur Datenbank „biene“. "
                    "Änderungen gehen beim Beenden verloren.")

    def __init__(self, bestand: Datenbestand | None = None) -> None:
        """Ohne ``bestand``: erfundene Beispieldaten.

        Mit ``bestand`` (aus ``biene_lesen.bestand_lesen``): Arbeitskopie der
        nur lesend geladenen Datenbankdaten. Gespeichert wird in beiden Fällen
        nur im Arbeitsspeicher.
        """
        if bestand is None:
            bestand = Datenbestand(
                voelker=beispieldaten.beispiel_voelker(),
                eintraege=beispieldaten.beispiel_eintraege(),
                koeniginnen=beispieldaten.beispiel_koeniginnen(),
                mengeneinheiten=beispieldaten.beispiel_mengeneinheiten(),
                staende=[],  # aus vorhandenen volk.stand-Werten
                zusaetzliche_volksnamen=beispieldaten.beispiel_zusaetzliche_volksnamen(),
                beschreibung=self.BESCHREIBUNG,
            )
        self.beschreibung = bestand.beschreibung or self.BESCHREIBUNG
        self._voelker: list[Volk] = bestand.voelker
        self._eintraege: list[Eintrag] = bestand.eintraege
        self._koeniginnen = bestand.koeniginnen
        self._mengeneinheiten = bestand.mengeneinheiten
        self._staende = bestand.staende
        self._freie_namen = bestand.zusaetzliche_volksnamen
        # Nachbildung der Sequenzen volk_seq und durchsicht_seq.
        # durchsicht_seq wird von allen drei Eintragstabellen gemeinsam genutzt.
        self._volk_seq = max((v.id for v in self._voelker), default=0)
        self._durchsicht_seq = max((e.id for e in self._eintraege), default=0)

    # ------------------------------------------------------------------
    # Transaktion
    # ------------------------------------------------------------------
    @contextmanager
    def _transaktion(self):
        """Alles oder nichts: bei einem Fehler den alten Stand wiederherstellen.

        PostgreSQL: ``with verbindung.transaction():`` – ein Fehler löst
        automatisch ein ROLLBACK aus.
        """
        sicherung = (copy.deepcopy(self._voelker), copy.deepcopy(self._eintraege),
                     self._volk_seq, self._durchsicht_seq)
        try:
            yield
        except Exception:
            (self._voelker, self._eintraege,
             self._volk_seq, self._durchsicht_seq) = sicherung
            log.exception("Speichern fehlgeschlagen, Änderungen zurückgerollt")
            raise

    # ------------------------------------------------------------------
    # Völker
    # ------------------------------------------------------------------
    def aktive_voelker(self) -> list[Volk]:
        # PostgreSQL: SELECT ... FROM volk WHERE aufgeloest IS NULL ORDER BY volk
        aktive = [copy.copy(v) for v in self._voelker if ist_aktiv(v)]
        aktive.sort(key=lambda v: (v.stand or "", v.volk or ""))
        return aktive

    def volk_laden(self, volk_id: int) -> Volk:
        for v in self._voelker:
            if v.id == volk_id:
                return copy.copy(v)
        raise SpeicherFehler(f"Volk mit id {volk_id} nicht gefunden.")

    def volk_anlegen(self, werte: dict) -> int:
        """Neues Volk speichern; die id kommt aus der Sequenz (volk_seq)."""
        if not werte.get("volk"):
            # Ohne Namen ließe sich das Volk keinem Platz zuordnen.
            raise SpeicherFehler("Bitte einen Volksnamen auswählen.")
        self._erstellt_pruefen(werte)
        with self._transaktion():
            self._volk_seq += 1
            volk = Volk(id=self._volk_seq, **{f: werte.get(f) for f in VOLK_FELDER})
            self._voelker.append(volk)
            return volk.id

    def volk_aendern(self, volk_id: int, werte: dict) -> None:
        """Bestehendes Volk ändern. Der Volksname bleibt unverändert."""
        self._erstellt_pruefen(werte)
        with self._transaktion():
            volk = self._volk_finden(volk_id)
            for name in VOLK_FELDER:
                if name == "volk":
                    continue  # nach Anlage nicht umbenennbar
                if name in werte:
                    setattr(volk, name, werte[name])

    def _erstellt_pruefen(self, werte: dict) -> None:
        # Datum ist Pflicht: Ohne Erstellungsdatum lässt sich die Belegung
        # nicht von früheren Belegungen desselben Platzes trennen.
        if werte.get("erstellt") is None:
            raise SpeicherFehler("Bitte ein Erstellungsdatum angeben.")
        aufgeloest = werte.get("aufgeloest")
        if aufgeloest is not None and aufgeloest < werte["erstellt"]:
            raise SpeicherFehler("Das Auflösungsdatum liegt vor dem Erstellungsdatum.")

    def _volk_finden(self, volk_id: int) -> Volk:
        for v in self._voelker:
            if v.id == volk_id:
                return v
        raise SpeicherFehler(f"Volk mit id {volk_id} nicht gefunden.")

    # ------------------------------------------------------------------
    # Einträge (Durchsicht, Behandlung, Fütterung)
    # ------------------------------------------------------------------
    def eintraege_zum_namen(self, volksname: str) -> list[Eintrag]:
        """Alle Einträge zu einem Volksnamen – aller Belegungen.

        Die Auswahl der richtigen Belegung (Zeitraum) erfolgt in regeln.py.

        Tabellenvererbung – PostgreSQL: ``SELECT tableoid::regclass AS art,
        ... FROM durchsicht WHERE volk = %s`` liefert alle drei Arten auf
        einmal, ``tableoid`` verrät die Herkunftstabelle. Für ihre
        Zusatzfelder müssen behandlung und fuetterung einzeln gelesen werden.
        """
        return [copy.deepcopy(e) for e in self._eintraege if e.wert("volk") == volksname]

    def eintrag_laden(self, art: str, eintrag_id: int) -> Eintrag:
        return copy.deepcopy(self._eintrag_finden(art, eintrag_id))

    def eintrag_anlegen(self, art: str, werte: dict) -> int:
        """Neuen Eintrag genau in der Tabelle seiner Art speichern.

        Eine Behandlung oder Fütterung erzeugt KEINEN zusätzlichen
        Durchsicht-Datensatz. PostgreSQL: ``INSERT INTO behandlung ...``
        legt den Datensatz nur in der Kindtabelle an; über die Vererbung
        ist er trotzdem in ``durchsicht`` sichtbar.
        """
        self._werte_pruefen(art, werte, neu=True)
        with self._transaktion():
            self._durchsicht_seq += 1
            eintrag = Eintrag(art=art, id=self._durchsicht_seq,
                              werte={f: werte.get(f) for f in felder_der_art(art)})
            self._eintraege.append(eintrag)
            return eintrag.id

    def eintrag_aendern(self, art: str, eintrag_id: int, werte: dict) -> None:
        """Genau einen Datensatz ändern: bestimmt durch Tabelle UND id.

        PostgreSQL: ``UPDATE ONLY durchsicht ... WHERE id = %s`` für reguläre
        Durchsichten. Ohne ``ONLY`` würde ein UPDATE auf durchsicht auch einen
        gleichnamigen Datensatz in behandlung/fuetterung treffen.
        Für die anderen Arten ``UPDATE behandlung``/``UPDATE fuetterung``.
        """
        self._werte_pruefen(art, werte, neu=False)
        with self._transaktion():
            eintrag = self._eintrag_finden(art, eintrag_id)
            for name in felder_der_art(art):
                # Nur übergebene Felder ändern, alle übrigen Werte bleiben erhalten.
                if name in werte:
                    eintrag.werte[name] = werte[name]

    def _eintrag_finden(self, art: str, eintrag_id: int) -> Eintrag:
        for e in self._eintraege:
            if e.art == art and e.id == eintrag_id:
                return e
        raise SpeicherFehler(f"Eintrag {art} mit id {eintrag_id} nicht gefunden.")

    def _werte_pruefen(self, art: str, werte: dict, neu: bool) -> None:
        if art not in (DURCHSICHT, BEHANDLUNG, FUETTERUNG):
            raise SpeicherFehler(f"Unbekannte Eintragsart: {art}")
        # Beim Ändern zählen nur übergebene Felder; nicht übergebene bleiben erhalten.
        if (neu or "datum" in werte) and werte.get("datum") is None:
            # Vom Nutzer festgelegt: Datum ist Pflicht (Vorgabe: heutiger Tag).
            # Ohne Datum ließe sich der Eintrag keiner Belegung zuordnen.
            raise SpeicherFehler("Bitte ein Datum angeben.")
        for feld in ("sanftmut", "volksstaerke"):
            meldung = bewertung_pruefen(werte.get(feld))
            if meldung:
                raise SpeicherFehler(meldung)

    # ------------------------------------------------------------------
    # Auswahllisten (keine freie Eingabe neuer Werte im Frontend)
    # ------------------------------------------------------------------
    def volksnamen(self) -> list[str]:
        """Vorhandene Volksnamen plus die über Navicat vorgegebenen Namen."""
        namen = {v.volk for v in self._voelker if v.volk} | set(self._freie_namen)
        return sorted(namen)

    def koeniginnen(self) -> list[str]:
        # PostgreSQL: Tabelle koenigin – Anzeige-/Schlüsselspalte noch offen.
        return list(self._koeniginnen)

    def mengeneinheiten(self) -> list[str]:
        # PostgreSQL: Tabelle mengeneinheit – Spalten noch offen.
        return list(self._mengeneinheiten)

    def staende(self) -> list[str]:
        # Aus der Datenbank: Tabelle stand, Spalte kuerzel (passt zu volk.stand).
        # Bei Beispieldaten: vorhandene Werte aus volk.stand.
        if self._staende:
            return list(self._staende)
        return self._vorhandene_volkwerte("stand")

    def beutentypen(self) -> list[str]:
        return self._vorhandene_volkwerte("typ")

    def raehmchenmasse(self) -> list[str]:
        return self._vorhandene_volkwerte("raehmchenmass")

    def behandlungsmittel(self) -> list[str]:
        return self._vorhandene_eintragswerte(BEHANDLUNG, "behandlung")

    def anwendungsformen(self) -> list[str]:
        return self._vorhandene_eintragswerte(BEHANDLUNG, "anwendungsform")

    def futtersorten(self) -> list[str]:
        return self._vorhandene_eintragswerte(FUETTERUNG, "futter")

    def _vorhandene_volkwerte(self, feld: str) -> list[str]:
        assert feld in {f.name for f in fields(Volk)}
        # PostgreSQL: SELECT DISTINCT <feld> FROM volk WHERE <feld> IS NOT NULL
        return sorted({getattr(v, feld) for v in self._voelker if getattr(v, feld)})

    def _vorhandene_eintragswerte(self, art: str, feld: str) -> list[str]:
        # PostgreSQL: SELECT DISTINCT <feld> FROM <art> WHERE <feld> IS NOT NULL
        return sorted({e.wert(feld) for e in self._eintraege
                       if e.art == art and e.wert(feld)})
