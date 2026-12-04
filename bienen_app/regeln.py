"""Fachliche Regeln – unabhängig von Oberfläche und Datenquelle.

Hier liegt alles, was "fachlich" entschieden wird: Welche Völker aktiv sind,
welche Einträge zu welcher Belegung gehören und welche Bewertung als
"zuletzt vorhanden" gilt. Die Funktionen arbeiten nur mit Listen von
Objekten und lassen sich daher ohne Datenbank testen.
"""

from __future__ import annotations

from datetime import date

from .modelle import DURCHSICHT, Bewertung, Eintrag, Volk

BEWERTUNG_MIN = 1
BEWERTUNG_MAX = 5


def ist_aktiv(volk: Volk) -> bool:
    """Ein Volk ist aktiv, solange kein Auflösungsdatum eingetragen ist."""
    return volk.aufgeloest is None


def gehoert_zur_belegung(eintrag: Eintrag, volk: Volk) -> bool:
    """Prüft, ob ein Eintrag zu genau dieser Belegung des Platzes gehört.

    Volkszuordnung: Ein Volksname bezeichnet einen physischen Platz, der
    nacheinander von verschiedenen Völkern belegt werden kann. Der Name
    allein reicht deshalb nicht – erst Name + Zeitraum trennen die
    Belegungen.

    Gewählte Datumsgrenzen (vorläufige, umkehrbare Entscheidung, siehe
    FORTSCHRITT.md): beide Grenzen gehören dazu, also
    ``erstellt <= datum <= aufgeloest``. Das ist unkritisch, weil laut
    Vorgabe kein Wechsel am selben Tag vorkommt.

    Fehlende Angaben werden NICHT geraten:
    - Eintrag ohne Datum      -> keiner Belegung zugeordnet.
    - Volk ohne Erstellungsdatum -> keine Einträge zugeordnet, weil sonst
      Einträge früherer Belegungen desselben Namens einfließen könnten.
    """
    if eintrag.wert("volk") != volk.volk or volk.volk is None:
        return False
    datum = eintrag.wert("datum")
    if datum is None or volk.erstellt is None:
        return False
    if datum < volk.erstellt:
        return False
    if volk.aufgeloest is not None and datum > volk.aufgeloest:
        return False
    return True


def eintraege_der_belegung(eintraege: list[Eintrag], volk: Volk) -> list[Eintrag]:
    """Einträge der Belegung, neueste zuerst.

    Bei gleichem Datum gilt der Datensatz mit der höheren id als neuer
    (vom Nutzer festgelegt: "der letzte Eintrag nach id"). Die id stammt
    aus der gemeinsamen Sequenz durchsicht_seq und steigt mit der
    Erfassungsreihenfolge; eine Uhrzeit gibt es nicht. Die id selbst wird in
    der Oberfläche nicht angezeigt.
    """
    passende = [e for e in eintraege if gehoert_zur_belegung(e, volk)]
    passende.sort(key=lambda e: (e.wert("datum"), e.id or 0), reverse=True)
    return passende


def letzte_bewertung(
    eintraege: list[Eintrag], volk: Volk, feld: str
) -> Bewertung | None:
    """Neuester nicht leerer Wert eines Bewertungsfeldes für die Belegung.

    Bewertungsübernahme: Sanftmut und Volksstärke werden unabhängig
    voneinander gesucht. Wurde bei der letzten Durchsicht nur die
    Volksstärke bewertet, stammt die Sanftmut aus einem älteren Eintrag –
    deshalb bekommt jeder Wert sein eigenes Quelldatum.

    Tabellenvererbung: Alle drei Eintragsarten zählen als Quelle, weil
    Behandlungen und Fütterungen die Bewertungsfelder von ``durchsicht``
    erben und dort ebenfalls ausgefüllt sein können.
    """
    for eintrag in eintraege_der_belegung(eintraege, volk):
        wert = eintrag.wert(feld)
        if wert is not None:
            return Bewertung(wert=wert, datum=eintrag.wert("datum"), art=eintrag.art)
    return None


def letzte_regulaere_durchsicht(eintraege: list[Eintrag], volk: Volk) -> date | None:
    """Datum der letzten regulären Durchsicht (ohne Behandlung/Fütterung).

    Tabellenvererbung: In PostgreSQL bräuchte man hier ``FROM ONLY
    durchsicht``, weil eine normale Abfrage auch die Kindtabellen liefert.
    """
    for eintrag in eintraege_der_belegung(eintraege, volk):
        if eintrag.art == DURCHSICHT:
            return eintrag.wert("datum")
    return None


def bewertung_pruefen(wert: int | None) -> str | None:
    """Fehlermeldung, falls eine Bewertung außerhalb der Skala liegt.

    Leer (None) ist erlaubt und bedeutet "nicht bewertet" – nicht 0.
    """
    if wert is None:
        return None
    if not BEWERTUNG_MIN <= wert <= BEWERTUNG_MAX:
        return f"Bewertungen müssen zwischen {BEWERTUNG_MIN} und {BEWERTUNG_MAX} liegen."
    return None
