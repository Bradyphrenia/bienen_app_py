"""Schnittstelle, gemeinsame Prüfungen und lokale Datenquelle."""

import copy
import logging
from contextlib import contextmanager
from dataclasses import dataclass, fields
from datetime import date, datetime
from math import isfinite
from typing import Protocol

from . import beispieldaten
from .biene_lesen import Datenbestand
from .modelle import (ABFUELLUNG_FELDER, BEHANDLUNG, DURCHSICHT, ERNTE_FELDER,
                      FUETTERUNG, KOENIGIN_FELDER, VOLK_FELDER, ZUCHTSERIE_FELDER,
                      SCHLEUDERUNG_FELDER, Abfuellung, Bewertung, Eintrag, Ernte, Koenigin,
                      GEWICHT_FELDER, Gewicht, Schleuderung, Volk, Zuchtserie, felder_der_art)
from .regeln import (bewertung_pruefen, eintraege_der_belegung, ist_aktiv, letzte_bewertung,
                     letzte_regulaere_durchsicht, zuchtdatum_pruefen, zuchttermine)

KOENIGIN_STATUS = ["aktiv", "inaktiv"]

log = logging.getLogger(__name__)


class SpeicherFehler(Exception):
    """Verständliche Meldung für die Oberfläche, wenn Speichern scheitert."""


@dataclass
class Volksstand:
    volk: Volk
    sanftmut: Bewertung | None
    volksstaerke: Bewertung | None
    durchsicht: date | None


def volksstand(volk: Volk, eintraege: list[Eintrag]) -> Volksstand:
    return Volksstand(volk, letzte_bewertung(eintraege, volk, "sanftmut"),
                      letzte_bewertung(eintraege, volk, "volksstaerke"),
                      letzte_regulaere_durchsicht(eintraege, volk))


@dataclass
class GewichtSeite:
    namen: list[str]
    jahre: list[int]
    volk: str | None
    jahr: int | None
    start: int
    zeilen: list[Gewicht]
    weitere: bool


SEITENGROESSE = 100


class Datenquelle(Protocol):
    beschreibung: str
    hintergrund: bool

    def schliessen(self) -> None: ...
    def aktive_voelker(self) -> list[Volk]: ...
    def uebersicht(self) -> list[Volksstand]: ...
    def volk_laden(self, volk_id: int) -> Volk: ...
    def volk_anlegen(self, werte: dict) -> int: ...
    def volk_aendern(self, volk_id: int, werte: dict) -> None: ...
    def eintraege(self, volk: Volk) -> list[Eintrag]: ...
    def eintrag_laden(self, art: str, eintrag_id: int) -> Eintrag: ...
    def eintrag_anlegen(self, art: str, werte: dict) -> int: ...
    def eintrag_aendern(self, art: str, eintrag_id: int, werte: dict) -> None: ...
    def volksnamen(self) -> list[str]: ...
    def koeniginnen(self) -> list[str]: ...
    def mengeneinheiten(self) -> list[str]: ...
    def staende(self) -> list[str]: ...
    def beutentypen(self) -> list[str]: ...
    def raehmchenmasse(self) -> list[str]: ...
    def behandlungsmittel(self) -> list[str]: ...
    def anwendungsformen(self) -> list[str]: ...
    def futtersorten(self) -> list[str]: ...
    def koenigin_liste(self, nur_aktive: bool = False) -> list[Koenigin]: ...
    def koenigin_laden(self, koenigin_id: int) -> Koenigin: ...
    def koenigin_anlegen(self, werte: dict) -> int: ...
    def koenigin_aendern(self, koenigin_id: int, werte: dict) -> None: ...
    def zuchtserien_liste(self) -> list[Zuchtserie]: ...
    def seriennamen(self) -> list[str]: ...
    def zuchtserie_laden(self, serie_id: int) -> Zuchtserie: ...
    def zuchtserie_anlegen(self, werte: dict) -> int: ...
    def zuchtserie_aendern(self, serie_id: int, werte: dict) -> None: ...
    def zuechter_kuerzel(self) -> list[str]: ...
    def paarungsarten(self) -> list[str]: ...
    def rassen(self) -> list[str]: ...
    def zeichnungen(self) -> list[str]: ...
    def koenigin_status(self) -> list[str]: ...
    def gewichte_liste(self, volk: str | None = None, jahr: int | None = None,
                       start: int = 0, limit: int = 100) -> list[Gewicht]: ...
    def gewicht_namen(self) -> list[str]: ...
    def gewicht_position(self, messung: Gewicht, volk: str | None, jahr: int | None) -> int: ...
    def jahre(self, tabelle: str) -> list[int]: ...
    def gewicht_laden(self, gewicht_id: int) -> Gewicht: ...
    def gewicht_anlegen(self, werte: dict) -> int: ...
    def gewicht_aendern(self, gewicht_id: int, werte: dict) -> None: ...
    def ernten_liste(self, jahr: int | None = None) -> list[Ernte]: ...
    def ernte_laden(self, ernte_id: int) -> Ernte: ...
    def ernte_anlegen(self, werte: dict) -> int: ...
    def ernte_aendern(self, ernte_id: int, werte: dict) -> None: ...
    def schleuderungen_liste(self, jahr: int | None = None) -> list[Schleuderung]: ...
    def schleuderung_laden(self, schleuderung_id: int) -> Schleuderung: ...
    def schleuderung_anlegen(self, werte: dict) -> int: ...
    def schleuderung_aendern(self, schleuderung_id: int, werte: dict) -> None: ...
    def abfuellungen_liste(self, jahr: int | None = None) -> list[Abfuellung]: ...
    def abfuellung_laden(self, abfuellung_id: int) -> Abfuellung: ...
    def abfuellung_anlegen(self, werte: dict) -> int: ...
    def abfuellung_aendern(self, abfuellung_id: int, werte: dict) -> None: ...
    def ernte_honigsorten(self) -> list[str]: ...
    def schleuderung_honigsorten(self) -> list[str]: ...
    def schleuderung_staende(self) -> list[str]: ...
    def abfuellung_honigsorten(self) -> list[str]: ...
    def ernte_einheiten(self) -> list[str]: ...
    def honigbehaelter(self) -> list[str]: ...


