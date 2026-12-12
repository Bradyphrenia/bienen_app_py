# Fortschritt – Bienen-App

Stand: 12. Dezember 2026, Altdatenfehler nach Projektanalyse behoben; anschließend Sicherheitsprüfung (siehe Abschnitt unten). Neueste Prüfung: alle 85 Tests bestanden (70 lokale und 15 Datenbanktests; die Datenbanken waren diesmal erreichbar). Die frühere vollständige Prüfung mit 80 Tests bleibt unten als historischer Nachweis erhalten.
Anforderungen: `bienen_app_entwurf.md`. Bedienung: `README.md`.
Frühere Berichte unverändert archiviert in `ENTWICKLUNGSVERLAUF.md`.

## Aktueller Funktionsumfang

- Lokale PySide6-Anwendung mit Modulauswahl, Menü „Module“ und parallel geöffneten Modulreitern. Je Modul höchstens ein Reiter; Modulauswahl bleibt offen. Auswahl und Sitzungsdaten bleiben beim Schließen und Wiederöffnen eines Modulreiters erhalten.
- „Völker & Durchsichten“, „Zucht & Königinnen“ und „Ernte & Abfüllen“ sind implementiert. Keine Online-Verwaltung oder Diktateingabe.
- **Zucht & Königinnen** (seit 12. Dezember 2026, Entwurf Abschnitt 14): Unterseiten Zuchtserien und Königinnen; anzeigen, anlegen, bearbeiten, kein Löschen. Verschulen/Schlupf berechnet die Datenbank (Trigger) und die App übernimmt sie; Schaltfläche „Berechnen“ zeigt Käfigen, Zellen umsetzen und Schlupf nach dem Umlarven (Buckfast +5/+10/+11, Carnica +5/+11/+12 Tage, nach dem Rust-Programm des Nutzers) und schreibt sie in die Notiz; Warnhinweis, wenn alte gespeicherte Termine beim Speichern ersetzt würden. Name der Königin nach Anlage gesperrt. Königinnen-Liste mit Filter „Nur aktive“. Menü Strg/⌘+2.
- **Ernte & Abfüllen** (seit 12. Dezember 2026, Entwurf Abschnitt 15): Unterseiten Ernte und Abfüllung; anzeigen, anlegen, bearbeiten, kein Löschen. `ernte`-ids aus der neuen Sequenz `ernte_seq` (12. Dezember 2026 angelegt, Entwurf Abschnitt 15). char(n)-Werte ohne Füll-Leerzeichen. Menü Strg/⌘+3.
- Übersicht aktiver Völker beider Stände, getrennte letzte Werte und Quelldaten für Sanftmut/Volksstärke, letzte reguläre Durchsicht und Königin.
- Zuordnung wiederverwendeter Volksnamen über Name und Belegungszeitraum; fehlende Datumsangaben werden nicht geraten.
- Durchsicht, Behandlung und Fütterung anlegen und bearbeiten; optionale Angaben, drei Zustände für Ja/Nein-Felder, gezielte Bewertungsübernahme und eingeklappte Arzneimittelangaben.
- Aktive Völker anlegen und bearbeiten; Volksname nach Anlage unveränderbar. Keine Löschfunktion.
- Zahlenprüfung und Rückfrage vor dem Verwerfen von Änderungen in beiden Maskentypen. Fehlende Erstellungsdaten werden beim Bearbeiten nicht automatisch durch heute ersetzt; zum Speichern muss das Pflichtdatum bewusst ergänzt werden.

## Datenzugriff und Betriebsablauf

