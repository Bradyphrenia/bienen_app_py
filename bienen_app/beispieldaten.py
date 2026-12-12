"""Lokale Beispieldaten für die erste Version.

Keine Verbindung zur Datenbank ``biene``. Die Daten sind erfunden, decken
aber gezielt die schwierigen Fälle ab:
- "Volk 03" wurde schon einmal belegt (aufgelöst 2025); dessen Bewertungen
  dürfen beim heutigen "Volk 03" nicht erscheinen.
- "Volk 01" hat Sanftmut und Volksstärke aus verschiedenen Einträgen,
  teils aus einer Behandlung.
- "Apidea 01" hat noch keine Bewertung.
- "Schaubeute" hat kein Erstellungsdatum.
"""

from __future__ import annotations

from datetime import date, datetime

from .modelle import (BEHANDLUNG, DURCHSICHT, FUETTERUNG, Abfuellung, Eintrag, Ernte,
                      Gewicht, Koenigin, Schleuderung, Volk, Zuchtserie, felder_der_art)


def _volk(id_, name, nummer, stand, erstellt, aufgeloest=None, koenigin=None,
          typ="Zander", raehmchenmass="Zander") -> Volk:
    return Volk(id=id_, volk=name, nummer=nummer, koenigin=koenigin,
                erstellt=erstellt, aufgeloest=aufgeloest, typ=typ,
                raehmchenmass=raehmchenmass, stand=stand)


def beispiel_voelker() -> list[Volk]:
    return [
        _volk(1, "Volk 01", 1, "HG", date(2024, 5, 2), koenigin="K-2024-01"),
        _volk(2, "Volk 02", 2, "HG", date(2024, 5, 2), koenigin="K-2024-02"),
        # Frühere Belegung desselben Platzes "Volk 03" – inaktiv.
        _volk(3, "Volk 03", 3, "HG", date(2023, 4, 10), aufgeloest=date(2025, 3, 15),
              koenigin="K-2022-07"),
        _volk(4, "Volk 03", 3, "HG", date(2025, 5, 20), koenigin="K-2025-03"),
        _volk(5, "Volk 04", 4, "HG", date(2025, 6, 1), koenigin="K-2025-04",
              typ="Dadant", raehmchenmass="Dadant US"),
        _volk(6, "Volk 07", 7, "WA", date(2024, 4, 18), koenigin="K-2024-05"),
        _volk(7, "Volk 08", 8, "WA", date(2025, 7, 3), koenigin="K-2025-06"),
        _volk(8, "Apidea 01", None, "WA", date(2026, 6, 12), typ="Apidea",
              raehmchenmass="Apidea"),
        _volk(9, "Schaubeute", None, "WA", None, typ="Schaubeute",
              raehmchenmass="Zander"),
    ]


def _eintrag(art: str, id_: int, datum: date, volk: str, **werte) -> Eintrag:
    # Alle Felder der Tabelle zunächst leer (NULL), dann gezielt füllen.
    alle = {name: None for name in felder_der_art(art)}
    alle.update(werte)
    alle["datum"] = datum
    alle["volk"] = volk
    return Eintrag(art=art, id=id_, werte=alle)


