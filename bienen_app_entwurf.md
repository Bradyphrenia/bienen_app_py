# Bienen-App – Entwicklungsgrundlage

Stand: 12. Dezember 2026. Konsolidierte Anforderungen für die inzwischen implementierte erste Desktop-Version; Module „Zucht & Königinnen“ (Abschnitt 14) und „Ernte, Schleudern&Abfüllen“ (Abschnitt 15) ergänzt. Die ursprüngliche Datenbankaufnahme war ausschließlich lesend; inzwischen ist Speichern aus den Masken gemäß der in Abschnitt 12 dokumentierten Freigabe implementiert. Aktueller Umsetzungs- und Prüfstand: `FORTSCHRITT.md`; frühere Berichte: `ENTWICKLUNGSVERLAUF.md`.

## 1. Ziel und Rahmen

- Persönliche Anwendung für die eigene Imkerei, keine Verwaltung fremder Bestände.
- Erste Version: Völker/Beuten verwalten sowie Durchsichten, Behandlungen und Fütterungen erfassen und korrigieren.
- Modul „Zucht & Königinnen“ (beauftragt am 12. Dezember 2026): Zuchtserien und Königinnen anzeigen, anlegen und bearbeiten (Abschnitt 14).
- Modul „Ernte, Schleudern&Abfüllen“ (12. Dezember 2026): Ernten, Schleuderungen und Abfüllungen anzeigen, anlegen und bearbeiten (Abschnitt 15).
- Desktop-Anwendung für Maus und Tastatur, vorgesehen mit PySide6. Keine mobile Oberfläche erforderlich.
- Üblicherweise etwa acht aktive Völker an zwei Ständen.
- Keine eigene Benutzerverwaltung.
- Optionale Diktateingabe als spätere Erweiterung, nicht Bestandteil der ersten Version.
- Eine spätere Weitergabe der Anwendung soll möglich bleiben.
- Bestehende Datenbank weiterverwenden. Speichern aus den Masken ist gemäß Abschnitt 12 vorgesehen. Schemaänderungen, Migrationen und Löschen bleiben ausgeschlossen. Einzige Ausnahme, vom Nutzer ausdrücklich erlaubt („Anlegen einer Sequenz für Ernte erlaubt“, 12. Dezember 2026): Sequenz `ernte_seq` für `ernte.id` (Abschnitt 15).

## 2. Bestehende Datenbank

Erfolgreich geprüft: PostgreSQL-Datenbank `biene` auf `localhost:5432`. Die ebenfalls vorhandene Datenbank `biene_test` ist laut Nutzer historisch; ihre Aktualität ist unbekannt und sie wurde nicht untersucht. Sie darf nicht als aktuelle oder geeignete Testgrundlage vorausgesetzt werden. Für lokale Tests stehen Beispieldaten zur Verfügung. Die separate Testkopie `biene_app_test` (per `pg_dump` aus `biene` angelegt) wurde am 4. Dezember 2026 geprüft: erreichbar, 9 Völker, 398 Einträge; alle Schreibtests laufen ausschließlich dort und räumen ihre Datensätze wieder auf. Schreibende Tests dürfen nicht gegen die produktive Datenbank `biene` laufen. Zugangsdaten sind lokal hinterlegt; Passwörter gehören nicht in dieses Dokument oder in den Anwendungscode. Die Verbindung wird über `BIENEN_DB` konfiguriert; die Datenbankrolle für eine spätere Weitergabe ist noch festzulegen.

Alle 31 ermittelten Benutzertabellen liegen im Schema `public`. Es wurden keine Tabellenpartitionen gefunden.

Anwendung und Schreibtests geben bei allen Zugriffen auf Tabellen und Sequenzen das Schema `public` ausdrücklich an. Damit hängt die Auswahl dieser Objekte nicht vom PostgreSQL-Suchpfad (`search_path`) ab.

### Vollständige Tabellenliste

| Tabelle | Einordnung für das Frontend (Stand 4. Dezember 2026) | Erbt von |
|---|---|---|
| abfuellung | Modul **Ernte, Schleudern&Abfüllen**, Unterseite Abfüllung; lesen und speichern (anlegen, bearbeiten; kein Löschen) | — |
| adresse | Späterer Umfang offen | — |
| arbeiten | Späterer Umfang offen | — |
| behaelter | Auswahlquelle „Behälter“ bei Abfüllungen (Spalte `honigbehaelter`); nur lesen | — |
| behandlung | Erste Version – Maske **Behandlung**; lesen und speichern | durchsicht |
| bilder | Späterer Umfang offen | — |
| durchsicht | Erste Version – Maske **Durchsicht**; reguläre Durchsichten über `ONLY`; lesen und speichern | — |
| ereignisse | Späterer Umfang offen | — |
| ernte | Modul **Ernte, Schleudern&Abfüllen**, Unterseite Ernte; lesen und speichern (anlegen, bearbeiten; kein Löschen). Seit 12. Dezember 2026 Sequenz `ernte_seq` (Abschnitt 15) | — |
| fuetterung | Erste Version – Maske **Fütterung**; lesen und speichern | durchsicht |
| gewichte | Modul **Gewichte**; anzeigen, anlegen und bearbeiten (Abschnitt 16) | — |
| harvests | Inaktiv, ausgeschlossen | — |
| hives | Inaktiv, ausgeschlossen | — |
| honigsorte | Auswahlquelle „Honigsorte“ im Modul Ernte, Schleudern&Abfüllen; nur lesen (derzeit leer) | — |
| inspections | Inaktiv, ausgeschlossen | — |
| koenigin | Modul **Zucht & Königinnen**, Unterseite Königinnen; lesen und speichern (anlegen, bearbeiten; kein Löschen). Zugleich Auswahlquelle „Zugeordnete Königin“ (Spalte `koenigin`) | — |
| kontakt | Späterer Umfang offen | — |
| landesverband | Späterer Umfang offen | kontakt, adresse |
| mengeneinheit | Auswahlquelle „Mengeneinheit“ (Spalte `mengeneinheit`); nur lesen | — |
| paarung | Auswahlquelle „Art der Paarung“ im Modul Zucht & Königinnen (Spalte `art`); nur lesen | — |
| queens | Inaktiv, ausgeschlossen | — |
| schleuderung | Modul **Ernte, Schleudern&Abfüllen**, Unterseite Schleuderung; lesen und speichern (anlegen, bearbeiten; kein Löschen) | — |
| sensor_temp | Inaktiv, ausgeschlossen | — |
| stand | Auswahlquelle „Stand“ (Spalte `kuerzel`, passt zu `volk.stand`); nur lesen | adresse |
| stock | Historische Messstudie, ausgeschlossen | — |
| veterinaer | Späterer Umfang offen | adresse, kontakt |
| volk | Völkerübersicht und Volkmaske; lesen und speichern (anlegen, bearbeiten, auflösen; kein Löschen) | — |
| wetter | Späterer Umfang offen | — |
| yards | Inaktiv, ausgeschlossen | — |
| zuchtserie | Modul **Zucht & Königinnen**, Unterseite Zuchtserien; lesen und speichern (anlegen, bearbeiten; kein Löschen). Trigger berechnet Termine | — |
| zuechter | Auswahlquelle „Züchter“ im Modul Zucht & Königinnen (Spalte `kuerzel`); nur lesen | kontakt, adresse |

Sieben Tabellen sind ausdrücklich ausgeschlossen, bleiben aber unverändert erhalten. Die App schreibt nur in `volk`, `durchsicht`, `behandlung`, `fuetterung`, `koenigin`, `zuchtserie`, `ernte`, `schleuderung`, `abfuellung` und `gewichte`; alle anderen Tabellen werden höchstens gelesen. Die übrigen Tabellen sind nicht automatisch alle Bestandteil der ersten Version. Die neun Vererbungsbeziehungen bei sechs Kindtabellen wurden vom Nutzer bestätigt.

## 3. Völker und Standplätze