- `main.py` lädt beim Start aus `biene` (oder `BIENEN_DB`) über `biene_lesen.py` in einer Nur-Lese-Sitzung.
- Standardmäßig schreibt Speichern aus den Masken über `DatenbankDatenquelle` in die ausgewählte Datenbank. Die Freigabe wurde im bisherigen Projektbericht festgehalten; das ist der aktuelle implementierte Betriebsmodus.
- Jede Speicherung verwendet eine eigene Transaktion; Änderungen mit `UPDATE ONLY` und Prüfung auf genau einen Datensatz. Die Arbeitskopie wird erst nach erfolgreichem Commit angepasst.
- Neue IDs werden mit `nextval` auf freie Verwendung in der Tabellenfamilie geprüft. Dabei erhöht sich der Sequenzzähler; das gilt auch bei späterem Rollback. Keine Schemaänderung oder Änderung der Sequenzdefinition.
- `--nur-lesen`: echte Daten laden, Änderungen nur in der Arbeitskopie. `--beispieldaten`: erfundene Daten. Beide verlieren Änderungen beim Beenden. Bei Ladefehlern erfolgt ein gekennzeichneter Rückfall auf Beispieldaten.
- Auswahlquellen im Code: `koenigin.koenigin`, `mengeneinheit.mengeneinheit`, `stand.kuerzel`, `zuechter.kuerzel`, `paarung.art` (ohne Füll-Leerzeichen).
- Geschrieben wird in `volk`, `durchsicht`, `behandlung`, `fuetterung`, `koenigin`, `zuchtserie`, `ernte`, `abfuellung`. Auswahlquellen zusätzlich `honigsorte` (leer), `behaelter`. Freie ids auch für `koenigin_seq`/`zuchtserie_seq`, die ebenfalls hinter den größten ids liegen.
- Vereinbarter Navicat-Ablauf: App vollständig beenden, Änderungen in Navicat abschließen, App neu starten. Kein gleichzeitiges Bearbeiten; zusätzliche Konfliktprüfung und manuelles Neuladen vorerst nicht erforderlich.
- Schreibtests erlauben ausschließlich den expliziten Namen `biene_app_test`, geprüft mit dem psycopg-Verbindungsparser vor dem ersten Verbindungsversuch; auch URLs, Anführungszeichen und Python `-O` sind abgedeckt.

## Prüfstand und Beleglage

Frühere vollständige Prüfung vor den Altdatenkorrekturen: 12. Dezember 2026, alle Testgruppen einzeln und gemeinsam ausgeführt (`unittest discover -s tests`, 80 Tests, alle bestanden), Datenbanken damals erreichbar. Die folgende Tabelle beschreibt diesen früheren Stand; die neueste Prüfung steht im Abschnitt „Altdatenkorrekturen“.

| Bereich | Testdatei | Tests | Ergebnis der letzten Prüfung |
|---|---|---|---|
| Fachregeln | `test_regeln.py` | 17 | bestanden, ohne Datenbank |
| Oberfläche (Masken, Übersicht, Menü, Reiter) | `test_oberflaeche.py` | 16 | bestanden, ohne Datenbank (Qt ohne Fenster) |
| Zucht & Königinnen (Termine, Berechnen, Arbeitskopie, Masken) | `test_zucht.py` | 19 | bestanden, ohne Datenbank |
| Ernte & Abfüllen (Arbeitskopie, Masken, Menü) | `test_ernte.py` | 8 | bestanden, ohne Datenbank |
| Schutz der Schreibtests | `test_schreibtest_schutz.py` | 5 | bestanden, ohne Datenbankzugriff |
| Lesen aus PostgreSQL | `test_biene_lesen.py` | 6 | bestanden, nur lesend gegen `biene` |
| Schreiben in Testkopie | `test_datenbank_schreiben.py` | 9 | bestanden, schreibend nur gegen `biene_app_test`, aufgeräumt (49 Königinnen, 16 Zuchtserien, 36 Ernten, 25 Abfüllungen danach) |
| **Gesamt** | | **80** | **alle bestanden** |

