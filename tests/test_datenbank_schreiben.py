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
from datetime import date, datetime
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from datenbanktest_hilfe import postgres_erforderlich  # noqa: E402
from bienen_app.biene_lesen import bestand_lesen  # noqa: E402
from schreibtest_schutz import testverbindung_pruefen  # noqa: E402
from bienen_app.datenbank_schreiben import DatenbankDatenquelle  # noqa: E402
from bienen_app.datenzugriff import BeispielDatenquelle, SpeicherFehler  # noqa: E402
from bienen_app.modelle import BEHANDLUNG, DURCHSICHT, Volk  # noqa: E402

TEST_DB = os.environ.get("BIENEN_TEST_DB",
                         "host=localhost port=5432 dbname=biene_app_test connect_timeout=5")
# Vor jeder Erreichbarkeitsprüfung validieren; auch die App im Test erhält
# ausschließlich diese normalisierten Angaben.
TEST_DB = testverbindung_pruefen(TEST_DB)


def sql(anweisung: str, parameter: tuple = ()):
    import psycopg
    with psycopg.connect(TEST_DB) as verbindung:
        cur = verbindung.execute(anweisung, parameter)
        return cur.fetchall() if cur.description else None


@postgres_erforderlich(TEST_DB)
class SchreibTests(unittest.TestCase):
    def setUp(self) -> None:
        import main
        with patch.dict(os.environ, BIENEN_DB=TEST_DB):
            self.daten = main.datenquelle_oeffnen(False)
        self.addCleanup(self.daten.schliessen)
        self.volk = self.daten.aktive_voelker()[0]
        self.neue_eintraege: list[tuple[str, int]] = []
        self.neue_voelker: list[int] = []
        self.neue_koeniginnen: list[int] = []
        self.neue_zuchtserien: list[int] = []
        self.neue_ernten: list[int] = []
        self.neue_schleuderungen: list[int] = []
        self.neue_abfuellungen: list[int] = []

    def tearDown(self) -> None:
        for art, eintrag_id in self.neue_eintraege:
            sql(f"DELETE FROM ONLY public.{art} WHERE id = %s", (eintrag_id,))
        for volk_id in self.neue_voelker:
            sql("DELETE FROM ONLY public.volk WHERE id = %s", (volk_id,))
        for koenigin_id in self.neue_koeniginnen:
            sql("DELETE FROM ONLY public.koenigin WHERE id = %s", (koenigin_id,))
        for serie_id in self.neue_zuchtserien:
            sql("DELETE FROM ONLY public.zuchtserie WHERE id = %s", (serie_id,))
        for ernte_id in self.neue_ernten:
            sql("DELETE FROM ONLY public.ernte WHERE id = %s", (ernte_id,))
        for schleuderung_id in self.neue_schleuderungen:
            sql("DELETE FROM ONLY public.schleuderung WHERE id = %s", (schleuderung_id,))
        for abfuellung_id in self.neue_abfuellungen:
            sql("DELETE FROM ONLY public.abfuellung WHERE id = %s", (abfuellung_id,))

    def test_behandlung_nur_in_eigener_tabelle_und_null_bleibt_null(self) -> None:
        durchsichten_vorher = sql("SELECT count(*) FROM ONLY public.durchsicht")[0][0]
        neu = self.daten.eintrag_anlegen(BEHANDLUNG, {
            "datum": date(2026, 12, 4), "volk": self.volk.volk, "menge": 30,
            "mengeneinheit": "ml", "stifte": False, "sanftmut": 4})
        self.neue_eintraege.append((BEHANDLUNG, neu))
        zeile = sql("SELECT menge, stifte, koenigin, sanftmut FROM ONLY public.behandlung "
                    "WHERE id = %s", (neu,))
        # koenigin (nicht geprüft) muss NULL bleiben, stifte (Nein) muss false sein.
        self.assertEqual(zeile, [(30, False, None, 4)])
        self.assertEqual(sql("SELECT count(*) FROM ONLY public.durchsicht")[0][0],
                         durchsichten_vorher)
        # Die neue id ist in der ganzen Tabellenfamilie eindeutig, obwohl die
        # Sequenz hinter den vorhandenen ids liegt.
        self.assertEqual(sql("SELECT count(*) FROM public.durchsicht WHERE id = %s", (neu,))[0][0], 1)
        # Neu laden zeigt den Eintrag ebenfalls.
        self.assertIn((BEHANDLUNG, neu),
                      [(e.art, e.id) for e in bestand_lesen(TEST_DB).eintraege])

    def test_aendern_trifft_nur_tabelle_und_id(self) -> None:
        # In den Daten gibt es ids, die in durchsicht UND behandlung vorkommen.
        doppelt = sql("SELECT d.id FROM ONLY public.durchsicht d JOIN public.behandlung b "
                      "ON b.id = d.id ORDER BY d.id LIMIT 1")
        if not doppelt:
            self.skipTest("keine doppelte id in der Testkopie")
        eintrag_id = doppelt[0][0]
        for art in (DURCHSICHT, BEHANDLUNG):
            eintrag = self.daten.eintrag_laden(art, eintrag_id)
            self.assertEqual((eintrag.art, eintrag.id), (art, eintrag_id))
        memo_d = sql("SELECT memo FROM ONLY public.durchsicht WHERE id = %s", (eintrag_id,))[0][0]
        memo_b = sql("SELECT memo FROM public.behandlung WHERE id = %s", (eintrag_id,))[0][0]
        try:
            self.daten.eintrag_aendern(DURCHSICHT, eintrag_id, {"memo": "Schreibtest"})
            self.assertEqual(sql("SELECT memo FROM ONLY public.durchsicht WHERE id = %s",
                                 (eintrag_id,))[0][0], "Schreibtest")
            self.assertEqual(sql("SELECT memo FROM public.behandlung WHERE id = %s",
                                 (eintrag_id,))[0][0], memo_b)
        finally:
            sql("UPDATE ONLY public.durchsicht SET memo = %s WHERE id = %s", (memo_d, eintrag_id))

    def test_update_ohne_treffer_wird_abgelehnt(self) -> None:
        # Auch eine negative ID könnte bereits vergeben sein.
        with self.assertRaisesRegex(SpeicherFehler, "betroffen: 0"):
            self.daten._schreiben("UPDATE ONLY public.durchsicht SET memo = %s WHERE FALSE",
                                  ["Kein Treffer"])

    def test_update_mit_zwei_treffern_rollt_beide_aenderungen_zurueck(self) -> None:
        ids = []
        for notiz in ("Erste Testnotiz", "Zweite Testnotiz"):
            neu = self.daten.eintrag_anlegen(DURCHSICHT, {
                "datum": date.today(), "volk": self.volk.volk, "memo": notiz})
            self.neue_eintraege.append((DURCHSICHT, neu))
            ids.append(neu)

        lesen = "SELECT id, memo FROM ONLY public.durchsicht WHERE id IN (%s, %s) ORDER BY id"
        vorher = sql(lesen, tuple(ids))
        self.assertEqual(len(vorher), 2)
        # Das UPDATE trifft beide Testzeilen. Erst danach löst die Prüfung
        # auf genau einen Treffer in _schreiben den Rollback aus.
        with self.assertRaisesRegex(SpeicherFehler, "betroffen: 2"):
            self.daten._schreiben(
                "UPDATE ONLY public.durchsicht SET memo = %s WHERE id IN (%s, %s)",
                ["Geändert", *ids])
        # Über eine neue Verbindung prüfen, nicht über die Arbeitskopie.
        self.assertEqual(sql(lesen, tuple(ids)), vorher)

    def test_start_schreibt_standardmaessig_nur_lesen_auf_wunsch(self) -> None:
        import main
        alt = os.environ.get("BIENEN_DB")
        os.environ["BIENEN_DB"] = TEST_DB
        try:
            for nur_lesen in (False, True):
                daten = main.datenquelle_oeffnen(False, nur_lesen)
                self.addCleanup(daten.schliessen)
                self.assertEqual(isinstance(daten, DatenbankDatenquelle), not nur_lesen)
                self.assertIn("biene_app_test", daten.beschreibung)
        finally:
            if alt is None:
                os.environ.pop("BIENEN_DB")
            else:
                os.environ["BIENEN_DB"] = alt

    def test_belegungen_und_grenztage_wie_regeln(self) -> None:
        bestand = bestand_lesen(TEST_DB)
        lokal = BeispielDatenquelle(bestand)
        name = self.volk.volk
        tage = sorted({e.wert("datum") for e in bestand.eintraege
                       if e.wert("volk") == name and e.wert("datum")})
        self.assertGreater(len(tage), 2)
        for beginn, ende in [(tage[0], tage[1]), (tage[2], None), (None, None)]:
            volk = Volk(volk=name, erstellt=beginn, aufgeloest=ende)
            self.assertEqual(self.daten.eintraege(volk), lokal.eintraege(volk))
        self.assertEqual(self.daten.eintraege(Volk(volk=" ", erstellt=tage[0])), [])

    def test_uebersicht_wie_regeln_mit_zwei_abfragen(self) -> None:
        referenz = BeispielDatenquelle(bestand_lesen(TEST_DB)).uebersicht()
        self.assertGreater(len(referenz), 1)
        original = self.daten._lesen
        for anzahl in (1, len(referenz)):
            def lesen(sql, parameter=()):
                if "FROM ONLY public.volk " in sql:
                    sql += " LIMIT %s"
                    parameter += (anzahl,)
                return original(sql, parameter)

            with patch.object(self.daten, "_lesen", side_effect=lesen) as zugriff:
                stand = self.daten.uebersicht()
                self.assertEqual(len(stand), anzahl)
                self.assertEqual(zugriff.call_count, 2)
                for zeile in stand:
                    self.assertIn(zeile, referenz)

    def test_sitzung_filter_und_seiten_ohne_schreibzugriff(self) -> None:
        import main
        import psycopg
        with patch.dict(os.environ, BIENEN_DB=TEST_DB):
            daten = main.datenquelle_oeffnen(False, True)
        self.addCleanup(daten.schliessen)
        with daten.verbindung() as db:
            self.assertEqual(db.execute("SHOW transaction_read_only").fetchone()[0], "on")
        # Auch die Negativprobe ausschließlich auf der geprüften Testkopie.
        with self.assertRaises(psycopg.errors.ReadOnlySqlTransaction), daten.verbindung() as db:
            db.execute("SELECT id FROM public.volk WHERE FALSE FOR UPDATE")
        alt = daten.gewichte_liste(limit=1)[0]
        with patch.object(daten, "_lesen", wraps=daten._lesen) as lesen:
            daten.gewicht_aendern(alt.id, {"volk": "Sitzung"})
            neu = daten.gewicht_anlegen(dict(volk="Sitzung", datum=alt.datum,
                                             gewicht=42, einheit="kg"))
            for start, nummer in enumerate([alt.id, neu]):
                seite = daten.gewichte_liste("Sitzung", alt.datum.year, start, 1)
                self.assertEqual([g.id for g in seite], [nummer])
            self.assertNotIn(alt.id, [g.id for g in daten.gewichte_liste(alt.volk)])
            for aufruf in lesen.call_args_list:
                sql = aufruf.args[0].lower()
                self.assertTrue(sql.startswith("select"))
                self.assertNotIn("nextval", sql)
        self.assertEqual(self.daten.gewicht_laden(alt.id), alt)

    def test_volk_anlegen_und_aendern(self) -> None:
        neu = self.daten.volk_anlegen({"volk": "Schreibtest", "erstellt": date(2026, 12, 4),
                                       "stand": "zuHa"})
        self.neue_voelker.append(neu)
        self.daten.volk_aendern(neu, {"volk": "Umbenannt", "erstellt": date(2026, 12, 4),
                                      "nummer": 42})
        self.assertEqual(sql("SELECT volk, nummer, stand FROM public.volk WHERE id = %s", (neu,)),
                         [("Schreibtest", 42, "zuHa")])

    def test_koenigin_anlegen_und_aendern(self) -> None:
        neu = self.daten.koenigin_anlegen({"koenigin": "Schreibtest", "jahr": "2026",
                                           "status": "aktiv", "rasse": "Carnica"})
        self.neue_koeniginnen.append(neu)
        # Freie id trotz zurückliegender koenigin_seq.
        self.assertEqual(sql("SELECT count(*) FROM public.koenigin WHERE id = %s", (neu,))[0][0], 1)
        self.daten.koenigin_aendern(neu, {"koenigin": "Umbenannt", "zeichnung": "blau",
                                          "generation": None})
        self.assertEqual(sql("SELECT koenigin, zeichnung, generation, jahr FROM public.koenigin "
                             "WHERE id = %s", (neu,)),
                         [("Schreibtest", "blau", None, "2026")])

    def test_zucht_ansichten_und_auswahllisten(self) -> None:
        lokal = BeispielDatenquelle(bestand_lesen(TEST_DB))
        for aktiv in (False, True):
            self.assertCountEqual(self.daten.koenigin_liste(aktiv), lokal.koenigin_liste(aktiv))
        self.assertEqual(self.daten.zuchtserien_liste(), lokal.zuchtserien_liste())
        self.assertEqual(self.daten.seriennamen(), lokal.seriennamen())
        self.assertEqual(self.daten.koenigin_status(), lokal.koenigin_status())
        self.assertCountEqual(self.daten.paarungsarten(), lokal.paarungsarten())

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
        self.assertEqual(sql("SELECT rasse, gepflegt, verschulen, schlupf FROM public.zuchtserie "
                             "WHERE id = %s", (neu,)),
                         [("Carnica", 4, date(2026, 5, 16), date(2026, 5, 23))])
        self.assertEqual(self.daten.zuchtserie_laden(neu).schlupf, date(2026, 5, 23))

    def test_ernte_jahre_und_auswahlwerte_wie_arbeitskopie(self) -> None:
        lokal = BeispielDatenquelle(bestand_lesen(TEST_DB))
        for tabelle, lesen, vergleich in [
                ("ernte", self.daten.ernten_liste, lokal.ernten_liste),
                ("schleuderung", self.daten.schleuderungen_liste, lokal.schleuderungen_liste),
                ("abfuellung", self.daten.abfuellungen_liste, lokal.abfuellungen_liste)]:
            jahre = lokal.jahre(tabelle)
            self.assertEqual(self.daten.jahre(tabelle), jahre)
            for jahr in [None, 0, *jahre]:
                self.assertEqual(lesen(jahr), vergleich(jahr))
        for auswahl in ("ernte_einheiten", "ernte_honigsorten", "schleuderung_staende",
                        "schleuderung_honigsorten", "honigbehaelter", "abfuellung_honigsorten"):
            self.assertEqual(getattr(self.daten, auswahl)(), getattr(lokal, auswahl)())

    def test_ernte_id_aus_sequenz(self) -> None:
        belegte_ids = {zeile[0] for zeile in sql("SELECT id FROM public.ernte")}
        neu = self.daten.ernte_anlegen({"datum": date(2026, 12, 12), "volk": "Volk 01",
                                        "honigsorte": "Sommer", "menge": 3,
                                        "einheit": "kg"})
        # Auch eine Lücke ist zulässig. Keine vorher belegte ID zum Löschen vormerken.
        self.assertNotIn(neu, belegte_ids)
        self.neue_ernten.append(neu)
        self.assertEqual(sql("SELECT count(*) FROM public.ernte WHERE id = %s", (neu,))[0][0], 1)
        self.assertEqual(sql("SELECT pg_get_serial_sequence('public.ernte', 'id')")[0][0],
                         "public.ernte_seq")
        self.daten.ernte_aendern(neu, {"menge": 4})
        # char(n): PostgreSQL füllt auf, gelesen wird ohne Leerzeichen.
        self.assertEqual(sql("SELECT rtrim(volk), menge FROM public.ernte WHERE id = %s", (neu,)),
                         [("Volk 01", 4)])
        neu_geladen = next(e for e in bestand_lesen(TEST_DB).ernten if e.id == neu)
        self.assertEqual((neu_geladen.volk, neu_geladen.einheit), ("Volk 01", "kg"))

    def test_gewicht_anlegen_aendern_und_neu_laden(self) -> None:
        zeit = datetime(2026, 8, 7, 18, 55, 8, 123456)
        neu = self.daten.gewicht_anlegen({"datum": zeit, "volk": self.volk.volk,
                                          "gewicht": 32.5, "einheit": "kg"})
        self.addCleanup(sql, "DELETE FROM ONLY public.gewichte WHERE id = %s", (neu,))
        self.daten.gewicht_aendern(neu, {"gewicht": 33.25})
        geladen = next(g for g in bestand_lesen(TEST_DB).gewichte if g.id == neu)
        self.assertEqual((geladen.datum, geladen.volk, geladen.gewicht, geladen.einheit),
                         (zeit, self.volk.volk, 33.25, "kg"))
        self.assertEqual(geladen, self.daten.gewicht_laden(neu))
        rang = self.daten.gewicht_position(geladen, geladen.volk, zeit.year)
        self.assertEqual(self.daten.gewichte_liste(geladen.volk, zeit.year, rang, 1),
                         [geladen])

    def test_schleuderung_anlegen_aendern_und_neu_laden(self) -> None:
        vorher = {s.id for s in self.daten.schleuderungen_liste()}
        neu = self.daten.schleuderung_anlegen({
            "datum": date(2026, 6, 15), "stand": "HG & WA", "honigsorte": "Frühtracht",
            "charge": "IV", "menge": 17, "wassergehalt": 17.5, "memo": "Test"})
        self.assertNotIn(neu, vorher)
        self.neue_schleuderungen.append(neu)
        geladen = next(s for s in bestand_lesen(TEST_DB).schleuderungen if s.id == neu)
        self.assertEqual(geladen, self.daten.schleuderung_laden(neu))
        self.daten.schleuderung_aendern(neu, {"menge": 18, "memo": None})
        self.assertEqual(sql("SELECT menge, memo, wassergehalt FROM ONLY public.schleuderung "
                             "WHERE id = %s", (neu,)), [(18, None, 17.5)])

    def test_abfuellung_anlegen_und_aendern(self) -> None:
        neu = self.daten.abfuellung_anlegen({"datum": date(2026, 12, 12), "charge": "T",
                                             "honigbehaelter": "Karton", "anzahl": 2,
                                             "wassergehalt": 17.5})
        self.neue_abfuellungen.append(neu)
        self.assertEqual(sql("SELECT count(*) FROM public.abfuellung WHERE id = %s", (neu,))[0][0], 1)
        self.daten.abfuellung_aendern(neu, {"anzahl": 3, "wassergehalt": None})
        self.assertEqual(sql("SELECT rtrim(charge), anzahl, wassergehalt FROM public.abfuellung "
                             "WHERE id = %s", (neu,)), [("T", 3, None)])


if __name__ == "__main__":
    unittest.main()
