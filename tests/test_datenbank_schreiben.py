"""Schreibtests – ausschließlich gegen die Testkopie ``biene_app_test``.

Niemals gegen ``biene`` (Entwurf: keine schreibenden Tests gegen die
produktive Datenbank). Die Tests werden übersprungen, wenn die Testkopie
nicht erreichbar ist, und räumen ihre eigenen Datensätze wieder auf.
Testkopie neu anlegen (liest ``biene`` nur):
    createdb biene_app_test
    pg_dump --no-owner --no-privileges biene | psql -q biene_app_test
"""

from __future__ import annotations

import os
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bienen_app.biene_lesen import LeseFehler, bestand_lesen  # noqa: E402
from schreibtest_schutz import testverbindung_pruefen  # noqa: E402
from bienen_app.datenbank_schreiben import DatenbankDatenquelle  # noqa: E402
from bienen_app.datenzugriff import SpeicherFehler  # noqa: E402
from bienen_app.modelle import BEHANDLUNG, DURCHSICHT  # noqa: E402

TEST_DB = os.environ.get("BIENEN_TEST_DB",
                         "host=localhost port=5432 dbname=biene_app_test connect_timeout=5")
# Vor jeder Erreichbarkeitsprüfung validieren; auch die App im Test erhält
# ausschließlich diese normalisierten Angaben.
TEST_DB = testverbindung_pruefen(TEST_DB)

try:
    bestand_lesen(TEST_DB)
    ERREICHBAR = True
except LeseFehler:
    ERREICHBAR = False


def sql(anweisung: str, parameter: tuple = ()):
    import psycopg
    with psycopg.connect(TEST_DB) as verbindung:
        cur = verbindung.execute(anweisung, parameter)
        return cur.fetchall() if cur.description else None