| Prüfpunkt (4. Dezember 2026) | Befund |
|---|---|
| `biene` nach den Tests | 9 Völker, 399 Einträge; Schreibtests haben `biene` nicht verändert |
| Testkopie `biene_app_test` nach den Tests | 9 Völker, 398 Einträge (Testdatensätze entfernt) |
| Erstes reales Speichern durch den Nutzer | belegt: Durchsicht vom 04.12.2026 für Volk 11, id 538, in `durchsicht` (nur lesend festgestellt) |
| Sequenzen in `biene` | `volk_seq` 21 (größte id 27), `durchsicht_seq` 538 (= größte id); die App vergibt freie ids |
| Sicherung `sicherungen/biene_vor_schreibzugriff_2026-12-04.dump` | vorhanden, 41 MB, Inhaltsverzeichnis lesbar, 31 Tabellen mit Daten; Wiederherstellung selbst nicht ausprobiert |
| Craft Anything und Projektordner | Code und `FORTSCHRITT.md`/`README.md` abgeglichen, gleicher Stand |
| Sicherung `sicherungen/biene_vor_zucht_2026-12-12.dump` (12. Dezember 2026) | vor dem Modul „Zucht & Königinnen“ angelegt, 41 MB, 31 Tabellen mit Daten; Wiederherstellung nicht ausprobiert |
| `biene` am 12. Dezember 2026 (nur lesend) | 9 Völker, 398 Einträge, 49 Königinnen, 16 Zuchtserien. Der Eintrag id 538 vom 04.12.2026 (Volk 11) ist nicht mehr vorhanden – zwischen 4. und 11. Dezember außerhalb der App entfernt (App hat kein Löschen; vermutlich Navicat) |
| Sequenzen Zucht (12. Dezember 2026) | `koenigin_seq` 23 (größte id 68), `zuchtserie_seq` 9 (größte id 18) |
| Sicherung `sicherungen/biene_vor_ernte_2026-12-12.dump` | vor dem Modul „Ernte & Abfüllen“ angelegt, 31 Tabellen mit Daten |
| `biene`, Ernte & Abfüllen (nur lesend) | 36 Ernten (ids 1–45 mit Lücken; seit 12. Dezember 2026 Sequenz `ernte_seq`, Stand 45), 25 Abfüllungen; `abfuellung_seq` 1 (größte id 25); Tabelle `honigsorte` leer; „Glas 250 g“ fehlt in `behaelter` |
| Oberfläche Ernte & Abfüllen | Listen und Maske mit echten Daten (nur lesend) gerendert und betrachtet |
| Oberfläche Zucht | Liste, Masken und Warnhinweis mit echten Daten (nur lesend) gerendert und betrachtet |

Die Ansichten (Übersicht, Masken, Menü und Reiter) wurden gerendert und betrachtet. Das Aufklappen der Arzneimittelangaben ist bislang nur manuell/optisch geprüft.

## Rekonstruierter Entwicklungsverlauf

Alle Schritte sind für den 4. Dezember 2026 dokumentiert; genaue Uhrzeiten oder vollständige Dateidifferenzen liegen nicht vor.