OHNE_DATUM = 0


def im_jahr(datum: date | None, jahr: int | None) -> bool:
    return jahr is None or (datum.year if datum else OHNE_DATUM) == jahr


def gewicht_seite(daten: Datenquelle, volk: str | None, jahr: int | None,
                  start: int, auswahl: int | None, filter_laden: bool) -> GewichtSeite:
    if auswahl is not None:
        messung = daten.gewicht_laden(auswahl)
        # Nur aktive Filter bei einer Verschiebung der Messung mitführen.
        if volk:
            volk = messung.volk
        if jahr and messung.datum:
            jahr = messung.datum.year
        rang = daten.gewicht_position(messung, volk, jahr)
        start = rang // SEITENGROESSE * SEITENGROESSE
    zeilen = daten.gewichte_liste(volk, jahr, start, SEITENGROESSE + 1)
    return GewichtSeite(daten.gewicht_namen() if filter_laden else [],
                        daten.jahre("gewichte") if filter_laden else [], volk, jahr, start,
                        zeilen[:SEITENGROESSE], len(zeilen) > SEITENGROESSE)


class Eingabepruefung:
    """Gemeinsame Regeln für lokale und persistente Änderungen."""

    def _neues_volk_pruefen(self, werte: dict) -> None:
        if not werte.get("volk"):
            # Ohne Namen ließe sich das Volk keinem Platz zuordnen.
            raise SpeicherFehler("Bitte einen Volksnamen auswählen.")
        if not (werte.get("stand") or "").strip():
            raise SpeicherFehler("Bitte einen Stand für das neue Volk auswählen.")
        self._erstellt_pruefen(werte)

    def _erstellt_pruefen(self, werte: dict) -> None:
        # Datum ist Pflicht: Ohne Erstellungsdatum lässt sich die Belegung
        # nicht von früheren Belegungen desselben Platzes trennen.
        if werte.get("erstellt") is None:
            raise SpeicherFehler("Bitte ein Erstellungsdatum angeben.")
        aufgeloest = werte.get("aufgeloest")
        if aufgeloest is not None and aufgeloest < werte["erstellt"]:
            raise SpeicherFehler("Das Auflösungsdatum liegt vor dem Erstellungsdatum.")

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

    @staticmethod
    def _koenigin_felder(werte: dict) -> list[str]:
        # Der Name steht in volk.koenigin („Zugeordnete Königin“). Eine
        # Umbenennung würde diese Zuordnung stillschweigend lösen – deshalb
        # ist der Name nach Anlage gesperrt (wie der Volksname); Umbenennen
        # nur bewusst über Navicat.
        return [f for f in KOENIGIN_FELDER if f != "koenigin" and f in werte]

    def _koenigin_pruefen(self, werte: dict, neu: bool,
                         vorhanden: Koenigin | None = None) -> None:
        if neu and not werte.get("koenigin"):
            # Ohne Namen ließe sich die Königin keinem Volk zuordnen.
            raise SpeicherFehler("Bitte einen Namen für die Königin angeben.")
        jahr = werte.get("jahr")
        # Nur der tatsächlich gespeicherte Altwert darf unverändert bleiben;
        # neue/geänderte Jahresangaben müssen weiterhin vierstellig sein.
        if not neu and vorhanden is not None and jahr == vorhanden.jahr:
            return
        if jahr is not None and not (len(jahr) == 4 and jahr.isdigit()):
            raise SpeicherFehler("Das Jahr bitte vierstellig angeben, z. B. 2026.")

    def _zuchtserie_pruefen(self, werte: dict, serie: Zuchtserie | None = None) -> None:
        if (serie is None or "zuchtserie" in werte) and not werte.get("zuchtserie"):
            raise SpeicherFehler("Bitte eine Bezeichnung für die Zuchtserie angeben.")
        # Auch eine reine Notizänderung löst die Terminberechnung erneut aus.
        datum = werte.get("datum", serie.datum if serie is not None else None)
        if datum is None:
            raise SpeicherFehler("Bitte ein Datum angeben.")
        meldung = zuchtdatum_pruefen(datum)
        if meldung:
            raise SpeicherFehler(meldung)

    @staticmethod
    def _gewicht_pruefen(werte: dict, neu: bool) -> None:
        if (neu or "datum" in werte) and not isinstance(werte.get("datum"), datetime):
            raise SpeicherFehler("Bitte Datum und Uhrzeit angeben.")
        if (neu or "volk" in werte) and not werte.get("volk"):
            raise SpeicherFehler("Bitte ein Volk auswählen.")
        if neu or "gewicht" in werte:
            wert = werte.get("gewicht")
            if wert is None or not isfinite(wert) or wert < 0:
                raise SpeicherFehler("Bitte ein Gewicht ab 0 angeben.")

    @staticmethod
    def _datum_pruefen(werte: dict, neu: bool) -> None:
        # Wie bei den Einträgen: Datum ist Pflicht (Vorgabe heute).
        if (neu or "datum" in werte) and werte.get("datum") is None:
            raise SpeicherFehler("Bitte ein Datum angeben.")


