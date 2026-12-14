# Bienen-App – erste Version

Lokale PySide6-Desktop-Anwendung nach `bienen_app_entwurf.md`. Beim Start
prüft die App die Verbindung zur lokalen PostgreSQL-Datenbank `biene`
(Zugangsdaten wie bei psql aus `~/.pgpass`). Erst beim Öffnen eines Moduls
oder Unterreiters lädt sie die zugehörigen Daten. **Speichern in den Masken
schreibt in die Datenbank** (vom Nutzer freigegeben am 4. Dezember 2026).
Löschen gibt es in der App nicht – nur über Navicat. Kann die App keine
Verbindung herstellen, erscheint eine Warnung. Nach dem Start von PostgreSQL
kannst du **Erneut versuchen**, **Beispieldaten verwenden** oder **Beenden**
wählen. Änderungen an Beispieldaten gehen beim Beenden verloren.
Die Statuszeile unten zeigt die Datenquelle. Den Datenbanknamen übernimmt die App beim
Laden aus der geöffneten PostgreSQL-Verbindung. Für Tabellen und Sequenzen
verwendet die App beim Lesen und Schreiben ausdrücklich das Schema `public`.

- Nur lesen: `.venv/bin/python main.py --nur-lesen`. Änderungen bleiben beim
  Filtern, Blättern und Wechseln der Reiter sichtbar und verfallen beim Beenden.
- Nur Beispieldaten: `.venv/bin/python main.py --beispieldaten`
- Testkopie statt `biene`:
  `BIENEN_DB="host=localhost port=5432 dbname=biene_app_test" .venv/bin/python main.py`
- Testkopie neu anlegen (liest `biene` nur):
  `createdb biene_app_test` und
  `pg_dump --no-owner --no-privileges biene | psql -q biene_app_test`
- Sicherungen: `sicherungen/biene_vor_schreibzugriff_2026-12-04.dump` (vor der Freigabe),
  `sicherungen/biene_vor_zucht_2026-12-12.dump` (vor dem Modul „Zucht & Königinnen“),
  `sicherungen/biene_vor_ernte_2026-12-12.dump` (vor dem Modul „Ernte & Abfüllen“),
  `sicherungen/biene_vor_ernte_seq_2026-12-12.dump` (vor dem Anlegen der Sequenz `ernte_seq`),
  `sicherungen/biene_vor_schleuderung_2026-12-12.dump` (vor der Erweiterung um Schleuderungen),
  `sicherungen/biene_vor_gewichte_2026-12-12.dump` (vor dem Modul „Gewichte“)
  (zurückspielen z. B. mit `pg_restore --clean -d biene <datei>` – nur bewusst!)

Die Anwendung startet mit der Modulauswahl. **Völker & Durchsichten** öffnet
die vorhandene Übersicht; **Zucht & Königinnen** öffnet Zuchtserien und
Königinnen (anzeigen, anlegen, bearbeiten); **Ernte, Schleudern & Abfüllen**
öffnet die Reiter **Ernte**, **Schleuderung** und **Abfüllung**.
**Gewichte** zeigt die Messungen aller Völker. **Modulauswahl** führt zurück.

Unter **Gewichte** kannst du nach Volk und Jahr filtern. Mit **Älter →** und
**← Neuer** blätterst du durch jeweils bis zu 100 Messungen. Nach dem Speichern
zeigt die App die Seite der Messung und markiert sie. Änderst du das Volk oder
Jahr der Messung, folgt ein gesetzter Filter der Änderung.
**Neues Gewicht …** übernimmt
das ausgewählte Volk, die aktuelle Uhrzeit und die Einheit `kg`. Gib das
Gewicht mit Dezimalkomma ein. Zum Korrigieren doppelklicke auf eine Messung
oder wähle **Gewicht bearbeiten …**.

Beim Speichern in PostgreSQL bezieht die App die ID jeder neuen Gewichtsmessung über
`nextval('public.gewichte_seq')`. Andere Anwendungen können beim Einfügen
die Spalte `id` weglassen. PostgreSQL nutzt dann dieselbe Sequenz.

Für **Ernte**, **Schleuderung** und **Abfüllung** kannst du getrennt ein
Jahr auswählen. **Alle Jahre** zeigt auch undatierte Altdaten, **Ohne Datum**
zeigt nur diese. Eine fehlgeschlagene Abfrage kannst du im Fehlerdialog wiederholen.

Mit **Neue Schleuderung …** erfasst du Datum, Stand, Honigsorte, Charge,
Menge, Wassergehalt (%) und Notiz. Nur das Datum ist Pflicht. Die Standauswahl
enthält auch bereits verwendete Kombinationen mehrerer Stände. Zum Ändern
die Zeile doppelt anklicken oder **Schleuderung bearbeiten …** wählen.