1. Erster Prototyp mit lokalen Beispieldaten, Völkerübersicht und Eingabemasken; 21 Tests.
2. Korrektur von fehlendem Erstellungsdatum, Zahleneingaben und Verwerfungsabfrage; 28 Tests.
3. Übergeordnete Modulauswahl und Zucht-Platzhalter; 29 Tests.
4. Dauerhafte Anzeige der Datenquelle; laut früherem Bericht 30 Tests.
5. Nur lesendes Laden echter Daten und Auswahlwerte; laut früherem Bericht 34 Tests.
6. Schreibzugriff zunächst für die Testkopie, danach laut dokumentierter Freigabe standardmäßig für `biene`; Backup und Behandlung zurückliegender Sequenzen im Bericht festgehalten.
7. Menü und parallele Modulreiter; laut früherem Bericht 41 Tests einschließlich 9 Datenbanktests.
8. Erneute Prüfung: mögliches Überschreiben paralleler Navicat-Änderungen und unzureichende Testzielprüfung festgestellt. Nutzer legt getrennte Nutzung von App und Navicat fest.
9. Testzielprüfung korrigiert, 5 Regressionstests ergänzt; 37 lokale Tests erfolgreich, 9 Datenbanktests nicht erneut ausgeführt.
10. Dokumentation konsolidiert: aktueller Stand, Prüfbelege und offene Fragen getrennt; frühere Berichte vollständig archiviert. Kein Anwendungscode geändert.
11. Markdown-Tabellen aktualisiert (Entwurf Abschnitte 2, 6, 7; README; dieses Dokument). Alle 46 Tests erneut ausgeführt und bestanden, Datenbankzähler, Sicherung und erstes reales Speichern lesend geprüft. Kein Anwendungscode geändert.
12. Projektanalyse (Code und MD-Dateien). Veraltete Kommentare in `biene_lesen.py`, `datenzugriff.py` und `beispieldaten.py` zum Nur-Lese-Betrieb und zu „offenen“ Auswahlspalten berichtigt.
13. 12. Dezember 2026: Modul „Zucht & Königinnen“ (Auftrag des Nutzers; Umfang anzeigen/anlegen/bearbeiten vom Builder entschieden, Name der Schaltfläche vom Nutzer). Sicherung angelegt, Schema und Trigger lesend geprüft, 18 neue Tests; 64 Tests bestanden.
14. Schaltfläche „Berechnen“ in der Maske Zuchtserie (Wunsch des Nutzers, Logik aus seinem Rust-Programm in Python übertragen); 4 neue Tests, 68 Tests bestanden.
15. Modul „Ernte & Abfüllen“ (Wunsch des Nutzers). Sicherung angelegt, Tabellen lesend geprüft, Listenhilfen aus dem Zucht-Modul in eine gemeinsame Datei verschoben, 11 neue Tests; 79 Tests bestanden.
16. Gleiche ids in Durchsicht/Behandlung vom Nutzer als zulässig bestätigt (Doku und Kommentar berichtigt). Konzentration als Prozent beschriftet und auf 0–100 begrenzt (Wassergehalt ebenso); 1 neuer Test, 80 Tests bestanden.
17. Vom Nutzer geklärt: Konzentration in %, Wartezeit in Tagen zwischen Behandlung und Ernte (Maske „Wartezeit (Tage)“), einschließende Datumsgrenzen, Sequenzen nicht korrigieren. Nur Beschriftung, Kommentare und Doku geändert.
18. Auf Vorschlag und mit ausdrücklicher Erlaubnis des Nutzers Sequenz `ernte_seq` angelegt (erste Strukturänderung an `biene`): Sicherung `biene_vor_ernte_seq_2026-12-12.dump`, zuerst in `biene_app_test` geprüft, dann in `biene`; Stand 45 = größte id, 36 Ernten unverändert. App nutzt `ernte_seq`, Sonderweg „größte id + 1“ entfernt. 80 Tests bestanden.

## Offene Fragen und bekannte Grenzen