- Ein Volk ist aktiv, wenn `volk.aufgeloest IS NULL` ist.
- Das Frontend zeigt und verwaltet aktive Völker. Ältere/inaktive Völker werden über Navicat verwaltet.
- Neue Völker können im Frontend angelegt werden; bestehende aktive Völker können bearbeitet werden.
- Der Volksname bezeichnet im Arbeitsablauf einen festen physischen Platz. Er ist nicht mit dem Bienenstand-Feld `stand` gleichzusetzen.
- Beispiele: `Volk 03`, `Apidea 01`, `Schaubeute`.
- Reguläre Volksnamen reichen bis `Volk 11`; bei Begattungseinheiten sind größere Nummern denkbar. Daraus keine unbestätigte allgemeine Nummernbegrenzung ableiten.
- Keine automatische Namensbildung. Vorhandene Namen dienen als Auswahl; weitere Namen werden über Navicat vorgegeben.
- Nach Anlage ist der Volksname im Frontend nicht umbenennbar.
- Ein Name kann nach Auflösung des vorherigen Volkes wiederverwendet werden. Gleichnamige Belegungen überschneiden sich nicht. Ein Ableger erhält einen anderen Platz und Namen.
- Ein Wechsel am selben Tag kommt im üblichen Ablauf nicht vor. Die Zuordnung wird daher über Volksname sowie Erstellungs-/Auflösungszeitraum geplant.
- Keine zusätzliche Prüfung auf Doppelbelegung im Frontend gewünscht.
- Einträge und Bewertungen früherer Belegungen dürfen nicht in das aktuelle Volk einfließen.

Die Datumsgrenzen sind einschließend (vom Nutzer bestätigt, 12. Dezember 2026). Einträge ohne Datum und Völker ohne Erstellungsdatum werden keiner Belegung zugeordnet (Abschnitt 12). Das Schema erzwingt keine lückenlosen oder überschneidungsfreien Zeiträume.

## 4. Modulauswahl und Völkerübersicht

- Die Anwendung startet mit einer übergeordneten Modulauswahl.
- **Völker & Durchsichten** öffnet die bestehende Völkerübersicht im selben Fenster (seit dem Menü „Module“ als eigener Reiter).
- **Zucht & Königinnen** öffnet das Modul mit den Unterseiten Zuchtserien und Königinnen (Abschnitt 14). Bis zum 12. Dezember 2026 war es der deaktivierte Platzhalter „Zucht – später verfügbar“. Name der Schaltfläche vom Nutzer gewünscht.
- **Ernte, Schleudern&Abfüllen** öffnet das Modul mit den Unterseiten Ernte, Schleuderung und Abfüllung (Abschnitt 15).
- **Gewichte** öffnet die Messungen aller Völker (Strg/⌘+4, Abschnitt 16).
- Weitere Module können später ergänzt werden; keine weiteren Module ohne Abstimmung implementieren.
- Aus der Völkerübersicht führt **Modulauswahl** zurück zur Startseite. Auswahl und bereits gespeicherte Daten der laufenden Sitzung bleiben erhalten.
- Speichern einer Durchsicht, Behandlung oder Fütterung führt weiterhin zurück zur Völkerübersicht, nicht zur Modulauswahl.
- Verschwindet das ausgewählte Volk oder die ausgewählte Königin aus der Liste, wird die Auswahl aufgehoben und die Modulauswahl angezeigt. Bleibt der Datensatz sichtbar, bleibt er ausgewählt.
- **Menü „Module“ (vom Nutzer gewünscht, 4. Dezember 2026):** Über eine Menüleiste lassen sich die Module jederzeit aufrufen, ohne Umweg über die Modulauswahl. Geöffnete Module erscheinen als Reiter nebeneinander und bleiben parallel geöffnet; die Modulauswahl ist ebenfalls ein Reiter und bleibt immer offen. Einträge: Modulauswahl (Strg/⌘+0), Völker & Durchsichten (Strg/⌘+1), Zucht & Königinnen (Strg/⌘+2), Ernte, Schleudern&Abfüllen (Strg/⌘+3), Modul schließen (Strg/⌘+W), Beenden. Ein geschlossenes Modul behält beim erneuten Öffnen Auswahl und Daten der laufenden Sitzung. Auf macOS erscheint das Menü in der Menüleiste oben am Bildschirm.


- Gemeinsame Übersicht aller aktiven Völker beider Stände, mit Standortangabe.
- Die Anzahl der Stände berücksichtigt nur unterschiedliche, nicht leere Standkürzel der aktiven Völker.
- Keine getrennten Startseiten je Stand erforderlich.
- Kompakte Anzeige des Volksnamens und der zuletzt vorhandenen Bewertungen.
- Für Sanftmut und Volksstärke jeweils den neuesten nicht leeren Wert im Zeitraum des aktuellen Volkes ermitteln.
- Beide Werte dürfen aus unterschiedlichen Einträgen stammen. Jeder Wert erhält sein eigenes Quelldatum.
- Als Bewertungsquelle zählen reguläre Durchsichten sowie Behandlungen und Fütterungen, wenn dort die entsprechenden geerbten Bewertungsfelder ausgefüllt wurden.
- Fehlende Werte nicht als Nullbewertung darstellen.
- Ein Datum ohne zugehörige Bewertung und die zusätzliche Anzeige einer letzten regulären Durchsicht sind im endgültigen Layout noch zu präzisieren. Fest vereinbart ist, dass Datum und angezeigter Bewertungswert zusammengehören; nicht alle Bewertungen dürfen unter einem gemeinsamen, möglicherweise falschen Datum erscheinen.

Die spätere Festlegung auf wertbezogene Quelldaten ersetzt die anfängliche Idee, ausschließlich das Datum der letzten regulären Durchsicht für die Bewertungsanzeige zu verwenden.

## 5. Arbeitsablauf und Masken

1. Volk in der Übersicht auswählen.
2. Direkte Schaltflächen: **Durchsicht**, **Behandlung**, **Fütterung**.
3. Passende Maske öffnen und Angaben erfassen.
4. Speichern und zurück zur Völkerübersicht; die angezeigten Werte aktualisieren.

Die Erfassung erfolgt Volk für Volk. Kein automatischer Wechsel zum nächsten Volk und keine gemeinsame Erfassung für mehrere Völker vorgesehen.

### Gemeinsames Verhalten

- Heutiges Datum vorbelegen; es bleibt für Nachträge änderbar.
- Beim Anlegen und Bearbeiten von Durchsichten, Behandlungen und Fütterungen muss das Datum innerhalb der ausgewählten Belegung liegen (Abschnitt 3). Bei fehlendem Volksnamen oder Erstellungsdatum oder einem Datum außerhalb der Belegung das Speichern ablehnen, die nötige Korrektur nennen und die Eingaben erhalten.
- Das ausgewählte Volk in die Eingabemaske übernehmen.
- Fachliche Angaben nicht pauschal zu Pflichtfeldern machen. Zusätzliche fachliche Pflichtregeln sind bislang nicht vereinbart.
- Bewertung bleibt freiwillig.
- **Letzte Bewertung übernehmen** befüllt ausschließlich Sanftmut und Volksstärke, jeweils aus dem neuesten vorhandenen Wert für das aktuelle Volk.
- Übernommene Werte bleiben vor dem Speichern änderbar.
- Keine automatische Übernahme beim Öffnen einer neuen Maske.
- Alle übrigen Beobachtungen bleiben bei neuen Einträgen zunächst leer.
- Ja/Nein-Felder unterscheiden **Ja**, **Nein** und **nicht geprüft/nicht angegeben**. Ein leerer Datenbankwert darf nicht versehentlich als `false` gespeichert werden.
- Das Feld `durchsicht.koenigin` bedeutet **Königin gesehen**, nicht Königin zugeordnet. Stifte werden separat erfasst.
- Sanftmut und Volksstärke: jeweils Skala **1 bis 5**; 5 bedeutet am sanftmütigsten beziehungsweise am stärksten. Leer bedeutet nicht bewertet.
- Mengen bei Behandlung und Fütterung nur als ganze Zahlen; keine Nachkommastellen erforderlich.

Ungültige Altbewertungen für Sanftmut und Volksstärke müssen vor dem Speichern
in der Maske auf 1–5 korrigiert oder geleert werden, auch wenn nur andere
Felder geändert wurden.

Beim Speichern entfernen `TextFeld` und `MemoFeld` auch bei unveränderten
Texten führende und abschließende Leerzeichen und Zeilenumbrüche. Für Notizen
zu Zuchtserien gilt die Ausnahme in Abschnitt 14.

Andere bestehende Ganzzahlen außerhalb des Eingabebereichs bleiben beim Bearbeiten
sichtbar und unverändert erhalten, bis sie bewusst korrigiert oder geleert
werden. Neue oder geänderte Zahleneingaben müssen den jeweiligen Bereich
einhalten. Dasselbe gilt für alte Jahresangaben einer Königin: unverändert
erhalten, bei Änderung vierstellig oder leer. So blockieren Altdaten nicht
das Öffnen einer Maske oder das Speichern anderer Angaben.

### Korrektur bestehender Einträge

