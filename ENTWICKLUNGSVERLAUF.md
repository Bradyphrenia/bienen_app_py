# Entwicklungsverlauf – archivierte Berichte

Archiviert am 4. Dezember 2026 bei der Konsolidierung der Dokumentation.

Diese Datei bewahrt die vorherige Fassung von `FORTSCHRITT.md` als Quelle.
Ihre Angaben beschreiben unterschiedliche Entwicklungsstände und enthalten
überholte Aufgaben, Testzahlen und damalige Einschränkungen. Sie sind keine
aktuellen Arbeitsanweisungen. Maßgeblich sind `bienen_app_entwurf.md` für
Anforderungen und `FORTSCHRITT.md` für aktuellen Stand und nächste Schritte.

Die Reihenfolge der Ergänzungen ist nachvollziehbar, aber ohne Versionsverwaltung
keine lückenlose Historie einzelner Codeänderungen. Frühere Datenbanktests,
Sicherungsinhalte, Datenbestände und der Abgleich mit Craft Anything wurden
bei der Konsolidierung nicht erneut überprüft.

Korrektur zu den alten Berichten: `nextval` verändert den Sequenzzähler,
auch wenn eine Transaktion später zurückgerollt wird. Unverändert bleiben
durch diesen Aufruf Schema und Sequenzdefinition, nicht der Zählerstand.

---

# Fortschritt – Bienen-App

Stand: 4. Dezember 2026. Anforderungen: `bienen_app_entwurf.md`.

## Aktueller Stand (gilt vor den älteren Abschnitten weiter unten)

- Neueste Prüfung: Schutz der Schreibtests korrigiert; 37 lokale Tests bestanden (32 bestehende plus 5 neue Schutztests). Die 9 Datenbanktests wurden bei dieser Prüfung nicht erneut ausgeführt. Keine Datenbankzugriffe oder Datenbankänderungen.
- Vereinbarter Navicat-Ablauf: App beenden, Änderungen in Navicat abschließen, App neu starten. Zusätzliche Konfliktprüfung vorerst nicht erforderlich.

- Die App startet mit der Modulauswahl; „Völker & Durchsichten“ ist umgesetzt,
  „Zucht“ ist ein deaktivierter Platzhalter.
- Menü „Module“: Module öffnen sich als Reiter nebeneinander und bleiben
  parallel offen (Strg/⌘+0 Modulauswahl, Strg/⌘+1 Völker, Strg/⌘+W schließen).
- Daten kommen aus der lokalen Datenbank `biene`. **Speichern schreibt in
  `biene`** (vom Nutzer am 4. Dezember 2026 freigegeben: „Ich möchte die
  Änderungen in der Maske auch in die Datenbank schreiben“). Vorher
  vollständige Sicherung angelegt: `sicherungen/biene_vor_schreibzugriff_2026-12-04.dump`
  (31 Tabellen). `--nur-lesen` schaltet zurück auf „nur Arbeitskopie“.
  Ist `biene` nicht erreichbar, erscheinen Beispieldaten mit Hinweis.
- 41 automatische Tests bestanden: 4 lesend gegen `biene`, 5 schreibend
  gegen die Testkopie `biene_app_test` (räumen auf). Schreibende Tests laufen
  nie gegen `biene`; `biene` nach den Tests unverändert (9 Völker,
  398 Einträge, Sequenzen 21/530).
- Noch nicht geschehen: ein erstes echtes Speichern in `biene` durch den
  Nutzer – das erste Speichern bitte mit einem harmlosen Eintrag prüfen.
- Ältere Abschnitte weiter unten („keine Datenbankzugriffe“, „nur lesend“,
  „für `biene` gesperrt“) sind überholt und bleiben nur als Verlauf stehen.
- Code liegt im Ordner des Entwurfs; die Arbeitskopie in Craft Anything wird
  nach jeder Änderung dorthin abgeglichen (beide gleich, zuletzt geprüft
  4. Dezember 2026).

## Implementiert und geprüft