class BeispielDatenquelle(Eingabepruefung):
    hintergrund = False

    def schliessen(self) -> None:
        """Lokale Daten haben keine offene Verbindung."""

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
                koenigin_datensaetze=beispieldaten.beispiel_koenigin_datensaetze(),
                zuchtserien=beispieldaten.beispiel_zuchtserien(),
                zuechter=beispieldaten.beispiel_zuechter(),
                paarungsarten=beispieldaten.beispiel_paarungsarten(),
                ernten=beispieldaten.beispiel_ernten(),
                gewichte=beispieldaten.beispiel_gewichte(),
                schleuderungen=beispieldaten.beispiel_schleuderungen(),
                abfuellungen=beispieldaten.beispiel_abfuellungen(),
                honigsorten=beispieldaten.beispiel_honigsorten(),
                behaelter=beispieldaten.beispiel_behaelter(),
                beschreibung=self.BESCHREIBUNG,
            )
        self.beschreibung = bestand.beschreibung or self.BESCHREIBUNG
        self._voelker: list[Volk] = bestand.voelker
        self._eintraege: list[Eintrag] = bestand.eintraege
        self._koeniginnen = bestand.koeniginnen
        self._mengeneinheiten = bestand.mengeneinheiten
        self._staende = bestand.staende
        self._freie_namen = bestand.zusaetzliche_volksnamen
        self._koenigin_datensaetze: list[Koenigin] = bestand.koenigin_datensaetze
        self._zuchtserien: list[Zuchtserie] = bestand.zuchtserien
        self._zuechter = bestand.zuechter
        self._paarungsarten = bestand.paarungsarten
        self._ernten: list[Ernte] = bestand.ernten
        self._gewichte = bestand.gewichte
        self._schleuderungen = bestand.schleuderungen
        self._abfuellungen: list[Abfuellung] = bestand.abfuellungen
        self._honigsorten = bestand.honigsorten
        self._behaelter = bestand.behaelter
        # Nachbildung der Sequenzen volk_seq und durchsicht_seq.
        # durchsicht_seq wird von allen drei Eintragstabellen gemeinsam genutzt.
        self._volk_seq = max((v.id for v in self._voelker), default=0)
        self._durchsicht_seq = max((e.id for e in self._eintraege), default=0)
        self._koenigin_seq = max((k.id for k in self._koenigin_datensaetze), default=0)
        self._zuchtserie_seq = max((z.id for z in self._zuchtserien), default=0)
        self._ernte_id = max((e.id for e in self._ernten), default=0)
        self._schleuderung_seq = max((s.id for s in self._schleuderungen), default=0)
        self._abfuellung_seq = max((a.id for a in self._abfuellungen), default=0)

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
    def uebersicht(self) -> list[Volksstand]:
        return [volksstand(v, self._eintraege) for v in self.aktive_voelker()]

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
        self._neues_volk_pruefen(werte)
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

    def _volk_finden(self, volk_id: int) -> Volk:
        for v in self._voelker:
            if v.id == volk_id:
                return v
        raise SpeicherFehler(f"Volk mit id {volk_id} nicht gefunden.")

    # ------------------------------------------------------------------
    # Einträge (Durchsicht, Behandlung, Fütterung)
    # ------------------------------------------------------------------
    def eintraege(self, volk: Volk) -> list[Eintrag]:
        return copy.deepcopy(eintraege_der_belegung(self._eintraege, volk))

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

    # ------------------------------------------------------------------
    # Auswahllisten (keine freie Eingabe neuer Werte im Frontend)
    # ------------------------------------------------------------------
    def volksnamen(self) -> list[str]:
        """Vorhandene Volksnamen plus die über Navicat vorgegebenen Namen."""
        namen = {v.volk for v in self._voelker if v.volk} | set(self._freie_namen)
        return sorted(namen)

    def koeniginnen(self) -> list[str]:
        """Namen für „Zugeordnete Königin“ (Spalte koenigin.koenigin).

        Enthält auch Königinnen, die in dieser Sitzung im Modul „Zucht“
        angelegt wurden.
        """
        namen = set(self._koeniginnen) | {k.koenigin for k in self._koenigin_datensaetze
                                          if k.koenigin}
        return sorted(namen)

    def mengeneinheiten(self) -> list[str]:
        # Aus der Datenbank: Tabelle mengeneinheit, Spalte mengeneinheit.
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

    # ------------------------------------------------------------------
    # Modul „Zucht“: Königinnen (Tabelle koenigin)
    # ------------------------------------------------------------------
    def koenigin_liste(self, nur_aktive: bool = False) -> list[Koenigin]:
        """Königinnen, neuester Jahrgang zuerst; wahlweise nur Status „aktiv“."""
        liste = [copy.copy(k) for k in self._koenigin_datensaetze
                 if not nur_aktive or k.status == "aktiv"]
        liste.sort(key=lambda k: (k.koenigin or "").lower())
        liste.sort(key=lambda k: k.jahr or "", reverse=True)
        return liste

    def koenigin_laden(self, koenigin_id: int) -> Koenigin:
        return copy.copy(self._koenigin_finden(koenigin_id))

    def koenigin_anlegen(self, werte: dict) -> int:
        """Neue Königin; die id kommt aus der Sequenz (koenigin_seq)."""
        self._koenigin_pruefen(werte, neu=True)
        self._koenigin_seq += 1
        koenigin = Koenigin(id=self._koenigin_seq,
                            **{f: werte.get(f) for f in KOENIGIN_FELDER})
        self._koenigin_datensaetze.append(koenigin)
        return koenigin.id

    def koenigin_aendern(self, koenigin_id: int, werte: dict) -> None:
        """Königin ändern. Der Name bleibt unverändert (siehe ``_koenigin_felder``)."""
        koenigin = self._koenigin_finden(koenigin_id)
        self._koenigin_pruefen(werte, neu=False, vorhanden=koenigin)
        for name in self._koenigin_felder(werte):
            setattr(koenigin, name, werte[name])

    def _koenigin_finden(self, koenigin_id: int) -> Koenigin:
        for k in self._koenigin_datensaetze:
            if k.id == koenigin_id:
                return k
        raise SpeicherFehler(f"Königin mit id {koenigin_id} nicht gefunden.")

    # ------------------------------------------------------------------
    # Modul „Zucht“: Zuchtserien (Tabelle zuchtserie)
    # ------------------------------------------------------------------
    def seriennamen(self) -> list[str]:
        return sorted({s.zuchtserie for s in self._zuchtserien if s.zuchtserie})

    def zuchtserien_liste(self) -> list[Zuchtserie]:
        """Alle Zuchtserien, neueste zuerst (bei gleichem Datum höhere id zuerst)."""
        liste = [copy.copy(z) for z in self._zuchtserien]
        liste.sort(key=lambda z: (z.datum is not None, z.datum or date.min, z.id or 0),
                   reverse=True)
        return liste

    def zuchtserie_laden(self, serie_id: int) -> Zuchtserie:
        return copy.copy(self._zuchtserie_finden(serie_id))

    def zuchtserie_anlegen(self, werte: dict) -> int:
        """Neue Zuchtserie; die id kommt aus der Sequenz (zuchtserie_seq).

        PostgreSQL: Verschulen und Schlupf setzt der Trigger
        ``trg_setze_zucht_daten``. Die Arbeitskopie rechnet dafür mit
        ``regeln.zuchttermine`` nach.
        """
        self._zuchtserie_pruefen(werte)
        self._zuchtserie_seq += 1
        serie = Zuchtserie(id=self._zuchtserie_seq,
                           **{f: werte.get(f) for f in ZUCHTSERIE_FELDER})
        serie.verschulen, serie.schlupf = zuchttermine(serie.datum, serie.rasse)
        self._zuchtserien.append(serie)
        return serie.id

    def zuchtserie_aendern(self, serie_id: int, werte: dict) -> None:
        """Zuchtserie ändern; Verschulen und Schlupf werden neu berechnet.

        Wie in der Datenbank: Der Trigger rechnet bei JEDEM Speichern neu,
        auch wenn Datum und Rasse unverändert bleiben.
        """
        serie = self._zuchtserie_finden(serie_id)
        self._zuchtserie_pruefen(werte, serie)
        for name in ZUCHTSERIE_FELDER:
            if name in werte:
                setattr(serie, name, werte[name])
        serie.verschulen, serie.schlupf = zuchttermine(serie.datum, serie.rasse)

    def _zuchtserie_finden(self, serie_id: int) -> Zuchtserie:
        for z in self._zuchtserien:
            if z.id == serie_id:
                return z
        raise SpeicherFehler(f"Zuchtserie mit id {serie_id} nicht gefunden.")

    # ------------------------------------------------------------------
    # Auswahllisten für das Modul „Zucht“
    # ------------------------------------------------------------------
    def zuechter_kuerzel(self) -> list[str]:
        # Aus der Datenbank: Tabelle zuechter, Spalte kuerzel.
        return list(self._zuechter)

    def paarungsarten(self) -> list[str]:
        # Aus der Datenbank: Tabelle paarung, Spalte art (ohne Füll-Leerzeichen).
        return list(self._paarungsarten)

    def rassen(self) -> list[str]:
        # Keine eigene Tabelle: vorhandene Werte aus koenigin und zuchtserie.
        return sorted({k.rasse for k in self._koenigin_datensaetze if k.rasse}
                      | {z.rasse for z in self._zuchtserien if z.rasse})

    def zeichnungen(self) -> list[str]:
        # Keine eigene Tabelle: vorhandene Farben aus koenigin.zeichnung.
        return sorted({k.zeichnung for k in self._koenigin_datensaetze if k.zeichnung})

    def koenigin_status(self) -> list[str]:
        vorhandene = {k.status for k in self._koenigin_datensaetze if k.status}
        return KOENIGIN_STATUS + sorted(vorhandene - set(KOENIGIN_STATUS))

    # ------------------------------------------------------------------
    # Modul „Gewichte“
    def gewicht_namen(self) -> list[str]:
        return sorted({g.volk for g in self._gewichte if g.volk})

    def jahre(self, tabelle: str) -> list[int]:
        liste = {"gewichte": self._gewichte, "ernte": self._ernten,
                 "schleuderung": self._schleuderungen, "abfuellung": self._abfuellungen}[tabelle]
        return sorted({d.datum.year for d in liste if d.datum}, reverse=True)

    def gewicht_position(self, messung: Gewicht, volk: str | None, jahr: int | None) -> int:
        return sum(1 for g in self._gewichte if (not volk or g.volk == volk)
                   and g.datum and (not jahr or g.datum.year == jahr)
                   and (g.datum, g.id) > (messung.datum, messung.id))

    def gewichte_liste(self, volk: str | None = None, jahr: int | None = None,
                       start: int = 0, limit: int = 100) -> list[Gewicht]:
        passend = [g for g in self._gewichte if (not volk or g.volk == volk)
                   and (jahr is None or g.datum and g.datum.year == jahr)]
        return [copy.copy(g) for g in self._neueste_zuerst(passend)[start:start + limit]]

    def gewicht_laden(self, gewicht_id: int) -> Gewicht:
        return copy.copy(self._finden(self._gewichte, gewicht_id, "Gewicht"))

    def gewicht_anlegen(self, werte: dict) -> int:
        self._gewicht_pruefen(werte, neu=True)
        neu = max((g.id for g in self._gewichte), default=0) + 1
        self._gewichte.append(Gewicht(neu, **{f: werte.get(f) for f in GEWICHT_FELDER}))
        return neu

    def gewicht_aendern(self, gewicht_id: int, werte: dict) -> None:
        self._gewicht_pruefen(werte, neu=False)
        messung = self._finden(self._gewichte, gewicht_id, "Gewicht")
        for feld in GEWICHT_FELDER:
            if feld in werte:
                setattr(messung, feld, werte[feld])

    # Modul „Ernte, Schleudern & Abfüllen“
    # ------------------------------------------------------------------
    @staticmethod
    def _neueste_zuerst(liste: list) -> list:
        # Neueste zuerst; bei gleichem Datum gilt die höhere id als neuer.
        return sorted(liste, key=lambda d: (d.datum is not None, d.datum or date.min,
                                            d.id or 0), reverse=True)

    def ernten_liste(self, jahr: int | None = None) -> list[Ernte]:
        return self._neueste_zuerst([copy.copy(e) for e in self._ernten if im_jahr(e.datum, jahr)])

    def ernte_laden(self, ernte_id: int) -> Ernte:
        return copy.copy(self._finden(self._ernten, ernte_id, "Ernte"))

    def ernte_anlegen(self, werte: dict) -> int:
        """Neue Ernte; die id kommt aus der Sequenz (ernte_seq)."""
        self._datum_pruefen(werte, neu=True)
        self._ernte_id += 1
        ernte = Ernte(id=self._ernte_id, **{f: werte.get(f) for f in ERNTE_FELDER})
        self._ernten.append(ernte)
        return ernte.id

    def ernte_aendern(self, ernte_id: int, werte: dict) -> None:
        self._datum_pruefen(werte, neu=False)
        ernte = self._finden(self._ernten, ernte_id, "Ernte")
        for name in ERNTE_FELDER:
            if name in werte:
                setattr(ernte, name, werte[name])

    def schleuderungen_liste(self, jahr: int | None = None) -> list[Schleuderung]:
        return self._neueste_zuerst([copy.copy(s) for s in self._schleuderungen
                                     if im_jahr(s.datum, jahr)])

    def schleuderung_laden(self, schleuderung_id: int) -> Schleuderung:
        return copy.copy(self._finden(self._schleuderungen, schleuderung_id, "Schleuderung"))

    def schleuderung_anlegen(self, werte: dict) -> int:
        self._datum_pruefen(werte, neu=True)
        self._schleuderung_seq += 1
        self._schleuderungen.append(Schleuderung(
            id=self._schleuderung_seq, **{f: werte.get(f) for f in SCHLEUDERUNG_FELDER}))
        return self._schleuderung_seq

    def schleuderung_aendern(self, schleuderung_id: int, werte: dict) -> None:
        self._datum_pruefen(werte, neu=False)
        schleuderung = self._finden(self._schleuderungen, schleuderung_id, "Schleuderung")
        for name in SCHLEUDERUNG_FELDER:
            if name in werte:
                setattr(schleuderung, name, werte[name])

    def abfuellungen_liste(self, jahr: int | None = None) -> list[Abfuellung]:
        return self._neueste_zuerst([copy.copy(a) for a in self._abfuellungen
                                     if im_jahr(a.datum, jahr)])

    def abfuellung_laden(self, abfuellung_id: int) -> Abfuellung:
        return copy.copy(self._finden(self._abfuellungen, abfuellung_id, "Abfüllung"))

    def abfuellung_anlegen(self, werte: dict) -> int:
        """Neue Abfüllung; die id kommt aus der Sequenz (abfuellung_seq)."""
        self._datum_pruefen(werte, neu=True)
        self._abfuellung_seq += 1
        abfuellung = Abfuellung(id=self._abfuellung_seq,
                                **{f: werte.get(f) for f in ABFUELLUNG_FELDER})
        self._abfuellungen.append(abfuellung)
        return abfuellung.id

    def abfuellung_aendern(self, abfuellung_id: int, werte: dict) -> None:
        self._datum_pruefen(werte, neu=False)
        abfuellung = self._finden(self._abfuellungen, abfuellung_id, "Abfüllung")
        for name in ABFUELLUNG_FELDER:
            if name in werte:
                setattr(abfuellung, name, werte[name])

    @staticmethod
    def _finden(liste: list, datensatz_id: int, name: str):
        for d in liste:
            if d.id == datensatz_id:
                return d
        raise SpeicherFehler(f"{name} mit id {datensatz_id} nicht gefunden.")

    # Auswahllisten: Die Tabelle honigsorte ist in „biene“ leer und die
    # Tabellen benennen die Sorten verschieden („Früh“ / „Frühtracht“). Deshalb
    # Tabelle honigsorte plus die vorhandenen Werte, getrennt je Tabelle.
    def ernte_honigsorten(self) -> list[str]:
        return sorted(set(self._honigsorten)
                      | {e.honigsorte for e in self._ernten if e.honigsorte})

    def schleuderung_honigsorten(self) -> list[str]:
        return sorted(set(self._honigsorten)
                      | {s.honigsorte for s in self._schleuderungen if s.honigsorte})

    def schleuderung_staende(self) -> list[str]:
        # Gemeinsame Schleuderungen enthalten auch Kombinationen wie „HG & WA“.
        return sorted(set(self.staende()) | {s.stand for s in self._schleuderungen if s.stand})

    def abfuellung_honigsorten(self) -> list[str]:
        return sorted(set(self._honigsorten)
                      | {a.honigsorte for a in self._abfuellungen if a.honigsorte})

    def ernte_einheiten(self) -> list[str]:
        # Tabelle mengeneinheit plus vorhandene Werte aus ernte.einheit.
        return sorted(set(self._mengeneinheiten)
                      | {e.einheit for e in self._ernten if e.einheit})

    def honigbehaelter(self) -> list[str]:
        # Tabelle behaelter plus vorhandene Werte (z. B. „Glas 250 g“ fehlt dort).
        return sorted(set(self._behaelter)
                      | {a.honigbehaelter for a in self._abfuellungen if a.honigbehaelter})