- Schaltfläche **Einträge** beim Volk öffnet dessen Eintragsliste.
- Liste mit Datum und Art: Durchsicht, Behandlung oder Fütterung; neueste zuerst.
- Ein Klick öffnet den Datensatz in derselben Maske wie bei der Neuanlage, mit vorhandenen Werten.
- Bearbeitungsmodus durch **Eintrag bearbeiten** und **Änderungen speichern** kennzeichnen.
- Keine Löschfunktion im Frontend. Löschen ausschließlich über Navicat.

## 6. Auswahlfelder und Stammdaten

| Angabe | Quelle in `biene` | Verhalten in der App (Stand 4. Dezember 2026) |
|---|---|---|
| Volksname | `volk.volk` (alle vorhandenen Namen, auch aufgelöster Völker) | Auswahl ohne freie Eingabe; nach Anlage gesperrt; neue Namen über Navicat |
| Zugeordnete Königin | `koenigin.koenigin` | Auswahl; neue Königinnen im Modul Zucht & Königinnen (oder über Navicat) |
| Stand | `stand.kuerzel` | Auswahl; ein Wert außerhalb der Liste (z. B. „DrdB“ bei Volk 11) bleibt erhalten |
| Beutentyp | vorhandene Werte aus `volk.typ` | Auswahl; neue Varianten über Navicat |
| Rähmchenmaß | vorhandene Werte aus `volk.raehmchenmass` | Auswahl; neue Varianten über Navicat |
| Mengeneinheit | `mengeneinheit.mengeneinheit` | Auswahl in Behandlung und Fütterung |
| Behandlungsmittel | vorhandene Werte aus `behandlung.behandlung` | Auswahl; neue Werte über Navicat |
| Anwendungsform | vorhandene Werte aus `behandlung.anwendungsform` | Auswahl; neue Werte über Navicat |
| Futter | vorhandene Werte aus `fuetterung.futter` | Auswahl; neue Werte über Navicat |
| Krankheit | — (keine feste Liste vereinbart) | Freitext, höchstens 30 Zeichen |

Für diese abgestimmten Auswahllisten keine freie Eingabe neuer Werte im Frontend. Ziel sind einheitliche Schreibweisen und weniger Eingabefehler. Auswahllisten werden erst bei Bedarf geladen; nach Änderungen in Navicat die App neu starten. Eine leere Auswahl bedeutet „nicht angegeben“ (`NULL`). Ein gespeicherter Wert, der nicht in der Liste steht, wird angezeigt und beim Speichern unverändert erhalten. Eine feste Auswahlliste für Krankheit wurde noch nicht ausdrücklich vereinbart.

## 7. Geprüfte Felder und Datenbankregeln

In allen vier geprüften Tabellen ist ausschließlich `id` als `NOT NULL` definiert und Primärschlüssel. Die ID erhält automatisch einen Sequenzwert. Alle übrigen Felder sind nullable und haben keinen Vorgabewert in der Datenbank. Das heutige Datum wird somit durch das Frontend vorbelegt.

### `volk`

| Feld | PostgreSQL-Typ | Volkmaske (Beschriftung · Eingabe) |
|---|---|---|
| id | integer; automatisch aus `volk_seq` | nicht angezeigt; die App wählt die nächste freie id aus `volk_seq` |
| volk | varchar(30) | Volksname · Auswahl, nach Anlage gesperrt |
| nummer | integer | Nummer · ganze Zahl, optional |
| koenigin | varchar(30) | Zugeordnete Königin · Auswahl, optional |
| erstellt | date | Erstellt · Datum, Pflicht, bei Neuanlage heute |
| aufgeloest | date | Aufgelöst · optionales Datum (Häkchen); danach nicht mehr in der Übersicht |
| typ | varchar(30) | Beutentyp · Auswahl, optional |
| raehmchenmass | varchar(30) | Rähmchenmaß · Auswahl, optional |
| stand | varchar(4) | Stand · Auswahl, Pflicht bei Neuanlage; bestehende Völker auch ohne Stand bearbeitbar |

### `durchsicht` und geerbte gemeinsame Felder

| Feld | PostgreSQL-Typ / Bedeutung | Maske (Beschriftung · Eingabe) |
|---|---|---|
| id | integer; automatisch aus `durchsicht_seq` | nicht angezeigt; die App wählt eine in allen drei Tabellen freie id |
| datum | date | Datum · Pflicht, bei Neuanlage heute, änderbar |
| volk | varchar(30); Volksname | aus dem ausgewählten Volk übernommen, nicht änderbar |
| koenigin | boolean; Königin gesehen | Königin gesehen · nicht geprüft / Ja / Nein |
| stifte | boolean | Stifte · nicht geprüft / Ja / Nein |
| offene | boolean; offene Brut | Offene Brut · nicht geprüft / Ja / Nein |
| verdeckelte | boolean; verdeckelte Brut | Verdeckelte Brut · nicht geprüft / Ja / Nein |
| weiselzelle | boolean | Weiselzelle · nicht geprüft / Ja / Nein |
| spielnaepfe | boolean | Spielnäpfe · nicht geprüft / Ja / Nein |
| sanftmut | smallint; optionale Bewertung 1–5 im Frontend | Sanftmut (1–5) · nicht bewertet / 1–5 |
| volksstaerke | smallint; optionale Bewertung 1–5 im Frontend | Volksstärke (1–5) · nicht bewertet / 1–5 |
| anz_brutwaben | smallint | Anzahl Brutwaben · ganze Zahl 0–32767, optional |
| memo | varchar ohne Längenbegrenzung | Notiz · Freitext, optional |

### Zusätzliche Felder von `behandlung`

| Feld | PostgreSQL-Typ | Maske Behandlung (Beschriftung · Eingabe) |
|---|---|---|
| krankheit | varchar(30) | Krankheit · Freitext, höchstens 30 Zeichen |
| behandlung | varchar(30) | Behandlungsmittel · Auswahl |
| anwendungsform | varchar(30) | Anwendungsform · Auswahl |
| menge | integer | Menge · ganze Zahl |
| mengeneinheit | varchar(30) | Mengeneinheit · Auswahl |
| konzentration | real | Konzentration (%) · Kommazahl mit Dezimalkomma, 0–100; unverändert bleibt der Wert ungerundet |
| wartezeit | smallint | Wartezeit (Tage) · ganze Zahl: Tage zwischen Behandlung und Ernte (vom Nutzer bestätigt, 12. Dezember 2026); eingeklappt unter „Weitere Arzneimittelangaben“ |
| zulassungsnummer | integer | Zulassungsnummer · ganze Zahl; eingeklappt |
| meldepflicht | boolean | Meldepflicht · nicht geprüft / Ja / Nein; eingeklappt |

Wartezeit, Zulassungsnummer und Meldepflicht werden praktisch kaum genutzt. Sie bleiben optional im zunächst eingeklappten Bereich **Weitere Arzneimittelangaben**. Die Ganzzahlentscheidung für Mengen legt noch keine Rundungsregel für das separate Feld Konzentration fest.

### Zusätzliche Felder von `fuetterung`

| Feld | PostgreSQL-Typ | Maske Fütterung (Beschriftung · Eingabe) |
|---|---|---|
| futter | varchar(30) | Futter · Auswahl |
| menge | smallint | Menge · ganze Zahl 0–32767 |
| mengeneinheit | varchar(30) | Mengeneinheit · Auswahl |
| winterfutter | boolean | Winterfutter · nicht geprüft / Ja / Nein |

### Weitere geprüfte Regeln

- `behandlung` und `fuetterung` erben die gemeinsamen Felder von `durchsicht`.
- Beide Kindtabellen haben eigene Primärschlüssel auf `id` und verwenden wie `durchsicht` die Sequenz `durchsicht_seq`.
- Nur bei `behandlung` wurden CHECK-Regeln `sanftmut <= 5` und `volksstaerke <= 5` gefunden. Eine Untergrenze ist dort nicht definiert. Die abgestimmte Frontend-Skala 1–5 gilt für alle drei Masken.
- In den vier geprüften Tabellen wurden keine Fremdschlüssel und keine benutzerdefinierten Trigger gefunden.
- Vorhandene nullable Felder nicht durch unbesprochene Schemaänderungen zu Pflichtfeldern machen.

## 8. Hinweise für die Implementierung