def beispiel_eintraege() -> list[Eintrag]:
    return [
        # --- frühere Belegung "Volk 03" (darf nicht einfließen) ---
        _eintrag(DURCHSICHT, 101, date(2024, 7, 1), "Volk 03",
                 sanftmut=1, volksstaerke=1, koenigin=True, memo="sehr stechlustig"),
        _eintrag(DURCHSICHT, 102, date(2025, 3, 1), "Volk 03", volksstaerke=1,
                 memo="kaum noch Bienen"),
        # --- Volk 01 ---
        _eintrag(DURCHSICHT, 110, date(2026, 8, 10), "Volk 01", sanftmut=4,
                 volksstaerke=5, koenigin=True, stifte=True, offene=True,
                 verdeckelte=True, anz_brutwaben=7),
        _eintrag(DURCHSICHT, 111, date(2026, 9, 2), "Volk 01", volksstaerke=3,
                 stifte=True, weiselzelle=False),
        _eintrag(FUETTERUNG, 112, date(2026, 9, 20), "Volk 01", futter="Zuckersirup 3:2",
                 menge=10, mengeneinheit="kg", winterfutter=True),
        _eintrag(BEHANDLUNG, 113, date(2026, 10, 5), "Volk 01", sanftmut=5,
                 krankheit="Varroose", behandlung="Oxalsäure", anwendungsform="Träufeln",
                 menge=50, mengeneinheit="ml", konzentration=3.5),
        # --- Volk 02 ---
        _eintrag(DURCHSICHT, 120, date(2026, 9, 3), "Volk 02", sanftmut=3,
                 volksstaerke=4, koenigin=False, stifte=True),
        _eintrag(BEHANDLUNG, 121, date(2026, 8, 1), "Volk 02", krankheit="Varroose",
                 behandlung="Ameisensäure 60 %", anwendungsform="Verdunster",
                 menge=200, mengeneinheit="ml"),
        # --- heutiges Volk 03 ---
        _eintrag(DURCHSICHT, 130, date(2025, 6, 15), "Volk 03", sanftmut=4,
                 volksstaerke=2),
        _eintrag(DURCHSICHT, 131, date(2026, 8, 28), "Volk 03", volksstaerke=4,
                 spielnaepfe=True),
        _eintrag(FUETTERUNG, 132, date(2026, 9, 1), "Volk 03", futter="Futterteig",
                 menge=2, mengeneinheit="kg"),
        # --- Volk 04 ---
        _eintrag(DURCHSICHT, 140, date(2026, 9, 10), "Volk 04", sanftmut=2,
                 volksstaerke=3),
        # --- Volk 07 / 08 ---
        _eintrag(DURCHSICHT, 150, date(2026, 8, 22), "Volk 07", sanftmut=5,
                 volksstaerke=4),
        _eintrag(FUETTERUNG, 151, date(2026, 9, 12), "Volk 07",
                 futter="Zuckersirup 3:2", menge=12, mengeneinheit="kg",
                 winterfutter=True, volksstaerke=5),
        _eintrag(DURCHSICHT, 160, date(2026, 9, 5), "Volk 08", sanftmut=3),
        # --- Schaubeute (ohne Erstellungsdatum -> keine Zuordnung) ---
        _eintrag(DURCHSICHT, 170, date(2026, 7, 7), "Schaubeute", sanftmut=4,
                 volksstaerke=3),
    ]


def beispiel_koeniginnen() -> list[str]:
    # Wie in "biene": Auswahl "Zugeordnete Königin" = Spalte koenigin.koenigin.
    return ["K-2022-07", "K-2024-01", "K-2024-02", "K-2024-05", "K-2025-03",
            "K-2025-04", "K-2025-06", "K-2026-01", "K-2026-02"]


def beispiel_koenigin_datensaetze() -> list[Koenigin]:
    """Erfundene Königinnen; Sonderfälle: eine inaktive, eine fast ohne Angaben."""
    def _k(id_, name, jahr, volk, status="aktiv", **werte) -> Koenigin:
        return Koenigin(id=id_, koenigin=name, jahr=jahr, volk=volk, status=status,
                        **werte)

    return [
        _k(1, "K-2022-07", "2022", "Volk 03", status="inaktiv", rasse="Carnica",
           zeichnung="grün", art_paarung="Stand", generation=1),
        _k(2, "K-2024-01", "2024", "Volk 01", rasse="Buckfast", zeichnung="gelb",
           art_paarung="Belegstelle", belegstelle="Inselbelegstelle", generation=1,
           zuechter="ABC", nummer=12, schlupftag=date(2024, 6, 2)),
        _k(3, "K-2024-02", "2024", "Volk 02", rasse="Buckfast", zeichnung="gelb",
           art_paarung="Stand", generation=1, zuechter="ABC"),
        _k(4, "K-2025-03", "2025", "Volk 03", rasse="Carnica", zeichnung="rot",
           art_paarung="Stand", generation=2, zuechter="ABC"),
        _k(5, "K-2026-01", "2026", None),  # gerade geschlüpft, kaum Angaben
    ]