Geprüft durch 29 automatische Tests (`tests/`, alle bestanden) und ein
Bildschirmfoto der gestarteten Anwendung.

- Völkerübersicht aller aktiven Völker beider Stände mit Stand, Sanftmut und
  Volksstärke (jeweils mit eigenem Quelldatum), letzter regulärer Durchsicht
  und Königin. Fehlende Bewertung = „nicht bewertet“, nie 0.
- Wiederverwendeter Volksname („Volk 03“): Einträge der früheren Belegung
  fließen nicht ein (Test + Bildschirmfoto).
- Sanftmut/Volksstärke werden unabhängig gesucht; Behandlungen und Fütterungen
  zählen als Quelle (Test).
- Masken Durchsicht, Behandlung, Fütterung: Datum heute vorbelegt,
  ausgewähltes Volk übernommen, alle übrigen Felder leer (Test).
- „Letzte Bewertung übernehmen“ füllt nur Sanftmut und Volksstärke und nennt
  die Quelldaten (Test).
- Ja/Nein/nicht geprüft bleiben getrennt; `None` wird nicht zu `False` (Test).
- Eintragsliste (Datum + Art, neueste zuerst), Bearbeiten in derselben Maske
  mit „Eintrag bearbeiten“/„Änderungen speichern“; unveränderte Werte bleiben
  erhalten (Test).
- Änderung trifft nur Tabelle + id des Eintrags (Test). Fehler rollen zurück (Test).
- Volk anlegen/bearbeiten; Name nach Anlage gesperrt (Test).
- Behandlung: eingeklappter Bereich „Weitere Arzneimittelangaben“.

## Korrekturen nach Codeprüfung (4. Dezember 2026)

- Fehlende Erstellungsdaten werden beim Bearbeiten nicht mehr durch heute
  ersetzt. Das Feld zeigt „nicht angegeben“; Speichern verlangt gemäß der
  bestehenden Pflichtregel ein bewusst ergänztes Datum. Neue Völker und
  Einträge erhalten weiterhin heute als Vorgabe.
- Zahleneingaben werden vor der Umwandlung vollständig validiert. Ungültige
  oder zu große Zahlen führen zu einer Meldung und werden nicht gespeichert.
  Die Konzentration verwendet ein deutsches Dezimalkomma; unveränderte
  gespeicherte Konzentrationswerte bleiben ohne Rundung erhalten.
- Die Volkmaske fragt beim Abbrechen und Fensterschließen nach, wenn Angaben
  geändert wurden. Ungültige Zahleneingaben verhindern das sichere Abbrechen
  weder dort noch in der Eintragsmaske.
- Sieben zusätzliche automatische Tests prüfen diese Fälle einschließlich
  unverändertem Datenbestand bei Fehlern und bewusster Datumsberichtigung.
  Gesamtergebnis: 28 Tests bestanden (Qt ohne sichtbares Fenster).
- Keine Verbindung zur produktiven Datenbank und keine Datenbankänderungen.

## Implementiert, nur von Hand/optisch geprüft

- Aufklappen des Bereichs „Weitere Arzneimittelangaben“.

## Getroffene Entscheidungen (umkehrbar)

- Ablageort: im selben Ordner wie `bienen_app_entwurf.md` (vom Nutzer festgelegt).
  Die Entscheidungen stehen zusätzlich in Abschnitt 12 des Entwurfs.
- Gleiches Datum: der Eintrag mit der höheren id gilt als neuer
  (vom Nutzer festgelegt). Die id wird nicht angezeigt (vom Nutzer festgelegt).
- Datum ist Pflicht, Vorgabe heute (vom Nutzer festgelegt) – für Einträge und
  für das Erstellungsdatum eines Volkes.
- Datumsgrenzen der Belegung: `erstellt <= datum <= aufgeloest` (einschließlich).
- Altdaten ohne Datum bzw. Volk ohne Erstellungsdatum: keine Zuordnung,
  Übersicht zeigt „Erstellungsdatum fehlt“.