- PostgreSQL-Vererbung bewusst behandeln: Eine Abfrage auf `durchsicht` schließt standardmäßig Kindtabellen ein. Nur reguläre Durchsichten benötigen eine entsprechende Einschränkung, beispielsweise `ONLY`.
- Eine Behandlung oder Fütterung wird als Datensatz ihrer jeweiligen Kindtabelle gespeichert; keinen zusätzlichen separaten Durchsichtdatensatz erzeugen.
- Die Eintragsliste muss die tatsächliche Herkunftstabelle erkennen und beim Bearbeiten die passende Maske öffnen.
- Beim Aktualisieren den konkreten Tabellentyp und Primärschlüssel berücksichtigen. Keine unbeabsichtigte Änderung gleichnamiger Datensätze in anderen Vererbungstabellen.
- Bewertungsabfragen umfassen alle drei Eintragsarten, filtern aber auf den Namen und Zeitraum der aktuellen Belegung.
- Sanftmut und Volksstärke unabhängig nach dem neuesten nicht leeren Wert suchen; nicht bloß den neuesten Datensatz auswählen.
- Bestehende Werte beim Bearbeiten erhalten, insbesondere eingeklappte Angaben und nicht geänderte nullable Felder.
- Alle SQL-Zugriffe parametrisieren. Datenbankzugang und Oberfläche trennen, damit eine spätere Diktateingabe dieselbe Speicherlogik nutzen kann.
- Aktuelle Datenbankrolle, Fehlerbehandlung und Transaktionskonzept bei der Umsetzung festlegen; keine Zugangsdaten fest in den Quelltext schreiben.

## 9. Offene Details und inzwischen getroffene Entscheidungen

Erledigt: Auswahlspalten sind gelesen und angebunden; bei gleichem Bewertungsdatum entscheidet die höhere ID. Die Übersicht zeigt die letzte reguläre Durchsicht separat und fehlende Bewertungen als „nicht bewertet“. Fehlende Datumswerte werden nicht geraten. Neue Einträge und neue Völker erhalten heute als Vorgabe; bestehende leere Pflichtdaten verlangen bewusste Ergänzung. Beide Maskentypen fragen vor dem Verwerfen von Änderungen nach.

Geklärt (12. Dezember 2026): Einträge am Erstellungs- und am Auflösungstag gehören zum Volk; die Sequenzen müssen nicht korrigiert werden. Noch offen: abschließende Abstimmung von Layout, Fenstergröße und Tastaturreihenfolge. Weitere aktuelle Datenbefunde und Betriebsfragen stehen in `FORTSCHRITT.md`.

## 10. Nächster Schritt

Die vorhandene Version einschließlich Modul „Zucht & Königinnen“ mit dem Nutzer abnehmen und die verbleibenden fachlichen Fragen klären. Masken und PostgreSQL-Anbindung sind implementiert. Weitere Module bleiben einem späteren Auftrag vorbehalten.

## 11. Arbeitsauftrag für das Harness

Pflege die bestehende PySide6-Version anhand dieses Entwurfs. Die ursprüngliche Beschränkung auf Beispieldaten wurde für das Speichern aus den Masken durch die Freigabe in Abschnitt 12 ersetzt. Automatische Schreibtests bleiben auf `biene_app_test` beschränkt.

- Arbeite ausschließlich im Projektordner.
- Verwende für lokale Tests Beispieldaten. Datenbank-Schreibtests ausschließlich gegen `biene_app_test`; Schutzprüfung aus Abschnitt 13 beachten. `biene_test` ist historisch und keine verlässliche Testgrundlage.
- Keine Schemaänderungen, Migrationen oder Löschfunktionen. Speichern aus den Masken folgt Abschnitt 12; keine schreibenden Tests gegen `biene`.
- Beschränke dich auf den beschriebenen Funktionsumfang. Keine zusätzlichen Funktionen, Benutzerverwaltung oder Diktateingabe.
- Behalte die Trennung von Oberfläche, Fachregeln und vorhandenem PostgreSQL-Datenzugriff bei.
- Triff bei offenen Gestaltungsfragen einfache, reversible Entscheidungen und dokumentiere sie. Erfinde keine fachlichen Regeln.
- Teste insbesondere optionale Angaben, die getrennte Übernahme beider Bewertungswerte samt Quelldatum und die zeitliche Zuordnung wiederverwendeter Volksnamen.
- Liefere eine startbare Anwendung, eine kurze Startanleitung, die benötigten Abhängigkeiten und eine Liste verbleibender offener Punkte.

- Führe im Projektordner eine separate `FORTSCHRITT.md` und aktualisiere sie nach jedem abgeschlossenen Arbeitsschritt. Halte darin umgesetzte Funktionen, tatsächlich durchgeführte Prüfungen und deren Ergebnisse, offene Aufgaben, bekannte Fehler, getroffene Annahmen und den nächsten konkreten Schritt fest. Unterscheide implementierte von erfolgreich geprüften Funktionen.
- Lies bei der Fortsetzung der Arbeit sowohl diesen Entwurf als auch `FORTSCHRITT.md`, damit spätere Läufe am dokumentierten Stand weiterarbeiten können.
- Belasse Anforderungen in `bienen_app_entwurf.md` und den Umsetzungsstand in `FORTSCHRITT.md`. Ändere vereinbarte Anforderungen nicht eigenmächtig; dokumentiere notwendige Klärungen oder vorgeschlagene Abweichungen im Fortschrittsdokument.

### Zusätzliche Grenzen und Abschluss

- Vorhandene Arbeit erhalten: Dateien vor Änderungen inhaltlich prüfen. Keine Dateien ungeprüft überschreiben oder entfernen und keine fremden Änderungen zurücksetzen.
- Abhängigkeiten ausschließlich in einer virtuellen Umgebung im Projekt installieren. Keine globalen Installationen oder Änderungen außerhalb des Projektordners.
- Keine Veröffentlichung, kein Deployment und keine externen Dienste einrichten.
- Die Anwendung bleibt eine lokale PySide6-Desktop-Anwendung. Keine Online-Verwaltung, keine Webanwendung, keine Cloud-Anbindung, keine Synchronisierung und kein Hosting ergänzen. Die vorhandene PostgreSQL-Anbindung bleibt davon unberührt; für Tests gelten die Grenzen aus Abschnitt 13, für den Anwendungsbetrieb die Freigabe aus Abschnitt 12.
- Klarer Abschluss: Sobald die vereinbarte erste Version startet und die Kernabläufe geprüft sind, Ergebnisse und verbleibende Einschränkungen in `FORTSCHRITT.md` dokumentieren und die Arbeit beenden. Den Funktionsumfang nicht eigenständig erweitern. Bei einem nicht selbst lösbaren Hindernis den konkreten Blocker dokumentieren und rückfragen, statt den Umfang auszuweiten.

### Programmierstil und Wartbarkeit

Leitlinie: Der Code soll für einen etwas erfahrenen Programmierer ohne Spezialwissen verständlich und direkt änderbar sein. Der Nutzer soll selbst Felder, Masken und Abläufe anpassen können, ohne einen Übersetzer für die Architektur zu benötigen.

- Aussagekräftige, konsistente Namen, überschaubare Dateien und kurze, klar abgegrenzte Funktionen verwenden.
- Einfache Funktionen und Klassen bevorzugen. Keine unnötigen Abstraktionen, komplizierten Vererbungshierarchien, versteckten Automatismen oder universellen Framework-Konstruktionen einführen. Die nötige Verwendung der PySide6-Klassen bleibt selbstverständlich möglich.
- Lieber etwas unkomplizierte Wiederholung als eine schwer durchschaubare Universallösung. Gemeinsame fachliche Regeln trotzdem an einer nachvollziehbaren Stelle halten.
- Oberfläche, fachliche Regeln und Datenzugriff klar trennen, ohne dafür unnötig viele Schichten einzuführen. SQL-Abfragen gut lesbar in einem eigenen Datenzugriffsmodul halten; kein SQL direkt in Schaltflächen-Ereignissen.
- Einheitlichen Python-Stil nach PEP 8, Typangaben an Funktionsschnittstellen und automatische Formatierung verwenden.
- Zusätzliche Abhängigkeiten auf konkret benötigte Bibliotheken begrenzen; kein weiteres Framework ohne nachvollziehbaren Nutzen.
- Fehler nicht still verschlucken: verständliche Meldungen in der Oberfläche und technische Details im Protokoll vorsehen. Keine Passwörter oder sonstigen Zugangsdaten protokollieren.
- Eine kurze Orientierung zur Projektstruktur liefern: Welche Datei macht was, und wo werden Felder, Masken, Auswahlwerte und fachliche Regeln geändert?
- Fachliche Regeln unabhängig von der Oberfläche mit lokalen Beispieldaten testen.

#### Kommentare an kritischen Stellen