def beispiel_zuchtserien() -> list[Zuchtserie]:
    """Erfundene Zuchtserien.

    Serie "01" ist ein Altdatensatz, dessen Schlupf nicht der heutigen
    Berechnung entspricht (wie in "biene" vor Einführung des Triggers).
    """
    return [
        Zuchtserie(id=1, zuchtserie="01", zuechter="ABC", zuchtstoff="Volk 01",
                   pflegevolk="Volk 07", rasse="Buckfast", datum=date(2025, 6, 10),
                   angesetzt=8, gepflegt=6, geschluepft=5,
                   schlupf=date(2025, 6, 22), verschulen=None),
        Zuchtserie(id=2, zuchtserie="02", zuechter="ABC", zuchtstoff="Volk 02",
                   pflegevolk="Volk 07", rasse="Carnica", datum=date(2026, 5, 11),
                   angesetzt=7, gepflegt=4, geschluepft=None,
                   verschulen=date(2026, 5, 16), schlupf=date(2026, 5, 23),
                   memo="Käfigen am 16.5."),
    ]


def beispiel_zuechter() -> list[str]:
    return ["ABC", "XYZ"]


def beispiel_paarungsarten() -> list[str]:
    return ["Belegstelle", "Stand"]


def beispiel_mengeneinheiten() -> list[str]:
    # Wie in "biene": Spalte mengeneinheit.mengeneinheit.
    return ["g", "kg", "l", "ml", "Stück"]


def beispiel_zusaetzliche_volksnamen() -> list[str]:
    """Über Navicat vorgegebene, derzeit freie Volksnamen (Platzbezeichnungen)."""
    return ["Volk 05", "Volk 06", "Volk 09", "Volk 10", "Volk 11", "Apidea 02"]


def beispiel_gewichte() -> list[Gewicht]:
    return [
        Gewicht(1, datetime(2026, 6, 1, 8, 15), "Volk 01", 32.5, "kg"),
        Gewicht(2, datetime(2026, 6, 1, 8, 20), "Volk 02", 30, "kg"),
        Gewicht(3, datetime(2026, 6, 1, 19, 30), "Volk 01", 33.25, "kg"),
    ]


def beispiel_ernten() -> list[Ernte]:
    """Erfundene Ernten; ids mit Lücken wie in "biene"."""
    return [
        Ernte(id=1, datum=date(2025, 6, 20), volk="Volk 01", honigsorte="Früh",
              menge=18, einheit="kg"),
        Ernte(id=2, datum=date(2026, 6, 21), volk="Volk 01", honigsorte="Früh",
              menge=22, einheit="kg"),
        Ernte(id=5, datum=date(2026, 6, 21), volk="Volk 02", honigsorte="Früh",
              menge=15, einheit="kg"),
        Ernte(id=7, datum=date(2026, 8, 1), volk="Volk 07", honigsorte="Sommer",
              menge=10, einheit="kg"),
    ]


def beispiel_schleuderungen() -> list[Schleuderung]:
    return [
        Schleuderung(id=1, datum=date(2026, 6, 22), stand="HG", honigsorte="Frühtracht",
                     charge="I", menge=37, wassergehalt=17.6),
        Schleuderung(id=2, datum=date(2026, 8, 2), stand="HG & WA", honigsorte="Sommertracht",
                     charge="II", menge=10, memo="Beide Stände gemeinsam geschleudert."),
    ]


def beispiel_abfuellungen() -> list[Abfuellung]:
    return [
        Abfuellung(id=1, datum=date(2026, 6, 8), charge="I", honigsorte="Frühtracht",
                   honigbehaelter="Glas 500 g", anzahl=40, wassergehalt=17.6),
        Abfuellung(id=2, datum=date(2026, 6, 14), charge="II", honigsorte="Frühtracht",
                   honigbehaelter="Karton", anzahl=3, wassergehalt=None),
    ]


def beispiel_honigsorten() -> list[str]:
    # In "biene" ist die Tabelle honigsorte derzeit leer.
    return []


def beispiel_behaelter() -> list[str]:
    return ["Glas 500 g", "Hobbock 22 kg", "Karton"]