- Letzte reguläre Durchsicht als eigene Spalte in der Übersicht.
- Krankheit: Freitext (max. 30 Zeichen), da keine feste Liste vereinbart.
- Konzentration: Kommazahl ohne Einheit; unveränderte Werte werden nicht gerundet.
- Stand-Auswahl aus `stand.kuerzel` (bei Beispieldaten aus `volk.stand`).
- Auflösungsdatum vor Erstellungsdatum wird abgelehnt.

## Offen

1. ~~Schlüssel-/Anzeigespalten von `koenigin`, `mengeneinheit`, `stand`~~
   – erledigt, siehe „Echte Daten aus „biene““.
2. Einheit/Bedeutung von Konzentration und Wartezeit.
3. Schreibender Datenbankzugriff: Datenbankrolle festlegen, zuerst gegen eine
   separate Testdatenbank (Kopie von `biene`) prüfen, erst dann über `biene`
   entscheiden. Bisher bewusst nicht umgesetzt.
4. Fenstergröße, Tastaturreihenfolge und Layout mit dem Nutzer abstimmen.
5. Bestätigung der Datumsgrenzen einer Belegung.
6. Klärung der Datenbefunde (doppelte ids durchsicht/behandlung, Stand „DrdB“).

## Bekannte Fehler

Keine bekannt.

## Nächster Schritt

Datenbefunde mit dem Nutzer klären; danach – nur auf Wunsch – Speichern in
eine separate Testdatenbank umsetzen und prüfen.

## Modulauswahl ergänzt (4. Dezember 2026)

- Nach Nutzerabstimmung startet die Anwendung jetzt mit einer Modulauswahl.
- „Völker & Durchsichten“ öffnet die vorhandene Völkerübersicht eine Ebene
  tiefer im selben Fenster. „Modulauswahl“ führt zurück.
- „Zucht – später verfügbar“ ist ein deaktivierter Platzhalter, keine
  implementierte Zuchtverwaltung. Weitere Module bleiben späteren Aufträgen vorbehalten.
- Die Völkerübersicht liegt jetzt in `oberflaeche/voelkeruebersicht.py`;
  `oberflaeche/hauptfenster.py` enthält nur den Einstieg und Seitenwechsel.
- Entwurf (Abschnitt 4), Startanleitung und Bildschirmfoto-Funktion angepasst.
- Navigation, Erhalt der Volksauswahl und Erhalt gespeicherter Beispieldaten
  beim Seitenwechsel automatisch geprüft. Alle 29 Tests bestanden.
- Beide Ansichten ohne sichtbares Fenster gerendert und optisch geprüft.
- Datenbankanbindung unverändert nicht implementiert; keine Datenbankzugriffe.

## Datenbankzugriff – Klarstellung (4. Dezember 2026)

- Frage des Nutzers: Greift die App auf die lokale PostgreSQL-Datenbank
  `biene` zu? Antwort: **Nein.** Die App arbeitet ausschließlich mit
  Beispieldaten im Arbeitsspeicher; es gibt keinen Datenbanktreiber und keinen
  Verbindungscode. Das entspricht Abschnitt 11 des Entwurfs.
- Neu: Eine Statuszeile unten im Fenster zeigt dauerhaft „Beispieldaten –
  keine Verbindung zur Datenbank „biene““ (mit Test, 30 Tests bestanden).
- Nächster Schritt für eine echte Anbindung: Auswahlquellen lesend prüfen,
  separate Testdatenbank aus einem Schemaabzug anlegen, dann eine
  PostgreSQL-Datenquelle mit denselben Methoden wie `BeispielDatenquelle`
  schreiben (Zugangsdaten nicht im Code). Erst danach über `biene` entscheiden.

## Echte Daten aus „biene“, nur lesend (4. Dezember 2026)

- Anlass: Die Masken zeigten erfundene Beispieldaten, die es in der Datenbank
  nicht gibt.
- Neu: `bienen_app/biene_lesen.py` lädt beim Start Völker, Durchsichten,
  Behandlungen, Fütterungen und die Auswahllisten aus `biene` – in einer
  Nur-Lese-Sitzung (`default_transaction_read_only=on` und
  `read_only=True`). Zugangsdaten aus `~/.pgpass`, nicht im Code.