- Konzentration (12. Dezember 2026): Hinweis des Nutzers, dass organische Säuren in unterschiedlichen Konzentrationen verwendet werden. Die Spalte `behandlung.konzentration` (real) ist dafür vorhanden, bisher in keiner der 216 Behandlungen ausgefüllt. Maske jetzt „Konzentration (%)“, 0–100 – Prozent vom Nutzer bestätigt (12. Dezember 2026). Wartezeit = Tage zwischen Behandlung und Ernte (vom Nutzer bestätigt); Maske „Wartezeit (Tage)“.
- Geklärt (Nutzer, 12. Dezember 2026): Datumsgrenzen einer Belegung `erstellt <= datum <= aufgeloest` – Einträge am Erstellungs- und am Auflösungstag gehören noch zum Volk (so implementiert).
- Fenstergröße, Tastaturreihenfolge und Layout abschließend mit dem Nutzer abstimmen.
- Datenbankrolle für eine spätere Weitergabe festlegen.
- Geklärt (Nutzer, 12. Dezember 2026): Die 65 gleichen ids in regulären Durchsichten und Behandlungen sind zulässig – `behandlung` erbt von `durchsicht`, jede Tabelle hat einen eigenen Primärschlüssel; eindeutig ist Tabelle + id (so arbeitet die App bereits). Neue Einträge erhalten weiterhin eine in der ganzen Familie freie id (umkehrbar).
- Datenbefund weiter offen: 1 Volk mit Stand außerhalb von `stand` („DrdB“).
- Geklärt (Nutzer, 12. Dezember 2026): Die Zähler (Sequenzen) sollen nur doppelte ids verhindern; zurückliegende Stände und Lücken (z. B. nach dem Löschen) sind egal und werden nicht korrigiert. Die App sucht beim Anlegen eine freie id.
- Gleichzeitige externe Änderungen werden nicht erkannt. Das ist bei dem vereinbarten getrennten Navicat-Ablauf bewusst akzeptiert.
- Seit dem 4. Dezember 2026 gibt es eine Git-Versionsverwaltung (erster Commit). Für die Zeit davor lässt sich die Vollständigkeit einzelner Codeänderungen nicht belegen. Im ersten Commit lagen auch Zwischendateien (`__pycache__`, `.DS_Store`); eine `.gitignore` wurde am 12. Dezember 2026 ergänzt und die Zwischendateien mit `git rm --cached` aus dem Index genommen (Sicherheitsprüfung).
- Zucht – Datenbefunde (lesend, 12. Dezember 2026, nicht verändert): 4 doppelte Königinnennamen (z. B. „Schell F1“, „Eggert F0“); Königin „Schell Carnica  F1“ (doppeltes Leerzeichen, Volk 02) passt nicht genau zu `volk.koenigin` „Schell Carnica F1“; Rasse „Buckafst“ (Tippfehler) bei einer Königin; Zuchtserie „10“: Datum 23.06.2024, laut Notiz aber Start am 03.07.2024 – beim nächsten Speichern würde der Schlupf auf 04.07.2024 berechnet (Maske warnt).
- Ernte & Abfüllen – offene Fragen: Sollen die Honigsorten vereinheitlicht und in der Tabelle `honigsorte` gepflegt werden (derzeit „Früh/Sommer“ bei Ernte, „Frühtracht/Sommertracht“ bei Abfüllung)? Ist der Wassergehalt in Prozent? Soll auch `schleuderung` (23 Datensätze) ins Modul?
- Zucht – offene Fragen: Sollen `koenigin.volk` und `volk.koenigin` künftig abgeglichen werden? Bestätigung der vorläufigen Entscheidungen (Name gesperrt, Pflichtangaben) aus Entwurf Abschnitt 14.

## Ergänzende Projektanalyse mit Codex (12. Dezember 2026)

Historischer Analysebericht vor der anschließenden Korrektur: Befunde 1–3
sind inzwischen bearbeitet, siehe „Altdatenkorrekturen“ weiter unten.

Prüfumfang: die vier Projekt-Markdown-Dateien, Start und Datenzugriff,
Fachregeln, Eingabefelder und Masken sowie die vorhandenen Tests. Reine
Analyse; keine Fehlerkorrekturen am Anwendungscode und keine Datenbankdaten
geändert. Die folgenden Ergebnisse ergänzen den historischen Prüfstand oben.

**Aktuelle Prüfung:** 65 Tests ohne Datenbank mit dem vorhandenen
`unittest` und Qt ohne Fenster ausgeführt, alle bestanden. Die weiteren
15 Datenbanktests wurden aufgerufen, aber wegen nicht erreichbarer Datenbanken
`biene` und `biene_app_test` vollständig übersprungen. Das belegt keine
aktuelle Datenbankfunktion. Craft Anything meldet eine erfolgreiche
Python-Kompilierung; sein eigener Testaufruf scheitert am fehlenden `pytest`.
Das Projekt verwendet `unittest`, dessen 65 lokale Tests separat liefen;
eine zusätzliche Testbibliothek wurde nicht installiert. Kein visueller
Vergleich und keine Wiederherstellungsprüfung der Sicherungen durchgeführt.

### Befunde, nach Bedeutung

