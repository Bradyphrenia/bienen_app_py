"""Verbindungsprüfung für Schreibtests, ohne Datenbankzugriff."""

from psycopg import ProgrammingError
from psycopg.conninfo import conninfo_to_dict, make_conninfo

TESTDATENBANK = "biene_app_test"


def testverbindung_pruefen(angaben: str) -> str:
    """Nur die ausdrücklich benannte Testkopie zulassen.

    libpq versteht auch URLs, Anführungszeichen und mehrfach gesetzte
    Parameter. Deshalb dessen Parser verwenden statt selbst Text zu zerlegen.
    Fehlende Namen werden nicht aus Umgebung, Benutzer oder Service erraten.
    Kein assert: Der Schutz muss auch mit Python -O aktiv bleiben.
    """
    try:
        parameter = conninfo_to_dict(angaben)
    except ProgrammingError:
        # Die Eingabe könnte ein Passwort enthalten: nicht in Fehlern ausgeben.
        raise ValueError("Ungültige Verbindung für Schreibtests.") from None
    if parameter.get("dbname") != TESTDATENBANK:
        raise ValueError(
            "Schreibtests sind ausschließlich für die explizit angegebene "
            "Datenbank biene_app_test erlaubt.")
    # Alle späteren Verbindungen erhalten dieselben eindeutig geparsten Werte.
    return make_conninfo(**parameter)
