"""Fachliche Regeln – unabhängig von Oberfläche und Datenquelle.

Hier liegt alles, was "fachlich" entschieden wird: Welche Völker aktiv sind,
welche Einträge zu welcher Belegung gehören und welche Bewertung als
"zuletzt vorhanden" gilt. Die Funktionen arbeiten nur mit Listen von
Objekten und lassen sich daher ohne Datenbank testen.
"""

from __future__ import annotations

import re
from datetime import date, timedelta

from .modelle import DURCHSICHT, Bewertung, Eintrag, Volk, Zuchtplan

BEWERTUNG_MIN = 1
BEWERTUNG_MAX = 5


def ist_aktiv(volk: Volk) -> bool:
    """Ein Volk ist aktiv, solange kein Auflösungsdatum eingetragen ist."""
    return volk.aufgeloest is None


def eintragsdatum_pruefen(datum: date | None, volk: Volk) -> str | None:
    """Für Anzeige und Eingabe gelten dieselben Grenzen der gewählten Belegung."""
    if not volk.volk or not volk.volk.strip():
        return "Der Volksname fehlt. Bitte den Namen zuerst in Navicat ergänzen."
    if volk.erstellt is None:
        return (f"Für „{volk.volk}“ fehlt das Erstellungsdatum. "
                "Bitte zuerst unter „Volk bearbeiten“ ergänzen.")
    if datum is None:
        return "Bitte ein Datum angeben."
    if datum < volk.erstellt:
        return (f"Das Datum liegt vor dem Erstellungsdatum von „{volk.volk}“ "
                f"({volk.erstellt:%d.%m.%Y}). Bitte das Datum korrigieren.")
    if volk.aufgeloest is not None and datum > volk.aufgeloest:
        return (f"Das Datum liegt nach dem Auflösungsdatum von „{volk.volk}“ "
                f"({volk.aufgeloest:%d.%m.%Y}). Bitte das Datum korrigieren.")
    return None


def gehoert_zur_belegung(eintrag: Eintrag, volk: Volk) -> bool:
    """Prüft, ob ein Eintrag zu genau dieser Belegung des Platzes gehört.

    Volkszuordnung: Ein Volksname bezeichnet einen physischen Platz, der
    nacheinander von verschiedenen Völkern belegt werden kann. Der Name
    allein reicht deshalb nicht – erst Name + Zeitraum trennen die
    Belegungen.

    Datumsgrenzen (vom Nutzer bestätigt, 12. Dezember 2026): Einträge am
    Erstellungs- und am Auflösungstag gehören noch zum Volk, also
    ``erstellt <= datum <= aufgeloest``. Das ist unkritisch, weil laut
    Vorgabe kein Wechsel am selben Tag vorkommt.

    Fehlende Angaben werden NICHT geraten:
    - Eintrag ohne Datum      -> keiner Belegung zugeordnet.
    - Volk ohne Erstellungsdatum -> keine Einträge zugeordnet, weil sonst
      Einträge früherer Belegungen desselben Namens einfließen könnten.
    """
    return (eintrag.wert("volk") == volk.volk
            and eintragsdatum_pruefen(eintrag.wert("datum"), volk) is None)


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


def serienvorschlag(text: str, vorhanden: list[str]) -> str:
    """Nächste Nummer je Bezeichnung; leerer Text liefert den Zahlen-Platzhalter."""
    text = text.strip()
    if re.search(r"\s(?:19|20)[0-9]{2}$", text):
        # Die Jahreszahl gehört zum Namen, z. B. „Buckfast 2026-01“.
        anfang = text + "-"
    elif text and text[-1].isdecimal():
        return text  # bewusst eingegebene Nummer
    elif text and not text.endswith("-"):
        anfang = text + " "
    else:
        anfang = text

    muster = re.compile(re.escape(anfang) + r"(\d+)", re.IGNORECASE)
    hoechste = 0
    for name in vorhanden:
        treffer = muster.fullmatch(name.strip())
        # \d erfasst Dezimalziffern, anders als isdigit() aber kein „²“.
        if treffer:
            hoechste = max(hoechste, int(treffer.group(1)))
    return f"{anfang}{hoechste + 1:02d}"


def zuchtdatum_pruefen(datum: date | None) -> str | None:
    """Die Jahresgrenzen gelten für das Umlarven, nicht für den späteren Schlupf."""
    if datum is not None and not 1900 <= datum.year <= 2100:
        return "Bitte ein Umlarvdatum zwischen dem 01.01.1900 und dem 31.12.2100 angeben."
    return None


def zuchtplan(datum: date | None, rasse: str | None) -> Zuchtplan | None:
    """Termine nach dem Umlarven, abhängig von der Rasse.

    Vom Nutzer vorgegeben (12. Dezember 2026, nach seinem eigenen Programm
    „queen“): Ab dem Umlarven bei Buckfast
    - Käfigen (Verschulen)      + 5 Tage,
    - Zellen umsetzen ab        + 10 Tage,
    - Schlupf der Königinnen    + 11 Tage.
    Bei Carnica liegen Umsetzen und Schlupf je 1 Tag später (+ 11 / + 12).

    Andere Rassen (auch Schreibfehler wie „Buckafst“) werden wie Carnica
    behandelt – genau wie im Datenbank-Trigger (siehe ``zuchttermine``).
    Ohne Datum oder Rasse gibt es keinen Plan.
    """
    meldung = zuchtdatum_pruefen(datum)
    if meldung:
        raise ValueError(meldung)
    if datum is None or rasse is None:
        return None
    verzug = 0 if rasse.strip().lower() == "buckfast" else 1
    return Zuchtplan(
        umlarven=datum,
        kaefigen=datum + timedelta(days=5),
        umsetzen=datum + timedelta(days=10 + verzug),
        schlupf=datum + timedelta(days=11 + verzug),
    )


def zuchttermine(datum: date | None, rasse: str | None) -> tuple[date | None, date | None]:
    """Verschulen und Schlupf einer Zuchtserie: (verschulen, schlupf).

    Entspricht der Datenbankfunktion ``setze_zuchttermine()`` (Trigger
    ``trg_setze_zucht_daten`` auf ``zuchtserie``, gelesen am 12. Dezember 2026):
    Verschulen = Datum + 5 Tage; Schlupf = Datum + 11 Tage bei Buckfast,
    sonst + 12 Tage – also dieselben Tage wie ``zuchtplan``.

    Maßgeblich für die gespeicherten Werte ist immer die Datenbank. Diese
    Kopie wird nur für die Arbeitskopie (``--nur-lesen``, Beispieldaten) und
    für den Hinweis in der Maske gebraucht. Ändert sich die Funktion in der
    Datenbank, hier anpassen.
    """
    plan = zuchtplan(datum, rasse)
    if plan is None:
        return None, None
    return plan.kaefigen, plan.schlupf


def bewertung_pruefen(wert: int | None) -> str | None:
    """Fehlermeldung, falls eine Bewertung außerhalb der Skala liegt.

    Leer (None) ist erlaubt und bedeutet "nicht bewertet" – nicht 0.
    """
    if wert is None:
        return None
    if not BEWERTUNG_MIN <= wert <= BEWERTUNG_MAX:
        return f"Bewertungen müssen zwischen {BEWERTUNG_MIN} und {BEWERTUNG_MAX} liegen."
    return None