1. **Bearbeitungsmaske kann bei negativen alten Ganzzahlen nicht öffnen.**
   `GanzzahlFeld.wert()` lehnt negative Werte ab, und die Masken sammeln
   bereits beim Aufbau ihre Ausgangswerte außerhalb der Fehlerbehandlung.
   Mit einer erfundenen Ernte (`menge=-1`) wirft schon der Konstruktor von
   `ErnteMaske` einen `EingabeFehler`. Ob solche Werte tatsächlich gespeichert
   sind, wurde mangels Datenbankzugriff nicht festgestellt. Vorschlag:
   Altdaten kontrolliert anzeigen und eine Korrektur ermöglichen, statt den
   Dialogaufbau abzubrechen; durch einen gezielten Test absichern.
2. **Erhalt alter Jahresangaben ist nicht durchgängig umgesetzt.**
   `JahrFeld` erhält ausdrücklich unveränderte Altwerte, aber
   `_koenigin_pruefen` verlangt auch beim Bearbeiten stets vier Ziffern.
   Mit einer erfundenen Königin mit Jahr `24` reproduziert: Maske öffnet,
   unverändertes Jahr verhindert das Speichern. Vorschlag: die Behandlung
   unveränderter Altwerte zwischen Eingabefeld und Speicherprüfung angleichen
   und den gesamten Bearbeitungsablauf testen.
3. **Entwurf enthält überholte Aussagen.** In Abschnitt 2 steht bei Ernte
   noch „Keine Sequenz“, obwohl Abschnitt 15 und der Code `ernte_seq`
   verwenden. Abschnitt 3 bezeichnet die Datumsgrenzen noch als ungeklärt,
   obwohl Abschnitt 12 die Bestätigung dokumentiert. Die Historie soll
   historisch bleiben; solche Aussagen im geltenden Entwurf sollten auf die
   aktuellen Entscheidungen verweisen.
4. **Versionsverwaltung erfasst nicht alle aktuellen Module.** Beim Prüfen
   meldet Git unter anderem die neuen Zucht- und Erntemasken sowie deren
   Tests als unversioniert; zugleich sind generierte Zwischendateien erfasst.
   Eine vollständige Wiederherstellung des aktuellen Projekts allein aus
   einem Commit ist damit nicht belegt. Keine Git-Änderungen vorgenommen.

Positiv: Oberfläche, Regeln und Datenbankzugriff sind nachvollziehbar
getrennt. Schreiben verwendet Transaktionen und `UPDATE ONLY`; die lokale
Arbeitskopie wird erst nach erfolgreichem Commit geändert. Der Schutz der
Schreibtests prüft den expliziten Namen der Testkopie und ist selbst getestet.
Der vereinbarte getrennte Navicat-Betrieb sowie erlaubte gleiche IDs in
unterschiedlichen Tabellen sind bewusste Entscheidungen, keine neuen Fehler.

Zum Zeitpunkt der Analyse empfohlener nächster Auftrag: die beiden reproduzierten Altdatenprobleme
beheben und durch gezielte Tests absichern, anschließend die veralteten
Entwurfsaussagen berichtigen. Datenbankfunktion und tatsächliche Betroffenheit
der Altdaten bleiben bis zu einer Prüfung mit erreichbarer Datenbank offen.

## Altdatenkorrekturen (12. Dezember 2026)

Auftrag: „Bitte Fehler beheben und entsprechend dokumentieren“.

- `GanzzahlFeld` erhält den geladenen Originalwert, auch wenn dieser negativ
  oder außerhalb des Eingabebereichs ist. Masken öffnen dadurch wieder;
  unveränderte Altwerte blockieren weder das Speichern anderer Angaben noch
  das Schließen ohne Änderungen. Korrektur und Leeren sind möglich, neue
  oder geänderte ungültige Zahleneingaben werden weiterhin abgelehnt.
- Die Jahresprüfung vergleicht beim Ändern einer Königin mit dem tatsächlich
  geladenen Datensatz. Nur dessen unveränderter Altwert wird akzeptiert;
  neue/geänderte Jahresangaben bleiben vierstellig oder leer. Das gilt für
  Arbeitskopie und PostgreSQL-Datenquelle. Auch unveränderte Leerzeichen in
  einer alten Jahresangabe bleiben erhalten.