- Speichern ändert nur die Arbeitskopie im Arbeitsspeicher; die Datenbank
  bleibt unverändert (Abschnitt 11 des Entwurfs). Statuszeile weist darauf hin.
- Ist `biene` nicht erreichbar: Beispieldaten mit deutlichem Hinweis.
  `--beispieldaten` erzwingt Beispieldaten, `BIENEN_DB` wählt eine andere Datenbank.
- Auswahlquellen lesend geprüft: Königin = `koenigin.koenigin`,
  Mengeneinheit = `mengeneinheit.mengeneinheit`, Stand = `stand.kuerzel`.
  Spalten von durchsicht/behandlung/fuetterung entsprechen dem Entwurf.
- Abhängigkeit neu: `psycopg[binary]`.
- Geprüft: 34 Tests bestanden, davon 4 gegen `biene` (Daten geladen, kein
  Datensatz doppelt, Speichern ändert die Datenbank nicht, Schreibversuch
  wird von PostgreSQL abgelehnt). Übersicht mit echten Daten optisch geprüft.

### Befunde in den echten Daten (nicht verändert, zur Klärung)

- 65 reguläre Durchsichten haben dieselbe id wie eine Behandlung, 64 davon
  mit gleichem Datum und Volk – vermutlich doppelt erfasst. Die App trennt
  sie über Tabelle + id und zeigt beide an; ob sie zusammengehören, ist offen.
- Volk 11 hat den Stand „DrdB“, der in der Tabelle `stand` fehlt
  (vorhanden: GarE, DrsB, zuHa). Der Wert bleibt beim Bearbeiten erhalten.

## Speichern in die Datenbank (4. Dezember 2026)

- Frage des Nutzers: „Der Zugriff ist auch schreiben?“ Entscheidung (vom
  Builder, da keine Antwort): Schreiben umsetzen, aber nur gegen eine Kopie
  testen; `biene` bleibt gesperrt, bis der Nutzer es ausdrücklich freigibt.
- Jede Speicherung ist eine eigene Transaktion. INSERT nur in die Tabelle der
  Eintragsart; UPDATE immer mit `ONLY` und Prüfung „genau ein Datensatz“,
  sonst ROLLBACK. Erst nach COMMIT wird die Arbeitskopie angepasst.
  Leere Felder werden als NULL gespeichert (nicht als false) – getestet.
- **Befund:** In `biene` liegen `volk_seq` (21) und `durchsicht_seq` (530)
  hinter den größten ids (27 bzw. 537). Ein normales Anlegen würde bei `volk`
  scheitern und bei Behandlung/Fütterung eine schon in `durchsicht`
  vergebene id erzeugen – vermutlich die Ursache der 65 doppelten ids.
  Die App holt deshalb so lange `nextval`, bis die id in der ganzen
  Tabellenfamilie frei ist. Sequenzen und Schema werden nicht verändert.
  Empfehlung zur Klärung: Sequenzen in Navicat auf die größte id setzen.
- Offen: Freigabe für `biene`, Datenbankrolle, Sicherung vor dem ersten
  echten Schreiben.

## Schreiben in `biene` freigegeben (4. Dezember 2026)

- Nutzerwunsch: Änderungen in den Masken sollen in die Datenbank.
- Sicherung `sicherungen/biene_vor_schreibzugriff_2026-12-04.dump` (pg_dump,
  Custom-Format, 31 Tabellen) vor der Umstellung angelegt.
- Sperre für `biene` entfernt; Speichern schreibt jetzt standardmäßig.
  `--schreiben` entfällt, neu `--nur-lesen`.
- Unverändert: Laden in Nur-Lese-Sitzung, jede Speicherung eigene
  Transaktion, `UPDATE ONLY` mit Prüfung auf genau einen Datensatz, freie id
  trotz zurückliegender Sequenzen, kein Löschen, keine Schemaänderung.
