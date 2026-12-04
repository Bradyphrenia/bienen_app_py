# Fortschritt – Bienen-App

Stand: 4. Dezember 2026, nach Konsolidierung und erneuter vollständiger Prüfung (46 Tests, Datenbanken lesend geprüft).
Anforderungen: `bienen_app_entwurf.md`. Bedienung: `README.md`.
Frühere Berichte unverändert archiviert in `ENTWICKLUNGSVERLAUF.md`.

## Aktueller Funktionsumfang

- Lokale PySide6-Anwendung mit Modulauswahl, Menü „Module“ und parallel geöffneten Modulreitern. Je Modul höchstens ein Reiter; Modulauswahl bleibt offen. Auswahl und Sitzungsdaten bleiben beim Schließen und Wiederöffnen eines Modulreiters erhalten.
- „Völker & Durchsichten“ ist implementiert. „Zucht“ ist nur ein deaktivierter Platzhalter. Keine Online-Verwaltung oder Diktateingabe.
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
- Auswahlquellen im Code: `koenigin.koenigin`, `mengeneinheit.mengeneinheit`, `stand.kuerzel`.
- Vereinbarter Navicat-Ablauf: App vollständig beenden, Änderungen in Navicat abschließen, App neu starten. Kein gleichzeitiges Bearbeiten; zusätzliche Konfliktprüfung und manuelles Neuladen vorerst nicht erforderlich.
- Schreibtests erlauben ausschließlich den expliziten Namen `biene_app_test`, geprüft mit dem psycopg-Verbindungsparser vor dem ersten Verbindungsversuch; auch URLs, Anführungszeichen und Python `-O` sind abgedeckt.

## Prüfstand und Beleglage

Letzte vollständige Prüfung: 4. Dezember 2026, alle Testgruppen einzeln und gemeinsam ausgeführt (`unittest discover -s tests`), Datenbanken erreichbar.

| Bereich | Testdatei | Tests | Ergebnis der letzten Prüfung |
|---|---|---|---|
| Fachregeln | `test_regeln.py` | 17 | bestanden, ohne Datenbank |
| Oberfläche (Masken, Übersicht, Menü, Reiter) | `test_oberflaeche.py` | 15 | bestanden, ohne Datenbank (Qt ohne Fenster) |
| Schutz der Schreibtests | `test_schreibtest_schutz.py` | 5 | bestanden, ohne Datenbankzugriff |
| Lesen aus PostgreSQL | `test_biene_lesen.py` | 4 | bestanden, nur lesend gegen `biene` |
| Schreiben in Testkopie | `test_datenbank_schreiben.py` | 5 | bestanden, schreibend nur gegen `biene_app_test`, aufgeräumt |
| **Gesamt** | | **46** | **alle bestanden** |

| Prüfpunkt (4. Dezember 2026) | Befund |
|---|---|
| `biene` nach den Tests | 9 Völker, 399 Einträge; Schreibtests haben `biene` nicht verändert |
| Testkopie `biene_app_test` nach den Tests | 9 Völker, 398 Einträge (Testdatensätze entfernt) |
| Erstes reales Speichern durch den Nutzer | belegt: Durchsicht vom 04.12.2026 für Volk 11, id 538, in `durchsicht` (nur lesend festgestellt) |
| Sequenzen in `biene` | `volk_seq` 21 (größte id 27), `durchsicht_seq` 538 (= größte id); die App vergibt freie ids |
| Sicherung `sicherungen/biene_vor_schreibzugriff_2026-12-04.dump` | vorhanden, 41 MB, Inhaltsverzeichnis lesbar, 31 Tabellen mit Daten; Wiederherstellung selbst nicht ausprobiert |
| Craft Anything und Projektordner | Code und `FORTSCHRITT.md`/`README.md` abgeglichen, gleicher Stand |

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

## Offene Fragen und bekannte Grenzen

- Einheit/Bedeutung von Konzentration und Wartezeit klären.
- Datumsgrenzen einer Belegung sind implementiert als `erstellt <= datum <= aufgeloest`; fachliche Bestätigung der einschließenden Grenzen steht noch aus.
- Fenstergröße, Tastaturreihenfolge und Layout abschließend mit dem Nutzer abstimmen.
- Datenbankrolle für eine spätere Weitergabe festlegen.
- Datenbefunde klären (am 4. Dezember 2026 erneut lesend bestätigt): 65 gleiche ids in regulären Durchsichten und Behandlungen; 1 Volk mit Stand außerhalb von `stand` („DrdB“).
- `volk_seq` (21) liegt weiter hinter der größten `volk.id` (27); `durchsicht_seq` hat die größte id erreicht. Korrektur von `volk_seq` in Navicat empfohlen, nicht durch die App.
- Gleichzeitige externe Änderungen werden nicht erkannt. Das ist bei dem vereinbarten getrennten Navicat-Ablauf bewusst akzeptiert.
- Ohne Versionsverwaltung lässt sich die Vollständigkeit jeder einzelnen Codeänderung rückwirkend nicht belegen.

## Nächster Schritt

Bedienung der vorhandenen Version mit dem Nutzer abnehmen und die verbleibenden fachlichen Fragen klären. PostgreSQL-Anbindung und Auswahlquellen nicht erneut als offene Implementierungsaufgaben behandeln. Zucht und weitere Module erst nach eigenem Auftrag umsetzen. Vor Aussagen über aktuelle Datenbankfunktion oder Sicherungen die betreffenden Prüfungen gezielt erneut durchführen und deren Umfang dokumentieren.