- Fünf neue Regressionstests prüfen Ganzzahlgrenzen, den vollständigen
  Ernte-Bearbeitungsablauf einschließlich Verwerfungsabfrage, unveränderte
  und korrigierte Jahresangaben sowie beide Datenquellen. Beim Test der
  PostgreSQL-Datenquelle ist ausschließlich die SQL-Ausführung ersetzt;
  dieser Test ist kein Nachweis für eine echte Datenbanktransaktion.
- Veraltete Aussagen zu `ernte_seq` und Datumsgrenzen im Entwurf berichtigt;
  Regeln zum Erhalt der Altwerte und aktueller Prüfstand dokumentiert.
- Vollständiger Aufruf von `unittest discover -s tests -v`: **85 Tests,
  davon 70 bestanden und 15 übersprungen**, keine Fehler. Datenbanken waren
  nicht erreichbar; keine Datenbankdaten oder Schemata geändert. Keine
  zusätzlichen Abhängigkeiten installiert.
- Abschließendes `rebuild_check`: Python-Kompilierung bestanden. Der
  Craft-Anything-Testaufruf konnte mangels `pytest` nicht laufen; maßgeblich
  ist der separat ausgeführte projektnative `unittest`-Lauf oben.
  `git diff --check` meldet keine Formatfehler. Ein visueller Vergleich wurde
  nicht durchgeführt.

Git-Aufräumen und Einchecken bleiben ausstehend; vorhandene Änderungen und
unversionierte Dateien wurden nicht eigenmächtig in einen Commit übernommen.
Ob entsprechende Altwerte tatsächlich in der Datenbank vorkommen, bleibt
ungeklärt. Die Fehlerkorrektur ist mit erfundenen Daten nachgewiesen.

## Sicherheitsprüfung (12. Dezember 2026)

Auftrag: „Teste die App auf mögliche Schwachstellen.“ Reine Analyse und Prüfung
von Quellcode, Tests und Dateiablage; keine Datenbankdaten und kein Schema
geändert. Prüfumfang: SQL-Zugriff (`biene_lesen.py`, `datenbank_schreiben.py`),
Eingabevalidierung (`eingabefelder.py`, `datenzugriff.py`), Start und Protokoll
(`main.py`), Schutz der Schreibtests (`schreibtest_schutz.py`) sowie die
Dateiablage im Projektordner. Als Ergänzung der vollständige Testlauf (siehe
„Aktuelle Prüfbelege“).

### Keine kritischen Schwachstellen im Anwendungscode

- **SQL-Injection:** Alle Werte werden ausschließlich über `%s`-Platzhalter an
  psycopg übergeben. Tabellen-, Spalten- und Sequenznamen stammen nur aus den
  festen Listen in `modelle.py` bzw. aus Konstanten (`volk`, `durchsicht`,
  `behandlung`, `fuetterung`, `koenigin`, `zuchtserie`, `ernte`, `abfuellung`
  und die `…_seq`-Sequenzen), nie aus Nutzereingaben. Die Eintragsart wird in
  `_werte_pruefen` auf die drei bekannten Tabellen begrenzt. Kein
  String-Zusammenbau mit Nutzerwerten → kein SQL-Injection-Pfad gefunden.
- **Command-/Code-Injection:** Kein `eval`, `exec`, `subprocess`, `os.system`,
  `shell=True`, `pickle` oder `yaml.load` im Anwendungscode.
- **Zugangsdaten:** Kein Passwort im Code. libpq liest wie bei psql aus
  `~/.pgpass` (vorhanden und mit 0600 geschützt). `BIENEN_DB` enthält keine
  festen Zugangsdaten; der Standardwert nennt nur Host, Port, Datenbank und
  Timeout.
- **Protokoll:** `bienen_app.log` enthält nur Zählwerte und Fehlertypen, keine
  Passwörter oder Verbindungszeichenfolgen. `datenbankname()` extrahiert für
  Anzeige und Protokoll nur den Datenbanknamen.
