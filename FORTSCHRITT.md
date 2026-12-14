# Fortschritt – Bienen-App

Anforderungen: `bienen_app_entwurf.md`. Bedienung: `README.md`.
Frühere Berichte unverändert archiviert in `ENTWICKLUNGSVERLAUF.md`.

## Abschluss der erweiterten Aufgabenliste · 13. Dezember 2026

Alle 16 Punkte einschließlich [Abschnitt 5](todo.md#5-alle-ansichten-automatisch-aufnehmen) sind geprüft. `--screenshot-alle` wartet auf die Übernahme der Daten im GUI-Thread, zeichnet die Ansicht und schließt Dialoge ohne Speichern. Aufruf und Verhalten sind in `README.md` dokumentiert.

- Beispieldaten: 33 erwartete PNG-Dateien in einem temporären Ordner, Dateinamen und Lesbarkeit automatisch geprüft. Bildübersicht und geöffnetes Modulmenü visuell kontrolliert. Selbstständiges Ende mit Code 0.
- `biene_app_test` mit `--nur-lesen`: 32 PNGs, Ende mit Code 0. Nur `fuetterung_bearbeiten.png` entfiel; eine Kontrollabfrage bestätigte null Fütterungen für aktive Belegungen.
- `.venv/bin/python -m unittest discover -s tests -v`: 131 bestanden (107 lokal einschließlich beider Screenshot-Schalter, 24 PostgreSQL), keine übersprungen. `git diff --check` erfolgreich. Keine offenen Aufgaben.

## Abschluss der Aufgaben zum Datenzugriff · 13. Dezember 2026

Alle 15 Punkte in `todo.md` umgesetzt und geprüft. Aus dem Projektstamm:
`.venv/bin/python -m unittest discover -s tests -v` – 130 bestanden in
4,113 s, keine Fehler, keine übersprungen.

- Lokal: 106 bestanden, einschließlich Qt-Worker, verzögerter Antworten,
  Erhalt der Eingaben bei Commit-Fehlern und Screenshot-Start.
- PostgreSQL: 24 bestanden. Sechs lesende Tests und 18 Tests auf der
  geschützten Testkopie `biene_app_test` (17 Datenbanktests und ein
  Qt-Test der Tabellenzugriffe). Schreibtests nur auf der Testkopie.
- `pip check` und `git diff --check` erfolgreich. Bedienung in `README.md`,
  Architektur in `bienen_app_entwurf.md` Abschnitt 17.

Vergleichsmessung wie unten, einschließlich Wartezeit auf die Qt-Worker:

| Phase | SQL | Zeilen | ms | RSS (MiB) |
|---|---:|---:|---:|---:|
| Start | 0 | 0 | 179,2 | 109,5 |
| Gewichte | 3 | 118 | 45,7 | 114,1 |
| Völkerübersicht | 2 | 30 | 14,4 | 115,2 |

Beim Start entfielen 17 Abfragen und 20.272 Ergebniszeilen. Die gemessene
Startzeit sank um 85,5 ms, der bisherige Speicherhöchststand um 13,9 MiB.
Die erste Gewichtsseite benötigt nun 32,3 ms mehr, weil die App die Daten
erst beim Öffnen abruft. Über alle drei Phasen zusammen wurden 148 statt
20.272 Zeilen übertragen. Zeit und RSS sind Einzelmessungen auf demselben
Rechner. Für die Bedienung gelten weiterhin die vereinbarten Navicat-Regeln.

## Ausgangsmessung · 13. Dezember 2026

114 Tests bestanden (96 lokal, 18 PostgreSQL), keine übersprungen.
`PYTHONPATH=. .venv/bin/python tests/startmessung.py` mit `biene_app_test`,
Qt offscreen, ein Durchlauf nach den Imports ab QApplication bis zur ersten
Ereignisverarbeitung. SQL zählt Cursor-Aufrufe und deren Ergebniszeilen je
Phase, RSS den bisherigen Höchststand des Prozesses.

| Phase | SQL | Zeilen | ms | RSS (MiB) |
|---|---:|---:|---:|---:|
| Start | 17 | 20.272 | 264,7 | 123,4 |
| Gewichte | 0 | 0 | 13,4 | 127,4 |
| Völkerübersicht | 0 | 0 | 14,0 | 128,4 |

Der Start lädt bereits alle Daten.

## Verhalten abgesichert · 13. Dezember 2026

`tests/test_start.py` prüft alle drei Entscheidungen im Fehlerdialog,
den Screenshot-Start mit fehlerhafter Verbindung und mit Beispieldaten
sowie lokale Neuanlage und Änderung bis zum Sitzungsende unter `--nur-lesen`.
`tests/test_gewichte.py` prüft Filter und markierte ID beim Modulwechsel
und das erneute Speichern nach einem Fehler mit erhaltener Eingabe.

Gesamtlauf: 118 bestanden (100 lokal, 6 PostgreSQL-Lesetests und 12 Tests
mit der geschützten Testkopie), keine übersprungen. Nächster Schritt:
typisierte Datenzugriffsschnittstelle einführen und Schreibmethoden von
vollständig geladenen Listen lösen.

## Umstellung · 13. Dezember 2026

- Typisiertes Protokoll und getrennte SQL-Lese-/Schreibmethoden ohne Listenabhängigkeit. Zwei Tests simulierten nur den Vollabruf; nach Umstellung auf simulierte Einzelabfragen 100 lokale und 18 PostgreSQL-Tests bestanden. Keine Tests übersprungen. Weiter: Verbindungspool.

- Pool mit 1–4 Verbindungen, tatsächlichem Datenbanknamen und Schließen bei Programmende. 100 lokale und 18 PostgreSQL-Tests bestanden. Keine Tests übersprungen. Weiter: Laden bei Modulauswahl.

- Konstruktoren lesen keine Fachdaten, Unterreiter laden einzeln. 100 lokale und 18 PostgreSQL-Tests bestanden. Zwischenmessung: Start 0 SQL, Gewichte noch 19.646 Zeilen, Völker noch 28 SQL. Keine Tests übersprungen. Weiter: Qt-Worker.

- Listenabfragen im Qt-Threadpool, GUI-Slot mit Anfragenummer und Wiederholung. 118 bestehende Tests, zwei neue lokale Worker-Tests und Messung auf Testkopie erfolgreich. Keine Tests übersprungen. Weiter: Sitzungsänderungen unter --nur-lesen.

- Sitzungsdaten überlagern gezielte Abfragen; negative IDs ohne Sequenz, Pool nur lesend. Filter und Seiten mit echten Daten der Testkopie geprüft. 102 lokale und 19 PostgreSQL-Tests bestanden. Keine Tests übersprungen. Weiter: Gewichte in der Oberfläche.

- Gewichte: 100 Zeilen pro Seite, Volks-/Jahresfilter, ID-Abruf und Rang nach Korrektur. Fünf lokale Tests bestanden (105 gleiche Messzeiten, Mikrosekunden); Testkopie 3 SQL/118 Zeilen inklusive Filter und Vorschau. Keine Tests übersprungen. Weiter: Völkerübersicht.

- Völkerübersicht mit unabhängigen Bewertungsquellen und ONLY. Bei einem und allen aktiven Völkern je zwei SQL-Aufrufe, Ergebnis wie regeln.py. 27 lokale und 14 Testkopie-Tests bestanden. Keine Tests übersprungen. Weiter: Belegungsfilter für Einträge.

- Einträge je Name und inklusiver Belegung, Abruf per Art und ID. Grenztage, fehlende Daten, Wiederbelegung und gleich nummerierte Einträge geprüft: 103 lokale und 21 PostgreSQL-Tests bestanden. Keine Tests übersprungen. Weiter: Zucht.

- Zucht: getrennte Ansichten, Namensvorschläge per Spaltenabruf und Anzeige nach Commit. Aktivfilter, Altwerte, Namensschutz und Triggertermine geprüft: 30 lokale und 16 Testkopie-Tests bestanden. Keine Tests übersprungen. Weiter: Ernte-Unterseiten.

- Ernte, Schleuderung und Abfüllung: je Unterseite Alle Jahre, Einzeljahr oder Ohne Datum. 13 lokale und zwei Testkopie-Tests einschließlich Auswahlwerten und Füllzeichen bestanden. Keine Tests übersprungen. Weiter: Abnahme der bedarfsgerechten Modulabfragen.

- Kein Vollabruf im Programm. Qt-Test gegen Testkopie protokolliert Tabellen beider Betriebsarten beim Start und für alle Module und Unterreiter. 104 lokale und 24 PostgreSQL-Tests bestanden. Keine Tests übersprungen. Weiter: Transaktionen und Fehlerfälle.

- Einzeltransaktionen, Sequenzen und UPDATE mit genau einem Treffer geprüft. Commit-Fehlertest nach Korrektur der Qt-Konstante bestanden; Eingabe bleibt erhalten. 6 lokale und 23 PostgreSQL-Tests bestanden. Negativprobe für den Schreibschutz nur auf der Testkopie. Keine Tests übersprungen. Weiter: Gesamtlauf, Messvergleich und Dokumentation.

## Aktueller Funktionsumfang

- Lokale PySide6-Anwendung mit Modulauswahl, Menü „Module“ und parallel geöffneten Modulreitern. Je Modul höchstens ein Reiter; Modulauswahl bleibt offen. Auswahl und Sitzungsdaten bleiben beim Schließen und Wiederöffnen eines Modulreiters erhalten.
- „Völker & Durchsichten“, „Zucht & Königinnen“, „Ernte, Schleudern & Abfüllen“ und „Gewichte“ sind implementiert. Keine Online-Verwaltung oder Diktateingabe.
- **Zucht & Königinnen** (seit 12. Dezember 2026, Entwurf Abschnitt 14): Unterseiten Zuchtserien und Königinnen; anzeigen, anlegen, bearbeiten, kein Löschen. Verschulen/Schlupf berechnet die Datenbank (Trigger) und die App übernimmt sie; Schaltfläche „Berechnen“ zeigt Käfigen, Zellen umsetzen und Schlupf nach dem Umlarven (Buckfast +5/+10/+11, Carnica +5/+11/+12 Tage, nach dem Rust-Programm des Nutzers) und schreibt sie in die Notiz; Warnhinweis, wenn alte gespeicherte Termine beim Speichern ersetzt würden. Name der Königin nach Anlage gesperrt. Königinnen-Liste mit Filter „Nur aktive“. Menü Strg/⌘+2.
- **Ernte, Schleudern&Abfüllen** (Entwurf Abschnitt 15): Unterseiten Ernte, Schleuderung und Abfüllung; anzeigen, anlegen, bearbeiten, kein Löschen. char(n)-Werte ohne Füll-Leerzeichen. Menü Strg/⌘+3.
- Übersicht aktiver Völker beider Stände, getrennte letzte Werte und Quelldaten für Sanftmut/Volksstärke, letzte reguläre Durchsicht und Königin.
- Zuordnung wiederverwendeter Volksnamen über Name und Belegungszeitraum; fehlende Datumsangaben werden nicht geraten.
- Durchsicht, Behandlung und Fütterung anlegen und bearbeiten; optionale Angaben, drei Zustände für Ja/Nein-Felder, gezielte Bewertungsübernahme und eingeklappte Arzneimittelangaben.
- Aktive Völker anlegen und bearbeiten; Volksname nach Anlage unveränderbar. Keine Löschfunktion.
- Zahlenprüfung und Rückfrage vor dem Verwerfen von Änderungen in beiden Maskentypen. Fehlende Erstellungsdaten werden beim Bearbeiten nicht automatisch durch heute ersetzt; zum Speichern muss das Pflichtdatum bewusst ergänzt werden.

## Datenzugriff und Betriebsablauf

- `main.py` prüft die Verbindung zu `biene` (oder `BIENEN_DB`); `datenbank_lesen.py` lädt die jeweils angeforderten Daten.
- Standardmäßig schreibt Speichern aus den Masken über `DatenbankDatenquelle` in die ausgewählte Datenbank. Die Freigabe wurde im bisherigen Projektbericht festgehalten; das ist der aktuelle implementierte Betriebsmodus.
- Jede Speicherung verwendet eine eigene Transaktion; Änderungen mit `UPDATE ONLY` und Prüfung auf genau einen Datensatz. Die Anzeige wird erst nach erfolgreichem Commit aktualisiert.
- Neue IDs werden mit `nextval` auf freie Verwendung in der Tabellenfamilie geprüft. Dabei erhöht sich der Sequenzzähler; das gilt auch bei späterem Rollback. Keine Schemaänderung oder Änderung der Sequenzdefinition.
- `--nur-lesen`: echte Daten laden, Änderungen nur in der Arbeitskopie. `--beispieldaten`: erfundene Daten. Beide verlieren Änderungen beim Beenden. Bei Ladefehlern fragt die App vor dem Wechsel zu Beispieldaten nach.
- Auswahlquellen im Code: `koenigin.koenigin`, `mengeneinheit.mengeneinheit`, `stand.kuerzel`, `zuechter.kuerzel`, `paarung.art` (ohne Füll-Leerzeichen).
- Geschrieben wird in `volk`, `durchsicht`, `behandlung`, `fuetterung`, `koenigin`, `zuchtserie`, `ernte`, `schleuderung`, `abfuellung`, `gewichte`. Auswahlquellen zusätzlich `honigsorte` (leer), `behaelter`. Freie ids auch für `koenigin_seq`/`zuchtserie_seq`, die ebenfalls hinter den größten ids liegen.
- Vereinbarter Navicat-Ablauf: App vollständig beenden, Änderungen in Navicat abschließen, App neu starten. Kein gleichzeitiges Bearbeiten; zusätzliche Konfliktprüfung und manuelles Neuladen vorerst nicht erforderlich.
- Schreibtests erlauben ausschließlich den expliziten Namen `biene_app_test`, geprüft mit dem psycopg-Verbindungsparser vor dem ersten Verbindungsversuch; auch URLs, Anführungszeichen und Python `-O` sind abgedeckt.

## Prüfstand und Beleglage

Frühere vollständige Prüfung vor den Altdatenkorrekturen: 12. Dezember 2026, alle Testgruppen einzeln und gemeinsam ausgeführt (`unittest discover -s tests`, 80 Tests, alle bestanden), Datenbanken damals erreichbar. Die folgende Tabelle beschreibt diesen früheren Stand; die neueste Prüfung steht am Anfang der Datei.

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
- Ernte, Schleudern&Abfüllen – offene Fragen: Sollen die Honigsorten vereinheitlicht und in der Tabelle `honigsorte` gepflegt werden? Ist der Wassergehalt in Prozent? Die Schleudermenge hat keine eigene Einheitenspalte und wird ohne Einheit angezeigt.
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

## Automatische Aktualisierung des Zuchtplans (12. Dezember 2026)

- `zuchtserie_maske.py`: Änderungen an Datum oder Rasse aktualisieren die Vorschau und eine vorhandene Planzeile. „Berechnen“ fügt die Zeile bei Bedarf vor den eigenen Notizen ein. Nur die vollständige erste Planzeile wird ersetzt. Gespeichert wird erst auf ausdrücklichen Wunsch. Damit sind die Punkte 2 und 4 in `toto.md` bearbeitet.
- `tests/test_zucht.py`: Bestehenden Test zur Rasseänderung angepasst und drei Tests ergänzt. Geprüft wurden unter anderem erneutes Öffnen, Datumswechsel, freie Notizen mit „Umlarven am …“, fehlende Rasse und der Abgleich veralteter Planzeilen beim Speichern.
- 73 lokale Tests mit `unittest` und Qt offscreen bestanden. Kein Datenbankzugriff. Die Maske fängt einen Datumsüberlauf ab; der direkte Aufruf der Arbeitskopie aus Punkt 15 bleibt offen.

## Datumsprüfung für Einträge (12. Dezember 2026)

- Punkt 1 aus `toto.md`: `regeln.eintragsdatum_pruefen` prüft für Anzeige und Eingabemaske dieselben Belegungsgrenzen. Vor dem Anlegen oder Ändern nennt die Maske bei einem Fehler die nötige Korrektur. Alle Eingaben bleiben erhalten.
- Drei neue Tests in `tests/test_oberflaeche.py` prüfen die drei Eintragsarten bei wiederverwendetem Volksnamen, die Korrektur auf den Erstellungstag, das Verschieben eines vorhandenen Eintrags und das fehlende Erstellungsdatum. Alle 76 lokalen Tests bestanden (Qt offscreen, kein Datenbankzugriff).

## Datenbankname in der Statuszeile (12. Dezember 2026)

- Punkt 3 aus `toto.md`, Variante A: Beide Betriebsarten übernehmen den Namen aus der beim Laden geöffneten Verbindung. Die frühere Funktion `datenbankname()` wurde entfernt. Bei einem Verbindungsfehler werden keine Teile der Verbindungsangaben als Datenbankname ausgegeben.
- Zwei neue Tests mit simulierter Verbindung prüfen URLs, wiederholte Parameter, Service-Angaben und Passwortteile im Fehlerfall. Alle 78 lokalen Tests bestanden.

## Rückkehr zur Modulauswahl (12. Dezember 2026)

- Punkt 5 aus `toto.md`, Variante C: Verschwindet ein ausgewähltes Volk oder eine ausgewählte Königin, bleibt der Modulreiter ohne Auswahl offen und die App zeigt die Modulauswahl. Sichtbare Datensätze bleiben anhand ihrer ID ausgewählt.
- Zwei neue Oberflächentests prüfen Auflösung, Statuswechsel, Filter und erneutes Öffnen. Alle 80 lokalen Tests bestanden (Qt offscreen).

## Altbewertungen (12. Dezember 2026)

Punkt 6 aus `toto.md`, Variante C: Die bestehende Prüfung bleibt gewünscht.
Auch bei reinen Notizänderungen müssen ungültige Bewertungen in der Maske
korrigiert oder geleert werden. Entscheidung dokumentiert, keine Codeänderung.

## Freitext (12. Dezember 2026)

Punkt 7 aus `toto.md`, Variante C: Die bisherige Behandlung von Leerzeichen
und Leerzeilen am Textrand einschließlich der Ausnahme für Zuchtserien bleibt
bestehen. Entscheidung dokumentiert, keine Codeänderung.

## Nummerierung neuer Zuchtserien (12. Dezember 2026)

- Punkt 8 aus `toto.md`, Variante C: `regeln.serienvorschlag` ermittelt die nächste Nummer je eingegebenem Namen. Die Maske ergänzt sie beim Verlassen des Felds oder beim Speichern einer neuen Serie. Sonderzeichen wie `²` blockieren die Maske nicht mehr.
- Drei neue Tests prüfen getrennte Reihen, Jahreszahlen, manuelle Nummern, Sonderzeichen, die Feldlänge und das Bearbeiten bestehender Serien. Alle 83 lokalen Tests bestanden (Qt offscreen).

## Höhe der Behandlungsmaske (12. Dezember 2026)

Punkt 9 aus `toto.md`, Variante D: Die Behandlungsmaske bleibt in ihrer bisherigen Form. Die mögliche Einschränkung auf kleinen Bildschirmen ist akzeptiert.

## Festes Schema für Datenbankzugriffe (12. Dezember 2026)

- Punkt 10 aus `toto.md`, Variante A: Leseabfragen, ID-Vergabe, INSERT, UPDATE und die SQL-Anweisungen der Schreibtests verwenden ausdrücklich `public`. Keine Strukturänderung.
- Alle 83 lokalen Tests und `git diff --check` bestanden. Mit simulierter Verbindung wurden 15 Leseabfragen und 32 Anweisungen zur ID-Vergabe, Anlage und Änderung für alle acht Tabellen auf die Schemaangabe geprüft. PostgreSQL auf `localhost:5432` antwortete nicht; die Prüfung mit echter Datenbank steht aus.

## Erreichbarkeit bei Datenbanktests (12. Dezember 2026)

- Punkt 11 aus `toto.md`, Variante A: `tests/datenbanktest_hilfe.py` prüft die Serverantwort mit libpq. Nur `NO_RESPONSE` überspringt die Testgruppe. Die Schreibtests prüfen den Namen der Testkopie weiterhin vor dem ersten Verbindungsversuch.
- `unittest discover -s tests`: 83 bestanden, 15 übersprungen. In beiden Testgruppen zusätzlich mit simulierter Verbindung geprüft: Eine fehlende Spalte und eine abgelehnte Anmeldung führen zu Fehlern. `git diff --check` bestanden.

## Rollback bei unerwarteter Trefferzahl (12. Dezember 2026)

- Punkt 12 aus `toto.md`, Variante B: Der Test für null Treffer verwendet `WHERE FALSE`. Ein weiterer Test ändert gezielt zwei selbst angelegte Durchsichten. Nach dem erwarteten Fehler wegen zweier Treffer prüft eine neue Verbindung beide ursprünglichen Notizen.
- Der reguläre Server war nicht erreichbar. Für die beiden Tests lief eine temporäre PostgreSQL-Instanz mit `biene_app_test` über einen lokalen Socket. Nur das Schema aus `biene_vor_ernte_seq_2026-12-12.dump` wurde geladen, die Daten waren erfunden. Beide Tests bestanden. Eine Kontrollzeile mit ID −1 blieb unverändert, beide Testzeilen waren nach dem Aufräumen entfernt. Die temporäre Instanz wurde beendet und entfernt.
- Alle 83 lokalen Tests und `git diff --check` bestanden. Die übrigen 14 Datenbanktests wurden bei diesem Schritt nicht ausgeführt.

## Freie Ernte-IDs (12. Dezember 2026)

- Punkt 13 aus `toto.md`, Variante A: `test_ernte_id_aus_sequenz` prüft, dass die ID vorher frei war und nach der Anlage genau einmal vorkommt. Erst nach der Prüfung gegen die vorher belegten IDs wird die Testzeile zum Aufräumen vorgemerkt.
- Zwei Durchläufe in einer temporären PostgreSQL-Instanz mit `biene_app_test`, dem Schema aus `biene_vor_ernte_seq_2026-12-12.dump`, nachgebildeter `ernte_seq` und erfundenen Daten: Bei belegten IDs 1, 2, 3, 5 und 6 wurden nacheinander 4 und 7 vergeben. Beide Durchläufe bestanden. Nach jedem Durchlauf waren nur die ursprünglichen IDs vorhanden. `git diff --check` bestanden.

## Stand bei neuen Völkern (12. Dezember 2026)

- Punkt 14 aus `toto.md`, Variante C: Bei Neuanlage ist der Stand als Pflichtfeld gekennzeichnet. Beide Datenquellen prüfen ihn vor dem Speichern. Bestehende Völker ohne Stand bleiben bearbeitbar und erhöhen die Anzahl der Stände nicht.
- Zwei neue Oberflächentests, alle 85 lokalen Tests bestanden. Für die PostgreSQL-Datenquelle zusätzlich mit simulierter SQL-Ausführung geprüft: `None`, leerer Text und reine Leerzeichen werden vor dem INSERT abgelehnt. Keine Datenbankänderung.

## Umlarvdatum und Abschluss der Fehlerliste (12. Dezember 2026)

- Punkt 15, Variante B: Das Umlarvdatum ist auf 01.01.1900 bis 31.12.2100 einschließlich begrenzt. Vorschau und beide Datenquellen prüfen den Bereich vor der Berechnung bzw. Speicherung. Eine ungültige Eingabe kann in der Maske korrigiert werden. Die Folgetermine dürfen ins Jahr 2101 fallen.
- Drei neue Tests für Grenztage, abgelehnte Neuanlagen und Änderungen sowie Korrektur in der Maske. Alle 88 lokalen Tests und `git diff --check` bestanden. PostgreSQL-Datenquelle zusätzlich mit simulierter SQL-Ausführung geprüft, auch bei Teiländerungen. Die 16 Datenbanktests wurden in diesem Schritt nicht ausgeführt.
- Alle 15 Punkte entschieden: 12 Änderungen umgesetzt, bei 6, 7 und 9 bleibt das bisherige Verhalten bestehen.

## Startdialog bei Ladefehlern (12. Dezember 2026)

- `main.py`: „Erneut versuchen“ behält den Betriebsmodus bei. „Beispieldaten verwenden“ öffnet die flüchtige Arbeitskopie. „Beenden“, Escape und Schließen brechen den Start ab. Unbeaufsichtigte Bildschirmfotos melden Ladefehler ohne Dialog.
- Drei neue Qt-Tests mit simulierten Ladefehlern prüfen die Dialogauswahl, beide Betriebsarten beim erneuten Versuch und das Schließen des Fensters. Alle 91 lokalen Tests und `git diff --check` bestanden.

## Schleuderungen (12. Dezember 2026)

- Modul in „Ernte, Schleudern&Abfüllen“ umbenannt. Neuer mittlerer Reiter „Schleuderung“ mit Liste, Neuanlage, Bearbeitung und Beispieldaten. Auswahl aus Standkürzeln und historischen Kombinationen. Vorherige Sicherung `sicherungen/biene_vor_schleuderung_2026-12-12.dump` erstellt und Inhaltsverzeichnis geprüft (31 Tabellen mit Daten).
- `public.schleuderung` in beiden Datenbanken geprüft. In `biene` 23 Datensätze, höchste ID 23, Sequenzstand 1. Die App sucht freie IDs mit der bestehenden Sequenz. Keine Schemaänderung.
- Alle 110 Tests bestanden, 0 übersprungen (93 lokal, 6 Lesetests, 11 Schreibtests ausschließlich in `biene_app_test`). Nach dem Aufräumen wieder 23 Schleuderungen in der Testkopie. Alle 23 produktiven Schleuderungen über die Maske in einer Nur-Lese-Arbeitskopie gespeichert und auf unveränderte Feldwerte geprüft.

## Gewichte (12. Dezember 2026)

- Viertes Modul mit Volksfilter, Neuanlage und Bearbeitung. Sicherung `sicherungen/biene_vor_gewichte_2026-12-12.dump` erstellt und den Eintrag für `gewichte` im Archivverzeichnis geprüft.
- In der Nur-Lese-Ansicht 19.646 Messungen für neun Volksnamen angezeigt. Die Tabelle formatiert Zellen erst auf Anfrage.
- Alle 114 Tests bestanden, 0 übersprungen. 96 lokale Tests, 6 PostgreSQL-Lesetests und 12 Schreibtests ausschließlich in `biene_app_test`. Der neue Schreibtest prüft auch den Erhalt der Mikrosekunden nach einer Gewichtskorrektur.

## Frühere Hinweise zur fachlichen Abnahme

Bedienung der vorhandenen Version mit dem Nutzer abnehmen und die verbleibenden fachlichen Fragen klären. PostgreSQL-Anbindung und Auswahlquellen nicht erneut als offene Implementierungsaufgaben behandeln. Modul „Zucht & Königinnen“ mit dem Nutzer abnehmen. Weitere Module erst nach eigenem Auftrag umsetzen. Vor Aussagen über aktuelle Datenbankfunktion oder Sicherungen die betreffenden Prüfungen gezielt erneut durchführen und deren Umfang dokumentieren.