Verschwindet das ausgewählte Volk nach der Auflösung oder die ausgewählte
Königin durch den Filter „Nur aktive Königinnen“, kehrt die App zur
**Modulauswahl** zurück. Der Reiter bleibt ohne Auswahl geöffnet.

**Neues Volk:** Wähle einen Stand aus, bevor du speicherst. Bestehende
Völker ohne Stand bleiben bearbeitbar. Die Übersicht zählt nur angegebene Stände.

**Durchsichten, Behandlungen und Fütterungen:** Beim Anlegen und Bearbeiten
muss das Datum zur ausgewählten Belegung passen. Nachträge sind ab dem
Erstellungstag möglich. Fehlt das Erstellungsdatum, ergänze es zuerst unter
**Volk bearbeiten**. Bei einem Datumsfehler bleibt die Eingabemaske offen.

**Neue Zuchtserie:** Gib im Feld „Serie“ einen Namen ein und drücke Tab.
Die App ergänzt die nächste Nummer je Name: Nach „Buckfast 03“ wird aus
„Buckfast“ automatisch „Buckfast 04“. „Carnica“ zählt separat. Mit Jahreszahl
beginnt eine eigene Reihe, etwa „Buckfast 2026-01“. Du kannst die Nummer
auch selbst eingeben oder den Vorschlag ändern. Beim direkten Speichern
wird die Nummer ebenfalls ergänzt, sofern sie ins Feld passt.

**Zuchttermine:** Das Umlarvdatum muss zwischen dem 01.01.1900 und dem
31.12.2100 einschließlich liegen. Berechnete Folgetermine dürfen ins Jahr
2101 fallen. Sobald Datum und Rasse feststehen, zeigt die Maske die Termine
an. **Berechnen** setzt den Plan als erste Zeile vor die eigenen Notizen.
Danach aktualisieren Änderungen an Datum oder Rasse auch diese Zeile automatisch.
Wiederholtes Berechnen erzeugt keinen zweiten Plan. Erst **Speichern** übernimmt
die Änderungen.

Über das Menü **Module** lassen sich die Module jederzeit aufrufen; sie
öffnen sich als Reiter nebeneinander und bleiben parallel offen:
Modulauswahl (Strg/⌘+0), Völker & Durchsichten (Strg/⌘+1), Zucht & Königinnen
(Strg/⌘+2), Ernte, Schleudern & Abfüllen (Strg/⌘+3), Gewichte (Strg/⌘+4), Modul schließen
(Strg/⌘+W), Beenden. Auf macOS steht das Menü oben in der Bildschirm-Menüleiste.

## Start

Benötigt Python 3.10 oder neuer (PySide6 gibt es noch nicht für jede ganz
neue Python-Version; geprüft mit Python 3.11).

```sh
python3.11 -m venv .venv            # einmalig, nur im Projektordner
.venv/bin/pip install -r requirements.txt
.venv/bin/python main.py
```

Tests: `.venv/bin/python -m unittest discover -s tests -v`

### Bildschirmfotos für die agentische Entwicklung

Die Schalter `--screenshot` und `--screenshot-alle` wurden speziell für die
agentische Entwicklung eingeführt. Damit können KI-Agenten nach Änderungen
die Oberfläche selbstständig aufnehmen und die Darstellung visuell prüfen.

Bildschirmfoto ohne Bedienung: `.venv/bin/python main.py --screenshot bild.png`
Bei einem Ladefehler endet dieser Aufruf mit Fehlercode 1. Für ein Bild mit
erfundenen Daten zusätzlich `--beispieldaten` angeben.

**Alle Ansichten automatisch aufnehmen**

```sh
.venv/bin/python main.py --screenshot-alle ./screenshots/ --beispieldaten
```

Mit Beispieldaten entstehen 33 PNG-Dateien: Startfenster, geöffnetes Menü
**Module**, Übersichten und Unterreiter, Eintragsliste sowie Masken für
Neuanlage und Bearbeitung. Die Behandlung wird auch mit aufgeklappten
Arzneimittelangaben aufgenommen. Die App legt den Zielordner an, ersetzt
gleichnamige Bilder, schließt die Dialoge ohne Speichern und beendet sich.

Für die konfigurierte Datenbank: `.venv/bin/python main.py --screenshot-alle ./screenshots/`.
Die Bilder enthalten dann echte Daten. Bearbeitungsmasken erscheinen nur,
wenn ein passender Datensatz in der Ansicht verfügbar ist. Verwende für
getrennte Durchläufe jeweils einen leeren Ordner. Bei einem Lade- oder
Dateifehler endet der Durchlauf mit Fehlercode 1.

## Was liegt wo?