- **Nur-Lese-Absicherung beim Laden:** doppelt (`default_transaction_read_only=on`
  in der Sitzung und `verbindung.read_only = True` in psycopg).
- **Schreiben:** je Speicherung eine eigene Transaktion, `UPDATE ONLY`, Prüfung
  auf genau einen Datensatz, ROLLBACK bei Fehler.
- **Schreibtest-Schutz:** psycopg-Verbindungsparser, expliziter Datenbankname
  `biene_app_test`, keine `assert`-Basis (wirkt auch mit Python `-O`); selbst
  getestet.

### Schwachstellen in der Dateiablage und Versionsverwaltung (nicht im Code)

1. **Keine `.gitignore`** – **behoben am 12. Dezember 2026.** Eine neu
   angelegte `.gitignore` schützt jetzt `sicherungen/` (vier
   ~41-MB-PostgreSQL-Dumps mit personenbezogenen Imkerdaten, u. a. aus
   `adresse`, `kontakt`, `veterinaer`, `zuechter`), `agent-session.jsonl`,
   `.venv/`, `__pycache__/`, `*.py[cod]`, `.DS_Store`, `.idea/`, alle `*.log`
   sowie die Harness-Arbeitsverzeichnisse (`inbox/`, `pinned/`, `capture/`,
   `shots/`, `checks/`, `reference/`, `investigation.cany/`, `feed.json`,
   `craft.json`, `usage.json`). Verbleibend: bereits versionierte
   Zwischendateien (`__pycache__/*.pyc`, `.DS_Store`) per `git rm --cached`
   aus dem Index nehmen.
2. **Weltlesbare Sicherungen und Protokoll** – **behoben am 12. Dezember 2026.**
   `sicherungen/*.dump` und `bienen_app.log` wurden auf 0600 gesetzt und sind
   damit nur noch für den Eigentümer lesbar.
3. **`datenbankname()` zerlegt nur Schlüssel/Wert-Paare.** Bei URL-Form
   (`postgresql://…`) wird „?“ angezeigt. Betrifft nur Anzeige/Protokoll, nicht
   die Sicherheit; geringe Priorität.
4. **`--screenshot` schreibt an einen beliebigen Pfad** (inklusive
   `mkdir -p`). Nur lokale Befehlszeile, geringe Priorität.
5. **Kein erzwungenes SSL.** Verbindung zu lokalem PostgreSQL mit
   libpq-Standard (`sslmode=prefer`); für den lokalen Einzelbenutzer
   unkritisch, für eine spätere Weitergabe über ein Netz zu prüfen.

Bewusste, dokumentierte Entscheidungen (keine neuen Fehler): kein
gleichzeitiges Bearbeiten mit Navicat, das kleine Zeitfenster bei der freien
id-Vergabe, kein Abgleich `koenigin.volk`/`volk.koenigin`.

Damit sind Befund 1 und 2 behoben, die versionierten Zwischendateien aus dem
Index genommen und der Stand lokal eingecheckt; die Befunde 3–5 bleiben als
geringfügig dokumentiert.

### Aktuelle Prüfbelege

Vollständiger Lauf `unittest discover -s tests -v` am 12. Dezember 2026:
**85 Tests, alle bestanden** (0 übersprungen). Die Datenbanken `biene` und
`biene_app_test` waren diesmal erreichbar; damit sind auch die 15
Datenbanktests (6 Lesen aus `biene`, 9 Schreiben in die Testkopie) erneut
belegt. Die Schreibtests räumen ihre Datensätze im `tearDown` wieder auf.

## Nächster Schritt

Bedienung der vorhandenen Version mit dem Nutzer abnehmen und die verbleibenden fachlichen Fragen klären. PostgreSQL-Anbindung und Auswahlquellen nicht erneut als offene Implementierungsaufgaben behandeln. Modul „Zucht & Königinnen“ mit dem Nutzer abnehmen. Weitere Module erst nach eigenem Auftrag umsetzen. Vor Aussagen über aktuelle Datenbankfunktion oder Sicherungen die betreffenden Prüfungen gezielt erneut durchführen und deren Umfang dokumentieren.