- Offen: Sequenzen `volk_seq`/`durchsicht_seq` in Navicat auf die größte id
  setzen (empfohlen, nicht durch die App), doppelte ids klären,
  Datenbankrolle für eine spätere Weitergabe.

## Menü „Module“ mit parallel geöffneten Modulen (4. Dezember 2026)

- Nutzerwunsch: „Das Frontend um ein Menü ergänzen, über das man parallel die
  Module aufrufen kann.“
- Umgesetzt in `oberflaeche/hauptfenster.py`: Menüleiste „Module“ mit
  Modulauswahl (Strg/⌘+0), Völker & Durchsichten (Strg/⌘+1), Zucht –
  später verfügbar (deaktiviert), Modul schließen (Strg/⌘+W), Beenden.
- Der Seitenwechsel wurde durch Reiter ersetzt: Die Modulauswahl ist ein fester
  Reiter, jedes geöffnete Modul ein weiterer. Mehrere Module können gleichzeitig
  offen sein; je Modul höchstens ein Reiter. Ein geschlossenes Modul behält
  beim erneuten Öffnen Auswahl und Daten. Der Fenstertitel zeigt das aktive Modul.
- Entscheidung (umkehrbar): Reiter in einem Fenster statt getrennter Fenster.
- Geprüft: 2 neue Tests (Menü öffnet Reiter parallel, kein doppelter Reiter,
  Zucht deaktiviert; Schließen behält Auswahl, Modulauswahl nicht schließbar).
  41 Tests bestanden. Reiter und geöffnetes Menü gerendert und optisch geprüft.
- MD-Dateien ergänzt: Entwurf Abschnitt 4 und 12, README, dieses Dokument.

## Schutz der Schreibtests korrigiert (4. Dezember 2026)

### Schutz der automatischen Schreibtests

- Schreibtests sind ausschließlich für die ausdrücklich angegebene Datenbank `biene_app_test` zugelassen. `biene`, die historische `biene_test`, andere Namen und Verbindungen ohne expliziten Datenbanknamen werden vor dem ersten Verbindungsversuch abgelehnt.
- Die Prüfung verwendet den PostgreSQL-Verbindungsparser von psycopg. Sie berücksichtigt Anführungszeichen, PostgreSQL-URLs und mehrfach angegebene Parameter; anschließend werden die Angaben normalisiert.
- Die Prüfung ist eine explizite Fehlerprüfung statt eines `assert` und bleibt daher auch bei Python-Optimierung (`-O`) wirksam.
- `BIENEN_TEST_DB` darf Host, Port und Zugang der Testkopie konfigurieren, aber keinen anderen Datenbanknamen. Die Schutzprüfung betrifft nur automatische Schreibtests; das freigegebene Speichern der Anwendung in `biene` bleibt unverändert.

- Umsetzung: `tests/schreibtest_schutz.py`, eingebunden vor der Erreichbarkeitsprüfung in `tests/test_datenbank_schreiben.py`.
- Fünf neue Regressionstests prüfen Produktionsnamen in verschiedenen Schreibweisen, gültige Testverbindungen, fehlende/falsche Namen, ungültige Angaben ohne Geheimnisse in Fehlermeldungen sowie den Schutz unter Python `-O`.
- Prüfung: 37 lokale Tests bestanden. Keine Schreibtests gegen eine Datenbank ausgeführt.
- Anforderungen und Bedienhinweise in `bienen_app_entwurf.md` und `README.md` aktualisiert.

### Arbeiten mit Navicat (vereinbarter Ablauf)

- Vor manuellen Änderungen in Navicat die Bienen-App vollständig beenden.
- Änderungen an Daten oder Auswahlwerten in Navicat durchführen und abschließen.
- Danach die Bienen-App neu starten. Daten und Auswahllisten werden beim Start neu geladen.
- App und Navicat werden nicht gleichzeitig zum Bearbeiten verwendet. Eine zusätzliche Konfliktprüfung oder eine Funktion „Daten neu laden“ ist für diesen vereinbarten Ablauf vorerst nicht erforderlich.