Kommentare auf Deutsch schreiben. Sie erklären vor allem das Warum, fachliche Annahmen und nicht offensichtliche Zusammenhänge. Leicht verständliche Anweisungen nicht lediglich in Worten wiederholen. Kommentare bei Änderungen am zugehörigen Code mitpflegen.

Insbesondere erläutern:

- **Tabellenvererbung:** Warum eine Abfrage Behandlungen und Fütterungen einschließt oder ausschließt.
- **Volkszuordnung:** Wie Volksname und Zeitraum verschiedene Belegungen desselben physischen Platzes auseinanderhalten; welche Datumsgrenzen gelten.
- **Bewertungsübernahme:** Warum Sanftmut und Volksstärke unterschiedliche Quellen und Datumsangaben haben können.
- **Leere Felder:** Warum „nicht geprüft“ beziehungsweise `NULL` nicht dasselbe wie „Nein“ beziehungsweise `false` ist.
- **Speichern und Korrigieren:** Wie die konkrete Tabelle und der Datensatz bestimmt werden und wie bei Fehlern abgebrochen beziehungsweise eine Transaktion zurückgerollt wird.

## 12. Design-Entscheidungen der ersten Version

Stand: 4. Dezember 2026. Ergänzt nach Umsetzung der ersten Version; die Anforderungen zur übergeordneten Modulauswahl und zum Menü „Module“ wurden nach Nutzerabstimmung in Abschnitt 4 ergänzt. Der Umsetzungsstand steht in `FORTSCHRITT.md`.

### Vom Nutzer festgelegt

- **Mehrere Bewertungen am selben Datum** (Abschnitt 9, Punkt 2): Es gilt der letzte Eintrag nach `id`.
- **id-Anzeige:** Die `id` bleibt im Hintergrund und wird in der Oberfläche nicht angezeigt; sie dient nur zur eindeutigen Bestimmung des Datensatzes zusammen mit der Herkunftstabelle.
- **Datum** (Abschnitt 9, Punkt 3): Das Datum ist Pflicht; Vorgabe ist der aktuelle Tag. Gilt für Durchsicht, Behandlung, Fütterung und für das Erstellungsdatum eines Volkes.
- **Ablageort:** Die Anwendung liegt im selben Ordner wie dieser Entwurf.
- **Echte Daten statt erfundener Beispieldaten:** Die Masken sollen die Daten aus der Datenbank zeigen. Umsetzung siehe „Datenbankzugriff“.

### Datenbankzugriff

- Beim Start prüft die App die Verbindung (Standard `biene` auf `localhost:5432`). Die Modulauswahl benötigt keine Fachdaten.
- Gespeichert wird getrennt davon, je Speicherung in einer eigenen Transaktion (siehe „Speichern in die Datenbank `biene`“). Die Statuszeile zeigt dauerhaft, mit welcher Datenbank gearbeitet wird und ob Speichern dorthin schreibt. Schreibende automatische Tests laufen weiterhin nie gegen `biene`.
- Im Schreib- und Nur-Lese-Modus stammt der angezeigte Name aus der beim Laden geöffneten Verbindung (`verbindung.info.dbname`).
- Zugangsdaten werden wie bei psql aus `~/.pgpass` gelesen und stehen nicht im Code. Eine andere Datenbank lässt sich über die Umgebungsvariable `BIENEN_DB` wählen; `--beispieldaten` startet mit erfundenen Beispieldaten.
- Bei einem Ladefehler bietet der Startdialog „Erneut versuchen“, „Beispieldaten verwenden“ und „Beenden“ an. Ein erneuter Versuch behält den gewählten Betriebsmodus bei. Schließen oder Escape beendet den Start. Beispieldaten erfordern eine bewusste Auswahl. `--screenshot` meldet Ladefehler ohne Dialog.
- Gelesene Auswahlquellen (Abschnitt 9, Punkt 1 – erledigt): Königin aus `koenigin.koenigin`, Mengeneinheit aus `mengeneinheit.mengeneinheit`, Stand aus `stand.kuerzel` (passt zu `volk.stand`). Die Spalten von `durchsicht`, `behandlung` und `fuetterung` entsprechen Abschnitt 7.
- Reguläre Durchsichten werden mit `FROM ONLY durchsicht` gelesen, Behandlungen und Fütterungen aus ihren eigenen Tabellen; eindeutig ist ein Eintrag nur über Tabelle + `id`.

### Speichern in die Datenbank `biene` (vom Nutzer freigegeben)

- **Vom Nutzer festgelegt (4. Dezember 2026):** „Ich möchte die Änderungen in der Maske auch in die Datenbank schreiben.“ Speichern in den Masken schreibt seitdem in `biene`. Diese Freigabe ersetzt für das Speichern aus den Masken die ursprüngliche, inzwischen abgelöste Grenze „keine Datenänderungen“ des ersten Arbeitsauftrags; Schemaänderungen, Migrationen und Löschen bleiben ausgeschlossen.
- Vor der Umstellung wurde eine vollständige Sicherung angelegt: `sicherungen/biene_vor_schreibzugriff_2026-12-04.dump` (pg_dump, 31 Tabellen).
- `--nur-lesen` schaltet zurück auf eine reine Arbeitskopie; `BIENEN_DB` wählt eine andere Datenbank, z. B. die Testkopie.
- Getestet wird schreibend weiterhin ausschließlich gegen die Testkopie `biene_app_test`, die am 4. Dezember 2026 per `pg_dump` aus `biene` angelegt wurde (`biene` dabei nur gelesen). Die Tests räumen ihre Datensätze wieder auf.
- Jede Speicherung ist eine Transaktion. Neue Einträge nur in die Tabelle ihrer Art, Änderungen mit `UPDATE ONLY <tabelle> … WHERE id = …` und Prüfung auf genau einen Datensatz, sonst ROLLBACK. Leere Felder werden als `NULL` gespeichert, nicht als `false`.
- Neue ids: Die Anwendung holt `nextval` aus `volk_seq` bzw. `durchsicht_seq`, bis die id in der ganzen Tabellenfamilie frei ist (siehe Befund unten). Schema und Sequenzdefinition bleiben unverändert. `nextval` erhöht den Sequenzzähler; diese Zählerfortschritte werden auch bei einem Rollback nicht zurückgenommen.

### Historische Befunde in den Daten von `biene` (damaliger Bericht; nicht erneut geprüft)

- `volk_seq` steht bei 21, die größte `volk.id` ist 27; `durchsicht_seq` steht bei 530, die größte id ist 537. Ein normales Anlegen würde bei `volk` am Primärschlüssel scheitern; bei Behandlung/Fütterung entstünde eine id, die es in `durchsicht` schon gibt (zulässig, siehe unten). **Vom Nutzer entschieden (12. Dezember 2026):** Die Zähler sollen nur doppelte ids verhindern; zurückliegende Stände und Lücken (z. B. nach dem Löschen) sind egal und werden nicht korrigiert. Die App sucht beim Anlegen eine freie id.

- 65 reguläre Durchsichten haben dieselbe `id` wie eine Behandlung, 64 davon mit gleichem Datum und Volk. **Vom Nutzer geklärt (12. Dezember 2026):** Gleiche ids sind zulässig, weil `behandlung` in PostgreSQL von `durchsicht` erbt und jede Tabelle ihren eigenen Primärschlüssel hat; eindeutig ist ein Eintrag über Tabelle + id. Die Anwendung liest, zeigt und ändert beide getrennt (`ONLY`). Für neue Einträge vergibt sie dennoch eine in allen drei Tabellen freie id (vorläufige, umkehrbare Entscheidung).
- Volk 11 hat den Stand „DrdB“, der in der Tabelle `stand` fehlt (vorhanden: GarE, DrsB, zuHa). Der Wert bleibt beim Bearbeiten erhalten.

### Vorläufig gewählt (einfach, umkehrbar, noch zu bestätigen)