| Datei | Inhalt – hier ändern, wenn … |
|---|---|
| `main.py` | Start, Protokoll (`bienen_app.log`), Bildschirmfoto-Option |
| `bienen_app/oberflaeche/bildschirmfotos.py` | Reihenfolge, Dialoge und Dateinamen für `--screenshot-alle` |
| `bienen_app/modelle.py` | Feldlisten der Tabellen (`GEMEINSAME_FELDER`, `ZUSATZFELDER`, `VOLK_FELDER`, `KOENIGIN_FELDER`, `ZUCHTSERIE_FELDER`, `ERNTE_FELDER`, `SCHLEUDERUNG_FELDER`, `ABFUELLUNG_FELDER`) |
| `bienen_app/regeln.py` | Fachliche Regeln: aktive Völker, Zuordnung zur Belegung, letzte Bewertung, Zuchttermine (Kopie des Datenbank-Triggers) |
| `bienen_app/biene_lesen.py` | Verbindungsangaben und lesender Referenzabruf für Tests |
| `bienen_app/datenbank_lesen.py` | Gezielte Listen, Filter, Einzelabrufe und Völkerübersicht |
| `bienen_app/sitzung.py` | Lokale Änderungen bei `--nur-lesen` |
| `bienen_app/oberflaeche/laden.py` | Qt-Worker, Wiederholung und Schutz vor veralteten Antworten |
| `bienen_app/datenbank_schreiben.py` | Speichern in die Datenbank: Transaktionen, UPDATE ONLY, freie id |
| `bienen_app/datenzugriff.py` | Typisierte Schnittstelle, gemeinsame Prüfungen, Beispieldaten |
| `bienen_app/beispieldaten.py` | Erfundene Beispieldaten inkl. Sonderfälle |
| `bienen_app/oberflaeche/hauptfenster.py` | Modulauswahl, Menü „Module“, Reiter für parallel geöffnete Module (neues Modul hier eintragen) |
| `bienen_app/oberflaeche/zucht.py` | Modul „Zucht & Königinnen“: Listen Zuchtserien und Königinnen |
| `bienen_app/oberflaeche/zuchtserie_maske.py` | Maske Zuchtserie mit „Berechnen“ (Tage je Rasse in `regeln.zuchtplan`; Verschulen/Schlupf speichert die Datenbank) |
| `bienen_app/oberflaeche/koenigin_maske.py` | Maske Königin |
| `bienen_app/oberflaeche/ernte.py` | Modul „Ernte, Schleudern & Abfüllen“: Titel und drei Listen |
| `bienen_app/oberflaeche/ernte_masken.py` | Masken Ernte, Schleuderung und Abfüllung |
| `bienen_app/oberflaeche/gewichte.py` | Messwerttabelle, Volksfilter und Eingabemaske |
| `bienen_app/oberflaeche/listenhilfen.py` | Gemeinsame Hilfen für die Listen der Module |
| `bienen_app/oberflaeche/voelkeruebersicht.py` | Völkerübersicht und Schaltflächen |
| `bienen_app/oberflaeche/eintrag_maske.py` | Maske Durchsicht/Behandlung/Fütterung (Felder, Beschriftungen) |
| `bienen_app/oberflaeche/volk_maske.py` | Maske Volk anlegen/bearbeiten |
| `bienen_app/oberflaeche/eintraege_liste.py` | Eintragsliste eines Volkes |
| `bienen_app/oberflaeche/eingabefelder.py` | Felder für Ja/Nein/nicht geprüft, Bewertung 1–5, Auswahl, Zahlen, Jahr, Datum |
| `tests/test_regeln.py` | Fachregeln und Speichern in der Arbeitskopie (ohne Datenbank) |
| `tests/test_oberflaeche.py` | Masken, Übersicht, Menü „Module“ und Reiter (ohne Datenbank) |
| `tests/test_ernte.py` | Modul „Ernte, Schleudern & Abfüllen“: Arbeitskopie, Masken, Menü (ohne Datenbank) |
| `tests/test_gewichte.py` | Gewichte: Messzeit, Eingaben, Filter und Auswahl |
| `tests/test_zucht.py` | Modul „Zucht & Königinnen“: Zuchttermine, Arbeitskopie, Masken (ohne Datenbank) |
| `tests/schreibtest_schutz.py` | Prüft, dass Schreibtests nur `biene_app_test` verwenden |
| `tests/test_schreibtest_schutz.py` | Tests dieser Schutzprüfung (ohne Datenbank) |
| `tests/test_biene_lesen.py` | Lesen aus `biene` (nur lesend; übersprungen, wenn nicht erreichbar) |
| `tests/datenbanktest_hilfe.py` | Prüft vor den Datenbanktests, ob PostgreSQL antwortet |
| `tests/test_datenbankname.py` | Datenbankanzeige und Fehlerprotokoll mit simulierter Verbindung |
| `tests/test_modulabfragen.py` | Tabellenzugriffe beim Start und Modulwechsel auf der Testkopie |
| `tests/test_start.py`, `tests/test_laden.py` | Startoptionen, Fehlerdialoge und Qt-Worker |
| `tests/startmessung.py` | SQL, Zeilen, Laufzeit und Speicher auf der Testkopie |
| `tests/test_datenbank_schreiben.py` | Speichern in der Testkopie `biene_app_test`, auch Königin, Zuchtserie, Ernte, Schleuderung und Abfüllung (räumt auf) |
| `sicherungen/` | Sicherungen von `biene` (nur im Projektordner, nicht im Code) |
| `bienen_app_entwurf.md` · `FORTSCHRITT.md` · `ENTWICKLUNGSVERLAUF.md` | Anforderungen · aktueller Stand und Prüfbelege · archivierter Verlauf |

