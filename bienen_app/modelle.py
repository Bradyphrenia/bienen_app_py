"""Datenobjekte der Anwendung.

Die Feldnamen entsprechen bewusst exakt den Spaltennamen der Datenbank,
damit eine spätere PostgreSQL-Anbindung ohne Übersetzungstabelle auskommt.
Jedes Feld außer ``id`` darf ``None`` sein – genau wie in der Datenbank.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime

# Die drei Eintragsarten. Der Wert ist zugleich der Tabellenname.
DURCHSICHT = "durchsicht"
BEHANDLUNG = "behandlung"
FUETTERUNG = "fuetterung"

ART_ANZEIGE = {
    DURCHSICHT: "Durchsicht",
    BEHANDLUNG: "Behandlung",
    FUETTERUNG: "Fütterung",
}

# Gemeinsame Felder aller drei Eintragsarten (in der Datenbank von
# ``durchsicht`` an ``behandlung`` und ``fuetterung`` vererbt).
GEMEINSAME_FELDER = [
    "datum",
    "volk",
    "koenigin",  # bedeutet "Königin gesehen", nicht "Königin zugeordnet"
    "stifte",
    "offene",
    "verdeckelte",
    "weiselzelle",
    "spielnaepfe",
    "sanftmut",
    "volksstaerke",
    "anz_brutwaben",
    "memo",
]

ZUSATZFELDER = {
    DURCHSICHT: [],
    BEHANDLUNG: [
        "krankheit",
        "behandlung",
        "anwendungsform",
        "menge",
        "mengeneinheit",
        "konzentration",
        "wartezeit",
        "zulassungsnummer",
        "meldepflicht",
    ],
    FUETTERUNG: ["futter", "menge", "mengeneinheit", "winterfutter"],
}


def felder_der_art(art: str) -> list[str]:
    """Alle Felder (ohne id), die eine Eintragsart in ihrer Tabelle hat."""
    return GEMEINSAME_FELDER + ZUSATZFELDER[art]


@dataclass
class Volk:
    """Eine Belegung eines physischen Platzes (Tabelle ``volk``)."""

    id: int | None = None
    volk: str | None = None  # Volksname = fester physischer Platz
    nummer: int | None = None
    koenigin: str | None = None  # zugeordnete Königin (Text)
    erstellt: date | None = None
    aufgeloest: date | None = None
    typ: str | None = None  # Beutentyp
    raehmchenmass: str | None = None
    stand: str | None = None  # Bienenstand, nicht mit dem Volksnamen verwechseln


VOLK_FELDER = [
    "volk",
    "nummer",
    "koenigin",
    "erstellt",
    "aufgeloest",
    "typ",
    "raehmchenmass",
    "stand",
]


@dataclass
class Eintrag:
    """Eine Durchsicht, Behandlung oder Fütterung.

    ``art`` merkt sich die tatsächliche Herkunftstabelle. Nur zusammen mit
    ``id`` ist ein Datensatz eindeutig, weil alle drei Tabellen dieselbe
    Sequenz nutzen, aber in eigenen Tabellen liegen.
    """

    art: str
    id: int | None = None
    werte: dict = field(default_factory=dict)

    def wert(self, name: str):
        return self.werte.get(name)


@dataclass
class Bewertung:
    """Ein einzelner Bewertungswert mit seinem eigenen Quelldatum."""

    wert: int
    datum: date
    art: str  # aus welcher Eintragsart der Wert stammt


# ----------------------------------------------------------------------
# Modul „Zucht“: Tabellen ``koenigin`` und ``zuchtserie``
# ----------------------------------------------------------------------

@dataclass
class Koenigin:
    """Eine Königin (Tabelle ``koenigin``).

    Der Name (``koenigin``) ist zugleich der Wert, der in ``volk.koenigin``
    steht („Zugeordnete Königin“). Deshalb ist er nach Anlage nicht änderbar.
    """

    id: int | None = None
    koenigin: str | None = None  # Name der Königin
    generation: int | None = None
    art_paarung: str | None = None  # Auswahl aus Tabelle paarung
    rasse: str | None = None
    stamm: str | None = None
    linie: str | None = None
    jahr: str | None = None  # varchar(4) in der Datenbank
    volk: str | None = None  # Volk, in dem die Königin sitzt bzw. saß
    schlupftag: date | None = None
    eiablage: date | None = None
    zeichnung: str | None = None  # Farbe der Markierung
    nummer: int | None = None  # Plättchennummer
    bemerkungen: str | None = None
    zuechter: str | None = None  # Kürzel aus Tabelle zuechter
    belegstelle: str | None = None
    status: str | None = None  # „aktiv“ / „inaktiv“


KOENIGIN_FELDER = [
    "koenigin", "generation", "art_paarung", "rasse", "stamm", "linie", "jahr",
    "volk", "schlupftag", "eiablage", "zeichnung", "nummer", "bemerkungen",
    "zuechter", "belegstelle", "status",
]


@dataclass
class Zuchtserie:
    """Eine Zuchtserie (Tabelle ``zuchtserie``).

    ``verschulen`` und ``schlupf`` berechnet die Datenbank selbst (Trigger
    ``trg_setze_zucht_daten``) aus Datum und Rasse – bei JEDEM Speichern.
    """

    id: int | None = None
    zuchtserie: str | None = None  # Bezeichnung, z. B. „16“
    zuechter: str | None = None
    zuchtstoff: str | None = None  # Herkunft der Larven (Volk oder Zuchtstoff)
    pflegevolk: str | None = None
    rasse: str | None = None
    datum: date | None = None  # Tag des Umlarvens/Ansetzens
    angesetzt: int | None = None
    gepflegt: int | None = None
    geschluepft: int | None = None
    schlupf: date | None = None  # von der Datenbank berechnet
    memo: str | None = None
    verschulen: date | None = None  # von der Datenbank berechnet


# Felder, die die App schreibt. ``schlupf`` und ``verschulen`` fehlen bewusst:
# Die Datenbank überschreibt sie beim Speichern ohnehin.
ZUCHTSERIE_FELDER = [
    "zuchtserie", "zuechter", "zuchtstoff", "pflegevolk", "rasse", "datum",
    "angesetzt", "gepflegt", "geschluepft", "memo",
]
ZUCHTSERIE_BERECHNET = ["verschulen", "schlupf"]


@dataclass
class Zuchtplan:
    """Termine einer Zuchtserie ab dem Umlarven (siehe ``regeln.zuchtplan``).

    Nur ``kaefigen`` (= Spalte ``verschulen``) und ``schlupf`` haben eine
    eigene Spalte; das Umsetzen der Zellen steht nur in der Notiz.
    """

    umlarven: date
    kaefigen: date  # Zellen käfigen / verschulen
    umsetzen: date  # Zellen dürfen ab diesem Tag umgesetzt werden
    schlupf: date  # Königinnen schlüpfen


# ----------------------------------------------------------------------
@dataclass
class Gewicht:
    id: int
    datum: datetime | None
    volk: str | None
    gewicht: float | None
    einheit: str | None


GEWICHT_FELDER = ["datum", "volk", "gewicht", "einheit"]


# Modul „Ernte, Schleudern & Abfüllen“
# ----------------------------------------------------------------------
# Viele Textspalten dieser Tabellen sind char(n) und werden von PostgreSQL
# mit Leerzeichen aufgefüllt. Die App liest sie ohne diese Leerzeichen
# (rtrim); beim Speichern füllt PostgreSQL wieder auf – der gespeicherte
# Wert bleibt also derselbe.

@dataclass
class Ernte:
    """Eine Honigernte je Volk (Tabelle ``ernte``)."""

    id: int | None = None
    datum: date | None = None
    volk: str | None = None  # char(30)
    honigsorte: str | None = None  # char(30), z. B. „Früh“, „Sommer“
    menge: int | None = None
    einheit: str | None = None  # char(20), z. B. „kg“


ERNTE_FELDER = ["datum", "volk", "honigsorte", "menge", "einheit"]


@dataclass
class Schleuderung:
    """Eine Schleuderung, ggf. aus mehreren Ständen zusammen."""

    id: int | None = None
    datum: date | None = None
    stand: str | None = None
    honigsorte: str | None = None
    charge: str | None = None
    menge: int | None = None
    wassergehalt: float | None = None
    memo: str | None = None


SCHLEUDERUNG_FELDER = ["datum", "stand", "honigsorte", "charge", "menge",
                       "wassergehalt", "memo"]


@dataclass
class Abfuellung:
    """Eine Abfüllung (Tabelle ``abfuellung``)."""

    id: int | None = None
    datum: date | None = None
    charge: str | None = None  # char(10), z. B. „III“
    honigsorte: str | None = None  # char(30), z. B. „Frühtracht“
    honigbehaelter: str | None = None  # char(30), z. B. „Glas 500 g“
    anzahl: int | None = None
    wassergehalt: float | None = None  # in Prozent (Annahme, siehe FORTSCHRITT.md)


ABFUELLUNG_FELDER = ["datum", "charge", "honigsorte", "honigbehaelter", "anzahl",
                     "wassergehalt"]