- **Datumsgrenzen einer Belegung** (vom Nutzer bestätigt, 12. Dezember 2026): Ein Eintrag gehört zur Belegung, wenn `erstellt <= datum <= aufgeloest` – Einträge am Erstellungs- und am Auflösungstag gehören noch zum Volk; offenes Ende bei aktivem Volk.
- **Altdaten ohne Datum:** Einträge ohne Datum und Völker ohne Erstellungsdatum werden keiner Belegung zugeordnet; die Übersicht zeigt dann „Erstellungsdatum fehlt“ statt geratener Werte.
- **Völkerübersicht** (Abschnitt 9, Punkt 4): Tabelle mit den Spalten Volk, Stand, Sanftmut, Volksstärke, Letzte Durchsicht, Königin. Bewertungen erscheinen als „Wert (Datum)“ in einer Zelle, damit Wert und Quelldatum zusammenbleiben; ohne Bewertung steht „nicht bewertet“. Die letzte reguläre Durchsicht steht in einer eigenen Spalte.
- **Bedienung:** Unter der Übersicht die Schaltflächen Durchsicht, Behandlung, Fütterung, Einträge und Volk bearbeiten; oben „Neues Volk“. Hauptfenster etwa 1000 × 600 Pixel.
- **Parallele Module:** Umgesetzt als Reiter in einem Fenster (nicht als getrennte Fenster); je Modul höchstens ein Reiter. Alle Module teilen dieselbe Datenquelle im Arbeitsspeicher; Schreibvorgänge öffnen jeweils eine eigene Datenbankverbindung. Getrennte Fenster nebeneinander wären eine mögliche spätere Erweiterung.
- **Eintragsmasken:** Eine gemeinsame Gruppe „Beobachtungen und Bewertung“ mit den geerbten Feldern, darunter die Zusatzfelder der jeweiligen Art. Ja/Nein-Felder als Auswahl „nicht geprüft / Ja / Nein“, Bewertungen als Auswahl „nicht bewertet / 1–5“.
- **Letzte Bewertung übernehmen:** Zeigt neben der Schaltfläche, aus welchem Datum Sanftmut und Volksstärke übernommen wurden. Beim Bearbeiten wird der gerade geöffnete Eintrag nicht als eigene Quelle verwendet.
- **Ungespeicherte Änderungen** (Abschnitt 9, Punkt 6): Beim Schließen einer Maske mit geänderten Angaben erscheint eine Rückfrage.
- **Krankheit:** Freitext mit höchstens 30 Zeichen, da keine feste Auswahlliste vereinbart ist.
- **Konzentration** (Abschnitt 9, Punkt 5): Kommazahl in Prozent (0–100); ein unveränderter Wert wird beim Speichern nicht gerundet. **Vom Nutzer (12. Dezember 2026):** Organische Säuren werden in unterschiedlichen Konzentrationen verwendet (z. B. Ameisensäure 60 % oder 85 %, Oxalsäure 3,5 %). Dafür ist die vorhandene Spalte `behandlung.konzentration` vorgesehen; keine Schemaänderung nötig. Das Behandlungsmittel wird ohne Konzentration benannt („Oxalsäure“), die Konzentration steht im eigenen Feld. Einheit Prozent vom Nutzer bestätigt (12. Dezember 2026).
- **Stand-Auswahl:** Aus `stand.kuerzel` (bei Beispieldaten aus den vorhandenen Werten von `volk.stand`).
- **Plausibilität:** Ein Auflösungsdatum vor dem Erstellungsdatum wird nicht gespeichert.
- **Volk auflösen:** Erfolgt über das Feld „Aufgelöst“ in der Volkmaske; das Volk verschwindet danach aus der Übersicht.

### Weiterhin offen

- Datenbankrolle für eine spätere Weitergabe.
- Klärung der oben genannten Datenbefunde.
- Tastaturreihenfolge und endgültige Fenstergröße.

## 13. Ergänzungen nach erneuter Prüfung (4. Dezember 2026)

### Arbeiten mit Navicat (vereinbarter Ablauf)

- Vor manuellen Änderungen in Navicat die Bienen-App vollständig beenden.
- Änderungen an Daten oder Auswahlwerten in Navicat durchführen und abschließen.
- Danach die Bienen-App neu starten. Daten und Auswahllisten werden bei Bedarf neu geladen.
- App und Navicat werden nicht gleichzeitig zum Bearbeiten verwendet. Eine zusätzliche Konfliktprüfung oder eine Funktion „Daten neu laden“ ist für diesen vereinbarten Ablauf vorerst nicht erforderlich.

### Schutz der automatischen Schreibtests

- Schreibtests sind ausschließlich für die ausdrücklich angegebene Datenbank `biene_app_test` zugelassen. `biene`, die historische `biene_test`, andere Namen und Verbindungen ohne expliziten Datenbanknamen werden vor dem ersten Verbindungsversuch abgelehnt.
- Die Prüfung verwendet den PostgreSQL-Verbindungsparser von psycopg. Sie berücksichtigt Anführungszeichen, PostgreSQL-URLs und mehrfach angegebene Parameter; anschließend werden die Angaben normalisiert.
- Die Prüfung ist eine explizite Fehlerprüfung statt eines `assert` und bleibt daher auch bei Python-Optimierung (`-O`) wirksam.
- `BIENEN_TEST_DB` darf Host, Port und Zugang der Testkopie konfigurieren, aber keinen anderen Datenbanknamen. Die Schutzprüfung betrifft nur automatische Schreibtests; das freigegebene Speichern der Anwendung in `biene` bleibt unverändert.

## 14. Modul „Zucht & Königinnen“

Vom Nutzer beauftragt am 12. Dezember 2026: „Die Tabellen Zuchtserie und Königin als nächsten Menüpunkt im Hauptmenü integrieren.“ Umfang (vom Builder entschieden, da keine Antwort; umkehrbar): anzeigen, anlegen und bearbeiten wie im Modul „Völker & Durchsichten“, kein Löschen. Speichern schreibt wie die übrigen Masken in die Datenbank (Freigabe Abschnitt 12); mit `--nur-lesen` nur in die Arbeitskopie. Vor der Umstellung wurde eine neue Sicherung angelegt: `sicherungen/biene_vor_zucht_2026-12-12.dump` (31 Tabellen).

### Aufbau

- Modulauswahl: Schaltfläche **Zucht & Königinnen** (Name vom Nutzer gewünscht); Menü „Module“: **Zucht & Königinnen** (Strg/⌘+2). Das Modul öffnet sich als eigener Reiter neben den anderen Modulen.
- Zwei Unterseiten: **Zuchtserien** (neueste zuerst; Spalte „Zellen“ = angesetzt / gepflegt / geschlüpft) und **Königinnen** (neuester Jahrgang zuerst, Häkchen „Nur aktive Königinnen“, voreingestellt an).
- Je Unterseite: „Neue …“ oben rechts, „… bearbeiten“ unten (oder Doppelklick). Die `id` wird nicht angezeigt.

### Geprüfte Felder `zuchtserie` (gelesen am 12. Dezember 2026)

Nur `id` ist `NOT NULL` (Primärschlüssel, Sequenz `zuchtserie_seq`). Keine Fremdschlüssel, keine Kindtabellen.

| Feld | PostgreSQL-Typ | Maske (Beschriftung · Eingabe) |
|---|---|---|
| id | integer; `zuchtserie_seq` | nicht angezeigt; die App wählt die nächste freie id |
| zuchtserie | varchar(30) | Serie · Freitext, Pflicht; bei Neuanlage automatische Nummer je Name |
| datum | date | Umlarvdatum · Pflicht, bei Neuanlage heute; 01.01.1900 bis 31.12.2100 einschließlich. Berechnete Folgetermine dürfen ins Jahr 2101 fallen. |
| rasse | varchar(30) | Rasse · Auswahl aus vorhandenen Werten (`koenigin.rasse`, `zuchtserie.rasse`) |
| zuechter | varchar(4) | Züchter · Auswahl aus `zuechter.kuerzel` |
| zuchtstoff | varchar(30) | Zuchtstoff · Freitext (Volk oder gekaufter Zuchtstoff) |
| pflegevolk | varchar(30) | Pflegevolk · Auswahl aus den Volksnamen |
| angesetzt, gepflegt, geschluepft | smallint | ganze Zahl 0–32767, optional |
| verschulen, schlupf | date | nur Anzeige; **von der Datenbank berechnet** |
| memo | text | Notiz · Freitext |

**Trigger `trg_setze_zucht_daten`** (BEFORE INSERT OR UPDATE, Funktion `setze_zuchttermine()`): Verschulen = Datum + 5 Tage; Schlupf = Datum + 11 Tage bei Buckfast, sonst + 12 Tage; ohne Datum oder Rasse beide leer. Er rechnet bei **jedem** Speichern neu. Die App schreibt diese beiden Felder deshalb nie selbst, zeigt die zu erwartenden Termine in der Maske an und übernimmt nach dem Speichern die Werte der Datenbank. Weichen gespeicherte Termine einer alten Serie von der Berechnung ab, warnt die Maske vor dem Speichern, dass sie ersetzt werden. Für die Arbeitskopie bildet `regeln.zuchttermine` den Trigger nach.

### Nummerierung neuer Zuchtserien (12. Dezember 2026)