Ein neues Feld: in `modelle.py` in die Feldliste eintragen und in
`eintrag_maske.py` (bzw. `volk_maske.py`) ein Eingabefeld mit Beschriftung
ergänzen. Neue Auswahlwerte werden über Navicat gepflegt; danach die App neu starten.

Umsetzungsstand und offene Punkte: siehe `FORTSCHRITT.md`.

## Navicat und Testdatenbank

### Arbeiten mit Navicat (vereinbarter Ablauf)

- Vor manuellen Änderungen in Navicat die Bienen-App vollständig beenden.
- Änderungen an Daten oder Auswahlwerten in Navicat durchführen und abschließen.
- Danach die Bienen-App neu starten. Daten und Auswahllisten werden beim Aufruf der jeweiligen Ansicht oder Maske neu geladen.
- App und Navicat werden nicht gleichzeitig zum Bearbeiten verwendet. Eine zusätzliche Konfliktprüfung oder eine Funktion „Daten neu laden“ ist für diesen vereinbarten Ablauf vorerst nicht erforderlich.

### Schutz der automatischen Schreibtests

- Schreibtests sind ausschließlich für die ausdrücklich angegebene Datenbank `biene_app_test` zugelassen. `biene`, die historische `biene_test`, andere Namen und Verbindungen ohne expliziten Datenbanknamen werden vor dem ersten Verbindungsversuch abgelehnt.
- Die Prüfung verwendet den PostgreSQL-Verbindungsparser von psycopg. Sie berücksichtigt Anführungszeichen, PostgreSQL-URLs und mehrfach angegebene Parameter; anschließend werden die Angaben normalisiert.
- Die Prüfung ist eine explizite Fehlerprüfung statt eines `assert` und bleibt daher auch bei Python-Optimierung (`-O`) wirksam.
- `BIENEN_TEST_DB` darf Host, Port und Zugang der Testkopie konfigurieren, aber keinen anderen Datenbanknamen. Die Schutzprüfung betrifft nur automatische Schreibtests; das freigegebene Speichern der Anwendung in `biene` bleibt unverändert.

Die Schutzprüfung lässt sich ohne Datenbankzugriff testen:

```sh
.venv/bin/python -m unittest discover -s tests -p test_schreibtest_schutz.py -v
```

## Dokumentation und Prüfstand

Bedarfsgesteuertes Laden · [Architektur](Datenzugriff.md) · [Aufgabennachweis](todo.md).

- `bienen_app_entwurf.md`: geltende Anforderungen und Entscheidungen.
- `FORTSCHRITT.md`: aktueller Stand, offene Punkte und Prüfbelege.
- `ENTWICKLUNGSVERLAUF.md`: archivierte frühere Berichte, keine aktuellen Arbeitsanweisungen.

Am 13. Dezember 2026 bestanden alle 131 Tests (107 lokale und 24 PostgreSQL-Tests). Nur eine ausbleibende Serverantwort führt zum Überspringen der Testgruppen. Bei erreichbarem Server zählen Anmelde- und SQL-Fehler als Testfehler. Einzelheiten stehen in `FORTSCHRITT.md`.

**Bewertungen:** Auch wenn du nur eine Notiz änderst, musst du ungültige
Altwerte für Sanftmut oder Volksstärke vor dem Speichern auf einen Wert
von 1 bis 5 oder auf „nicht bewertet“ setzen.

**Freitext:** Beim Speichern entfernt die App Leerzeichen und Leerzeilen am
Anfang und Ende des gesamten Textes, auch bei unveränderten Feldern.
Notizen zu Zuchtserien behalten ihre Formatierung.

Andere Altdaten beim Bearbeiten: Bereits gespeicherte Ganzzahlen außerhalb des
Eingabebereichs und alte Jahresangaben einer Königin bleiben unverändert
erhalten. Andere Angaben können trotzdem gespeichert werden; die Altwerte
lassen sich korrigieren oder leeren. Neue und geänderte Eingaben werden
weiterhin geprüft.
