"""Regressionstests der Schutzprüfung: keine Verbindung, keine Schreibzugriffe."""

import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from psycopg.conninfo import conninfo_to_dict
from schreibtest_schutz import testverbindung_pruefen


class SchreibtestSchutzTests(unittest.TestCase):
    def test_produktivnamen_in_allen_schreibweisen_abgelehnt(self):
        for angaben in (
            "dbname=biene", "dbname='biene'", "dbname = biene",
            "postgresql://localhost:5432/biene", "postgres://localhost/biene",
            "postgresql://localhost/%62iene",
            "dbname=biene_app_test dbname=biene",
            "postgresql://localhost/biene_app_test?dbname=biene",
        ):
            with self.subTest(angaben=angaben), self.assertRaises(ValueError):
                testverbindung_pruefen(angaben)

    def test_nur_explizite_testkopie_erlaubt(self):
        for angaben in (
            "dbname=biene_app_test", "host=localhost dbname='biene_app_test'",
            "postgresql://localhost/biene_app_test",
        ):
            self.assertEqual(conninfo_to_dict(testverbindung_pruefen(angaben))["dbname"],
                             "biene_app_test")

    def test_fehlende_und_unbekannte_namen_abgelehnt(self):
        with patch.dict(os.environ, {"PGDATABASE": "biene_app_test"}):
            for angaben in ("", "host=localhost", "service=test", "dbname=biene_test",
                            "dbname=''", "dbname=postgresql://localhost/biene"):
                with self.subTest(angaben=angaben), self.assertRaises(ValueError):
                    testverbindung_pruefen(angaben)

    def test_ungueltige_angaben_ohne_geheimnis_in_fehlermeldung(self):
        with self.assertRaises(ValueError) as fehler:
            testverbindung_pruefen("password=geheim ungueltig")
        self.assertNotIn("geheim", str(fehler.exception))

    def test_schutz_bleibt_mit_python_optimierung_aktiv(self):
        code = (
            "from schreibtest_schutz import testverbindung_pruefen\n"
            "try: testverbindung_pruefen(\"dbname='biene'\")\n"
            "except ValueError: raise SystemExit(0)\n"
            "raise SystemExit(1)"
        )
        ergebnis = subprocess.run(
            [sys.executable, "-B", "-O", "-c", code],
            cwd=Path(__file__).parent, capture_output=True, text=True,
        )
        self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)