Beim Verlassen des Feldes „Serie“ oder beim direkten Speichern ergänzt die Maske die höchste vorhandene Nummer für den eingegebenen Namen plus eins, mindestens zweistellig ab `01`. Groß- und Kleinschreibung spielen beim Vergleich keine Rolle. `Buckfast 03` und `Carnica 03` gehören zu getrennten Reihen. Eine angehängte Jahreszahl nach einem Leerzeichen (1900–2099) zählt zum Namen: `Buckfast 2026` ergibt zunächst `Buckfast 2026-01`.

Andere Eingaben mit einer Dezimalziffer am Ende gelten als manuell nummeriert. Ein leeres Feld zeigt nur einen Hinweis zur nächsten rein numerischen Serie. Passt der Zusatz nicht vollständig ins Feld, bleibt der eingegebene Name erhalten. Beim Bearbeiten bestehender Serien gibt es keine automatische Ergänzung.

### Automatische Terminvorschau und Schaltfläche „Berechnen“ (12. Dezember 2026)

Bei Änderungen an Datum oder Rasse aktualisiert die Maske sofort die Vorschau. **Berechnen** fügt die Planzeile erstmals oben in die Notiz ein. Ist sie bereits vorhanden, wird sie automatisch mit der Vorschau aktualisiert, auch nach erneutem Öffnen. Ohne Änderung der Eingaben ergibt sich derselbe Plan.

Als Plan gilt nur eine vollständige erste Zeile im unten gezeigten Format. Freier Text, auch mit dem Anfang „Umlarven am “, sowie Einrückungen und Leerzeilen bleiben erhalten. Fehlt Datum oder Rasse, entfällt die Planzeile; bei erneuter Auswahl im selben Dialog erscheint sie wieder. Das Öffnen allein ändert keine Notiz. Beim ausdrücklichen Speichern gleicht die Maske auch eine bereits veraltete Planzeile ab.

In der Maske Zuchtserie berechnet **Berechnen** aus Datum (= Umlarven) und Rasse die folgenden Termine und schreibt sie als erste Zeile in die Notiz, z. B. „Umlarven am 11.05.2026. Käfigen am 16.05.2026. Zellen umsetzen ab 22.05.2026. Schlupf am 23.05.2026.“ Erneutes Berechnen ersetzt nur diese Zeile; übriger Notiztext bleibt erhalten. Das Umsetzen der Zellen hat keine eigene Spalte und steht daher nur in der Notiz.

| Termin ab Umlarven | Buckfast | Carnica |
|---|---|---|
| Käfigen (= Verschulen) | + 5 Tage | + 5 Tage |
| Zellen umsetzen ab | + 10 Tage | + 11 Tage |
| Schlupf der Königinnen | + 11 Tage | + 12 Tage |

Quelle: Rust-Programm „queen“ des Nutzers (Buckfast-Logik); für Carnica laut Nutzer Umsetzen und Schlupf je 1 Tag später. Umgesetzt in Python (`regeln.zuchtplan`). Andere Rassen werden wie Carnica behandelt, wie im Datenbank-Trigger. Käfigen und Schlupf stimmen mit dem Trigger überein; gespeichert werden diese beiden Spalten weiterhin von der Datenbank.

### Geprüfte Felder `koenigin` (gelesen am 12. Dezember 2026)

Nur `id` ist `NOT NULL` (Primärschlüssel, Sequenz `koenigin_seq`). `status` hat die Vorgabe `'aktiv'`. Keine Fremdschlüssel, keine Trigger, keine Kindtabellen.

| Feld | PostgreSQL-Typ | Maske (Beschriftung · Eingabe) |
|---|---|---|
| id | integer; `koenigin_seq` | nicht angezeigt; die App wählt die nächste freie id |
| koenigin | varchar(30) | Name · Freitext, Pflicht; **nach Anlage gesperrt** |
| jahr | varchar(4) | Jahr · vierstellig oder leer |
| status | varchar | Status · Auswahl aktiv / inaktiv; bei Neuanlage „aktiv“ |
| rasse | varchar(30) | Rasse · Auswahl aus vorhandenen Werten |
| generation | integer | Generation · ganze Zahl |
| stamm, linie | varchar(30) | Freitext |
| zeichnung | varchar(30) | Zeichnung · Auswahl aus vorhandenen Farben |
| nummer | smallint | Plättchennummer · ganze Zahl 0–32767 |
| volk | varchar(30) | Volk · Auswahl aus den Volksnamen |
| schlupftag, eiablage | date | optionales Datum (Häkchen) |
| art_paarung | varchar(30) | Art der Paarung · Auswahl aus `paarung.art` |
| belegstelle | varchar(30) | Freitext |
| zuechter | varchar(4) | Züchter · Auswahl aus `zuechter.kuerzel` |
| bemerkungen | text | Freitext |

### Entscheidungen (vorläufig, umkehrbar)

- **Name der Königin nach Anlage gesperrt:** `volk.koenigin` verweist über den Namen auf die Königin. Eine Umbenennung würde diese Zuordnung stillschweigend lösen. Umbenennen nur bewusst über Navicat.
- **Pflichtangaben:** Königin – Name. Zuchtserie – Bezeichnung und Datum (ohne Datum keine Terminberechnung). Sonst alles optional.
- **Keine Prüfung auf doppelte Königinnennamen**, da in den Daten bereits gleichnamige Datensätze vorkommen und ihre Bedeutung offen ist.
- **Art der Paarung:** `paarung.art` ist char(30) und mit Leerzeichen aufgefüllt; einige Werte in `koenigin.art_paarung` ebenfalls. Die App entfernt diese Leerzeichen beim Lesen; beim nächsten Speichern einer solchen Königin wird der Wert ohne Leerzeichen geschrieben.
- **Freie ids:** `koenigin_seq` (23) und `zuchtserie_seq` (9) liegen hinter den größten ids (68 bzw. 18). Wie bei Völkern und Einträgen sucht die App per `nextval` eine freie id; Sequenzen und Schema bleiben unverändert.
- **Keine Synchronisierung** zwischen `koenigin.volk` (wo die Königin sitzt) und `volk.koenigin` (zugeordnete Königin). Beide werden unabhängig gepflegt.
- Neue Rassen, Zeichnungsfarben, Paarungsarten und Züchter werden über Navicat gepflegt; danach die App neu starten.

## 15. Modul „Ernte, Schleudern&Abfüllen“

Vom Nutzer gewünscht am 12. Dezember 2026: „einen Button ‚Ernte & Abfüllen‘ mit der Pflege der gleichnamigen Tabellen ins Hauptmenü einfügen“. Umfang wie bei „Zucht & Königinnen“: anzeigen, anlegen, bearbeiten, kein Löschen. Speichern schreibt in die Datenbank (Freigabe Abschnitt 12); mit `--nur-lesen` nur in die Arbeitskopie. Vorher angelegte Sicherung: `sicherungen/biene_vor_ernte_2026-12-12.dump` (31 Tabellen).

- Modulauswahl und Menü „Module“: **Ernte, Schleudern&Abfüllen** (Strg/⌘+3).
- Drei Unterseiten **Ernte**, **Schleuderung** und **Abfüllung**, jeweils neueste zuerst; „Neue …“ oben rechts, „… bearbeiten“ unten oder Doppelklick.

### Geprüfte Felder `ernte` (gelesen am 12. Dezember 2026)

Nur `id` ist `NOT NULL` (Primärschlüssel). Keine Fremdschlüssel, keine Trigger. Ursprünglich ohne Sequenz; seit 12. Dezember 2026 Sequenz `ernte_seq` (siehe unten).

| Feld | PostgreSQL-Typ | Maske (Beschriftung · Eingabe) |
|---|---|---|
| id | integer; `ernte_seq` (Vorgabewert `nextval('ernte_seq')`) | nicht angezeigt; die App wählt die nächste freie id aus `ernte_seq` |
| datum | date | Datum · Pflicht, bei Neuanlage heute |
| volk | char(30) | Volk · Auswahl aus den Volksnamen |
| honigsorte | char(30) | Honigsorte · Auswahl (Tabelle `honigsorte` plus vorhandene Werte in `ernte`) |
| menge | integer | Menge · ganze Zahl |
| einheit | char(20) | Einheit · Auswahl (Tabelle `mengeneinheit` plus vorhandene Werte); bei Neuanlage „kg“ vorgeschlagen |

### Geprüfte Felder `schleuderung` (12. Dezember 2026)

Erweiterung auf Nutzerwunsch. Vorherige Sicherung: `sicherungen/biene_vor_schleuderung_2026-12-12.dump`. Nur `id` ist in PostgreSQL `NOT NULL`.

