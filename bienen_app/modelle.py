"""Datenobjekte der Anwendung.

Die Feldnamen entsprechen bewusst exakt den Spaltennamen der Datenbank,
damit eine spätere PostgreSQL-Anbindung ohne Übersetzungstabelle auskommt.
Jedes Feld außer ``id`` darf ``None`` sein – genau wie in der Datenbank.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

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