@unittest.skipIf(not ERREICHBAR, "Testkopie biene_app_test nicht erreichbar")
class SchreibTests(unittest.TestCase):
    def setUp(self) -> None:
        self.daten = DatenbankDatenquelle(bestand_lesen(TEST_DB), TEST_DB)
        self.volk = self.daten.aktive_voelker()[0]
        self.neue_eintraege: list[tuple[str, int]] = []
        self.neue_voelker: list[int] = []
        self.neue_koeniginnen: list[int] = []
        self.neue_zuchtserien: list[int] = []
        self.neue_ernten: list[int] = []
        self.neue_abfuellungen: list[int] = []

    def tearDown(self) -> None:
        for art, eintrag_id in self.neue_eintraege:
            sql(f"DELETE FROM ONLY {art} WHERE id = %s", (eintrag_id,))
        for volk_id in self.neue_voelker:
            sql("DELETE FROM ONLY volk WHERE id = %s", (volk_id,))
        for koenigin_id in self.neue_koeniginnen:
            sql("DELETE FROM ONLY koenigin WHERE id = %s", (koenigin_id,))
        for serie_id in self.neue_zuchtserien:
            sql("DELETE FROM ONLY zuchtserie WHERE id = %s", (serie_id,))
        for ernte_id in self.neue_ernten:
            sql("DELETE FROM ONLY ernte WHERE id = %s", (ernte_id,))
        for abfuellung_id in self.neue_abfuellungen:
            sql("DELETE FROM ONLY abfuellung WHERE id = %s", (abfuellung_id,))

    def test_behandlung_nur_in_eigener_tabelle_und_null_bleibt_null(self) -> None:
        durchsichten_vorher = sql("SELECT count(*) FROM ONLY durchsicht")[0][0]
        neu = self.daten.eintrag_anlegen(BEHANDLUNG, {
            "datum": date(2026, 12, 4), "volk": self.volk.volk, "menge": 30,
            "mengeneinheit": "ml", "stifte": False, "sanftmut": 4})
        self.neue_eintraege.append((BEHANDLUNG, neu))
        zeile = sql("SELECT menge, stifte, koenigin, sanftmut FROM ONLY behandlung "
                    "WHERE id = %s", (neu,))
        # koenigin (nicht geprüft) muss NULL bleiben, stifte (Nein) muss false sein.
        self.assertEqual(zeile, [(30, False, None, 4)])
        self.assertEqual(sql("SELECT count(*) FROM ONLY durchsicht")[0][0],
                         durchsichten_vorher)
        # Die neue id ist in der ganzen Tabellenfamilie eindeutig, obwohl die
        # Sequenz hinter den vorhandenen ids liegt.
        self.assertEqual(sql("SELECT count(*) FROM durchsicht WHERE id = %s", (neu,))[0][0], 1)
        # Neu laden zeigt den Eintrag ebenfalls.
        self.assertIn((BEHANDLUNG, neu),
                      [(e.art, e.id) for e in bestand_lesen(TEST_DB).eintraege])

    def test_aendern_trifft_nur_tabelle_und_id(self) -> None:
        # In den Daten gibt es ids, die in durchsicht UND behandlung vorkommen.
        doppelt = sql("SELECT d.id FROM ONLY durchsicht d JOIN behandlung b "
                      "ON b.id = d.id ORDER BY d.id LIMIT 1")
        if not doppelt:
            self.skipTest("keine doppelte id in der Testkopie")
        eintrag_id = doppelt[0][0]
        memo_d = sql("SELECT memo FROM ONLY durchsicht WHERE id = %s", (eintrag_id,))[0][0]
        memo_b = sql("SELECT memo FROM behandlung WHERE id = %s", (eintrag_id,))[0][0]
        try:
            self.daten.eintrag_aendern(DURCHSICHT, eintrag_id, {"memo": "Schreibtest"})
            self.assertEqual(sql("SELECT memo FROM ONLY durchsicht WHERE id = %s",
                                 (eintrag_id,))[0][0], "Schreibtest")
            self.assertEqual(sql("SELECT memo FROM behandlung WHERE id = %s",
                                 (eintrag_id,))[0][0], memo_b)
        finally:
            sql("UPDATE ONLY durchsicht SET memo = %s WHERE id = %s", (memo_d, eintrag_id))

    def test_unbekannter_datensatz_rollt_zurueck(self) -> None:
        # Kein Datensatz betroffen -> Fehler und ROLLBACK statt stiller Erfolg.
        with self.assertRaises(SpeicherFehler):
            self.daten._schreiben("UPDATE ONLY durchsicht SET memo = %s WHERE id = %s",
                                  ["nie", -1])
        self.assertEqual(sql("SELECT count(*) FROM durchsicht WHERE memo = 'nie'")[0][0], 0)

    def test_start_schreibt_standardmaessig_nur_lesen_auf_wunsch(self) -> None:
        import main
        alt = os.environ.get("BIENEN_DB")
        os.environ["BIENEN_DB"] = TEST_DB
        try:
            self.assertIsInstance(main.datenquelle_oeffnen(False), DatenbankDatenquelle)
            self.assertNotIsInstance(main.datenquelle_oeffnen(False, nur_lesen=True),
                                     DatenbankDatenquelle)
        finally:
            if alt is None:
                os.environ.pop("BIENEN_DB")
            else:
                os.environ["BIENEN_DB"] = alt

    def test_volk_anlegen_und_aendern(self) -> None:
        neu = self.daten.volk_anlegen({"volk": "Schreibtest", "erstellt": date(2026, 12, 4),
                                       "stand": "zuHa"})
        self.neue_voelker.append(neu)
        self.daten.volk_aendern(neu, {"volk": "Umbenannt", "erstellt": date(2026, 12, 4),
                                      "nummer": 42})
        self.assertEqual(sql("SELECT volk, nummer, stand FROM volk WHERE id = %s", (neu,)),
                         [("Schreibtest", 42, "zuHa")])

    def test_koenigin_anlegen_und_aendern(self) -> None:
        neu = self.daten.koenigin_anlegen({"koenigin": "Schreibtest", "jahr": "2026",
                                           "status": "aktiv", "rasse": "Carnica"})
        self.neue_koeniginnen.append(neu)
        # Freie id trotz zurückliegender koenigin_seq.
        self.assertEqual(sql("SELECT count(*) FROM koenigin WHERE id = %s", (neu,))[0][0], 1)
        self.daten.koenigin_aendern(neu, {"koenigin": "Umbenannt", "zeichnung": "blau",
                                          "generation": None})
        self.assertEqual(sql("SELECT koenigin, zeichnung, generation, jahr FROM koenigin "
                             "WHERE id = %s", (neu,)),
                         [("Schreibtest", "blau", None, "2026")])

    def test_zuchtserie_termine_kommen_aus_der_datenbank(self) -> None:
        neu = self.daten.zuchtserie_anlegen({"zuchtserie": "Schreibtest",
                                             "datum": date(2026, 5, 11),
                                             "rasse": "Buckfast", "angesetzt": 5})
        self.neue_zuchtserien.append(neu)
        serie = self.daten.zuchtserie_laden(neu)
        # Vom Trigger berechnet und per RETURNING übernommen.
        self.assertEqual((serie.verschulen, serie.schlupf),
                         (date(2026, 5, 16), date(2026, 5, 22)))
        self.daten.zuchtserie_aendern(neu, {"rasse": "Carnica", "gepflegt": 4})
        self.assertEqual(sql("SELECT rasse, gepflegt, verschulen, schlupf FROM zuchtserie "
                             "WHERE id = %s", (neu,)),
                         [("Carnica", 4, date(2026, 5, 16), date(2026, 5, 23))])
        self.assertEqual(self.daten.zuchtserie_laden(neu).schlupf, date(2026, 5, 23))

    def test_ernte_id_aus_sequenz(self) -> None:
        groesste = sql("SELECT max(id) FROM ernte")[0][0]
        neu = self.daten.ernte_anlegen({"datum": date(2026, 12, 12), "volk": "Volk 01",
                                        "honigsorte": "Sommer", "menge": 3,
                                        "einheit": "kg"})
        self.neue_ernten.append(neu)
        # Aus ernte_seq: größer als alle vorhandenen ids und eindeutig.
        self.assertGreater(neu, groesste)
        self.assertEqual(sql("SELECT count(*) FROM ernte WHERE id = %s", (neu,))[0][0], 1)
        self.assertEqual(sql("SELECT pg_get_serial_sequence('ernte', 'id')")[0][0],
                         "public.ernte_seq")
        self.daten.ernte_aendern(neu, {"menge": 4})
        # char(n): PostgreSQL füllt auf, gelesen wird ohne Leerzeichen.
        self.assertEqual(sql("SELECT rtrim(volk), menge FROM ernte WHERE id = %s", (neu,)),
                         [("Volk 01", 4)])
        neu_geladen = next(e for e in bestand_lesen(TEST_DB).ernten if e.id == neu)
        self.assertEqual((neu_geladen.volk, neu_geladen.einheit), ("Volk 01", "kg"))

    def test_abfuellung_anlegen_und_aendern(self) -> None:
        neu = self.daten.abfuellung_anlegen({"datum": date(2026, 12, 12), "charge": "T",
                                             "honigbehaelter": "Karton", "anzahl": 2,
                                             "wassergehalt": 17.5})
        self.neue_abfuellungen.append(neu)
        self.assertEqual(sql("SELECT count(*) FROM abfuellung WHERE id = %s", (neu,))[0][0], 1)
        self.daten.abfuellung_aendern(neu, {"anzahl": 3, "wassergehalt": None})
        self.assertEqual(sql("SELECT rtrim(charge), anzahl, wassergehalt FROM abfuellung "
                             "WHERE id = %s", (neu,)), [("T", 3, None)])


if __name__ == "__main__":
    unittest.main()