| Feld | PostgreSQL-Typ | Maske |
|---|---|---|
| id | integer; `schleuderung_seq` | nächste freie ID, nicht angezeigt |
| datum | date | Pflicht, bei Neuanlage heute |
| stand | char(30) | Standkürzel plus vorhandene Werte aus `schleuderung`, auch Kombinationen |
| honigsorte | char(30) | Tabelle `honigsorte` plus vorhandene Sorten aus `schleuderung` |
| charge | char(10) | Freitext, maximal 10 Zeichen |
| menge | smallint | Ganze Zahl 0–32767, keine Einheitenspalte |
| wassergehalt | real | Prozent mit Dezimalkomma wie bei Abfüllungen |
| memo | text | Notiz |

### Geprüfte Felder `abfuellung` (gelesen am 12. Dezember 2026)

Nur `id` ist `NOT NULL` (Primärschlüssel, Sequenz `abfuellung_seq`). Keine Fremdschlüssel, keine Trigger.

| Feld | PostgreSQL-Typ | Maske (Beschriftung · Eingabe) |
|---|---|---|
| id | integer; `abfuellung_seq` | nicht angezeigt; die App wählt die nächste freie id |
| datum | date | Datum · Pflicht, bei Neuanlage heute |
| charge | char(10) | Charge · Freitext (in den Daten römische Zahlen) |
| honigsorte | char(30) | Honigsorte · Auswahl (Tabelle `honigsorte` plus vorhandene Werte in `abfuellung`) |
| honigbehaelter | char(30) | Behälter · Auswahl (Tabelle `behaelter` plus vorhandene Werte) |
| anzahl | smallint | Anzahl · ganze Zahl 0–32767 |
| wassergehalt | real | Wassergehalt (%) · Kommazahl mit Dezimalkomma; unverändert ungerundet |

### Entscheidungen (vorläufig, umkehrbar)

- **char(n)-Spalten:** PostgreSQL füllt sie mit Leerzeichen auf. Die App liest sie ohne diese Leerzeichen; beim Speichern füllt PostgreSQL wieder auf, der gespeicherte Wert bleibt gleich.
- **Honigsorten getrennt je Tabelle:** Die Tabelle `honigsorte` ist leer, und die Daten benennen die Sorten verschieden (Ernte: „Früh“, „Sommer“; Schleuderung und Abfüllung: „Frühtracht“, „Sommertracht“). Jede Maske bietet deshalb die Tabelle `honigsorte` plus die in ihrer eigenen Tabelle vorhandenen Werte an. Neue Sorten in der Tabelle `honigsorte` über Navicat anlegen; dann erscheinen sie nach Neustart in allen drei Masken.
- **Sequenz `ernte_seq`** (Vorschlag des Nutzers, von ihm ausdrücklich erlaubt; am 12. Dezember 2026 angelegt; erste Strukturänderung an `biene`): erst in `biene_app_test`, dann in `biene`, vorher Sicherung `sicherungen/biene_vor_ernte_seq_2026-12-12.dump`. Gestartet bei der größten id (45), `OWNED BY ernte.id`, Vorgabewert der Spalte `id`. Vorhandene Daten unverändert. Rückgängig: `ALTER TABLE ernte ALTER COLUMN id DROP DEFAULT; DROP SEQUENCE ernte_seq;` – danach kann die App keine Ernten mehr anlegen, bis der frühere Weg (größte id + 1) wieder eingebaut ist. Eine neu angelegte Testkopie (`pg_dump` von `biene`) enthält die Sequenz automatisch.
- **Freie ids:** `ernte_seq` und `abfuellung_seq` (1, größte id 25) – wie bei den anderen Tabellen sucht die App per `nextval` eine freie id.
- **Pflichtangabe:** nur das Datum (wie bei Durchsichten). Wassergehalt wird als Prozent angezeigt (Annahme aus den Werten 17,6 und 19,5).
- Neue Behälter, Einheiten und Honigsorten werden über Navicat gepflegt; danach die App neu starten.

## 16. Modul „Gewichte“

Vierte Schaltfläche und Menü „Module“ (Strg/⌘+4). Die Liste zeigt die neuesten Messungen zuerst, bei gleichem Zeitpunkt die höhere ID zuerst. Der Filter enthält die Volksnamen aus `public.gewichte`. Beim Anlegen wird ein gefiltertes Volk vorbelegt. Nach dem Speichern bleibt die Messung ausgewählt. Kein Löschen.

| Feld | PostgreSQL-Typ | Maske |
|---|---|---|
| id | integer | `nextval('public.gewichte_seq')` wie beim Spaltenstandard für externe Einträge, nicht angezeigt |
| datum | timestamp(6) ohne Zeitzone | Pflicht, Datum und Uhrzeit mit Sekunden, bei Neuanlage jetzt; vorhandene Mikrosekunden bleiben erhalten |
| volk | varchar(30) | Pflicht, Volksauswahl; historische Namen bleiben erhalten |
| gewicht | real | Pflicht, ab 0, Dezimalkomma |
| einheit | varchar(30) | Freitext, bei Neuanlage `kg` |

## 17. Datenzugriff bei Bedarf · 13. Dezember 2026

`main.py` öffnet einen Pool mit einer bis vier Verbindungen und liest den Namen aus der offenen Verbindung. Beim Beenden schließt die App den Pool. Die Oberfläche verwendet das Protokoll `Datenquelle` mit Dataclasses und Listen. `DatenbankLeser` fragt `public` gezielt ab; `DatenbankDatenquelle` ergänzt Transaktionen. Der frühere Vollabruf ist ausschließlich Referenz für Tests.

Die Modulkonstruktoren erstellen nur Widgets. Listenabfragen laufen in Qt-Workern. Die Oberfläche übernimmt das Ergebnis im GUI-Thread nur, wenn die Anfragenummer noch aktuell ist. Formulare lesen den einzelnen Datensatz anhand seiner ID, bei Einträgen zusätzlich anhand der Art. Nach dem Commit liest die betroffene Ansicht neu, einschließlich der vom Trigger berechneten Zuchttermine. Bei Fehlern bleiben die Eingaben erhalten.

- Gewichte: Volk und Kalenderjahr, `datum DESC NULLS LAST, id DESC`, 100 Zeilen plus eine zur Prüfung der Folgeseite. Nach einer Korrektur bestimmt der Rang der Messung die Seite.
- Völker: eine Abfrage für aktive Belegungen, eine für bis zu drei Quellen pro Volk. `ONLY` trennt die Tabellen. Nur reguläre Durchsichten zählen für das letzte Durchsichtsdatum. Beide Bewertungen berücksichtigen unabhängig alle drei Arten. Die Eintragslisten filtern beide Grenztage einschließlich.
- Zucht und Honigverarbeitung: nur den gewählten Unterreiter abfragen. Die Königinnenansicht berücksichtigt den Aktivfilter. Ernte, Schleuderung und Abfüllung filtern separat nach Jahr oder fehlendem Datum.
- `Sitzung` verwendet `default_transaction_read_only=on`. Geänderte Zeilen ersetzen ihre Originale nach Tabelle und ID. Neue Zeilen erhalten negative lokale IDs ohne `nextval`. Bei Gewichten erweitert sich das Abfragefenster um höchstens die Zahl der lokalen Änderungen. `BeispielDatenquelle` arbeitet ohne Verbindung.

Siehe [Datenzugriff.md](Datenzugriff.md) und [todo.md](todo.md).

## 18. Alle Ansichten automatisch aufnehmen

Mit `--screenshot-alle ZIELORDNER` nimmt die App ohne Benutzereingaben das Startfenster, alle Module und Unterreiter sowie das geöffnete Menü und die Eingabedialoge nacheinander auf. Jede Ansicht erhält eine eigene, eindeutig benannte PNG-Datei. Die App zeichnet das Menü über das Hauptfenster und nimmt Dialoge als eigene Fenster auf. Für die Bearbeitung verwendet sie vorhandene Datensätze der jeweiligen Ansicht.

Vor jeder Aufnahme wartet die App, bis die Daten der aktuellen Ansicht geladen sind und Qt die Ansicht gezeichnet hat. Dialoge schließt sie ohne Speichern. Nach der letzten Aufnahme beendet sie sich. Der bestehende Schalter `--screenshot DATEI.png` bleibt unverändert.

Zur Abnahme mit `--beispieldaten` prüfen, ob alle erwarteten PNG-Dateien vorliegen, die richtigen Ansichten zeigen und die App selbstständig endet. Siehe [Abschnitt 5 der Aufgabenliste](todo.md#5-alle-ansichten-automatisch-aufnehmen).
