"""Wiederverwendbare Eingabefelder, die leere Werte (NULL) korrekt behandeln.

Jedes Feld hat ``wert()`` und ``setze_wert(...)``. ``None`` bedeutet immer
"nicht angegeben" und wird auch so gespeichert.
"""

from __future__ import annotations

from datetime import date

from PySide6.QtCore import QDate, QLocale, QRegularExpression
from PySide6.QtGui import QDoubleValidator, QIntValidator, QRegularExpressionValidator
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDateEdit, QHBoxLayout,
                               QLineEdit, QWidget)

class EingabeFehler(ValueError):
    """Ungültige Eingabe, die als verständliche Meldung angezeigt wird."""


LEER_TEXT = "– nicht angegeben –"


def _qdate(d: date) -> QDate:
    return QDate(d.year, d.month, d.day)


def _pydate(q: QDate) -> date:
    return date(q.year(), q.month(), q.day())


class JaNeinFeld(QComboBox):
    """Ja / Nein / nicht geprüft.

    Leere Felder: "nicht geprüft" (None) ist nicht dasselbe wie "Nein"
    (False). Eine einfache Checkbox kennt nur zwei Zustände und würde aus
    einem leeren Datenbankwert beim Speichern versehentlich ``false`` machen.
    """

    def __init__(self) -> None:
        super().__init__()
        self.addItem("nicht geprüft", None)
        self.addItem("Ja", True)
        self.addItem("Nein", False)

    def wert(self) -> bool | None:
        return self.currentData()

    def setze_wert(self, wert: bool | None) -> None:
        self.setCurrentIndex({None: 0, True: 1, False: 2}[wert])


class BewertungsFeld(QComboBox):
    """Skala 1–5 (5 = am sanftmütigsten bzw. am stärksten), leer = nicht bewertet."""

    def __init__(self) -> None:
        super().__init__()
        self.addItem("nicht bewertet", None)
        for zahl in range(1, 6):
            self.addItem(str(zahl), zahl)

    def wert(self) -> int | None:
        return self.currentData()

    def setze_wert(self, wert: int | None) -> None:
        index = self.findData(wert)
        if index < 0:
            # Alter Datenbankwert außerhalb der Skala: sichtbar erhalten statt verlieren.
            self.addItem(f"{wert} (außerhalb 1–5)", wert)
            index = self.count() - 1
        self.setCurrentIndex(index)


class AuswahlFeld(QComboBox):
    """Feste Auswahlliste ohne freie Eingabe (neue Werte über Navicat).

    Ein gespeicherter Wert, der nicht in der Liste steht, wird beim
    Bearbeiten trotzdem angezeigt und unverändert erhalten.
    """

    def __init__(self, werte: list[str]) -> None:
        super().__init__()
        self.addItem(LEER_TEXT, None)
        for w in werte:
            self.addItem(w, w)

    def wert(self) -> str | None:
        return self.currentData()

    def setze_wert(self, wert: str | None) -> None:
        index = self.findData(wert)
        if index < 0:
            self.addItem(wert, wert)
            index = self.count() - 1
        self.setCurrentIndex(index)


class TextFeld(QLineEdit):
    """Freitext; leerer Text wird als None gespeichert."""

    def __init__(self, max_laenge: int | None = None) -> None:
        super().__init__()
        if max_laenge:
            self.setMaxLength(max_laenge)

    def wert(self) -> str | None:
        text = self.text().strip()
        return text or None

    def setze_wert(self, wert: str | None) -> None:
        self.setText(wert or "")


class GanzzahlFeld(QLineEdit):
    """Ganze Zahl oder leer; unveränderte Altwerte bleiben erhalten.

    Auch ein negativer Altwert muss beim Öffnen einer Maske lesbar sein.
    Neue und geänderte Eingaben unterliegen weiterhin dem gültigen Bereich.
    """

    def __init__(self, maximum: int = 2_147_483_647) -> None:
        super().__init__()
        self.setValidator(QIntValidator(0, maximum, self))
        self.setPlaceholderText("leer")
        self._original_wert: int | None = None
        self._original_text = ""

    def wert(self) -> int | None:
        text = self.text().strip()
        if text == self._original_text:
            return self._original_wert
        if not text:
            return None
        # Qt erlaubt beim Tippen Zwischenstände, etwa eine zu große Zahl.
        # Erst beim Speichern muss der Inhalt vollständig gültig sein.
        if not self.hasAcceptableInput():
            raise EingabeFehler(
                f"Bitte eine ganze Zahl zwischen 0 und {self.validator().top()} eingeben.")
        wert, gueltig = self.validator().locale().toInt(text)
        if not gueltig:
            raise EingabeFehler("Bitte eine gültige ganze Zahl eingeben.")
        return wert

    def setze_wert(self, wert: int | None) -> None:
        self._original_wert = wert
        self._original_text = "" if wert is None else str(wert)
        self.setText(self._original_text)


class JahrFeld(QLineEdit):
    """Jahr als vierstelliger Text oder leer (``koenigin.jahr`` ist varchar(4)).

    Ein gespeicherter Altwert in anderer Form bleibt unverändert erhalten,
    solange er nicht angefasst wird.
    """

    def __init__(self) -> None:
        super().__init__()
        self.setValidator(QRegularExpressionValidator(QRegularExpression(r"\d{0,4}"), self))
        self.setPlaceholderText("leer")
        self.setMaximumWidth(80)
        self._original = None

    def wert(self) -> str | None:
        # Auch Leerzeichen eines unveränderten Altwerts erhalten.
        if self._original is not None and self.text() == self._original:
            return self._original
        text = self.text().strip()
        if not text:
            return None
        if len(text) != 4 or not text.isdigit():
            raise EingabeFehler("Das Jahr bitte vierstellig angeben, z. B. 2026.")
        return text

    def setze_wert(self, wert: str | None) -> None:
        self._original = wert
        self.setText(wert or "")


class KommazahlFeld(QLineEdit):
    """Kommazahl oder leer (z. B. Konzentration oder Wassergehalt in Prozent).

    ``maximum`` begrenzt die Eingabe, z. B. 100 für Prozentangaben.

    Bestehende Werte beim Bearbeiten erhalten: Wird der Text nicht
    angefasst, wird der ursprüngliche Wert unverändert zurückgegeben, damit
    keine Rundung durch die Anzeige entsteht. Eine Rundungsregel ist bewusst
    noch nicht festgelegt.
    """

    def __init__(self, maximum: float = 1e9, bezeichnung: str = "Zahl") -> None:
        super().__init__()
        self._maximum = maximum
        self._bezeichnung = bezeichnung
        validator = QDoubleValidator(0.0, maximum, 6, self)
        validator.setNotation(QDoubleValidator.StandardNotation)
        # Anzeige und Eingabe verwenden dieselbe deutsche Dezimalschreibweise.
        locale = QLocale(QLocale.German, QLocale.Germany)
        locale.setNumberOptions(QLocale.RejectGroupSeparator)
        validator.setLocale(locale)
        self.setValidator(validator)
        self.setPlaceholderText("leer")
        self._original_wert: float | None = None
        self._original_text = ""

    def wert(self) -> float | None:
        text = self.text().strip()
        if text == self._original_text:
            return self._original_wert
        if not text:
            return None
        if not self.hasAcceptableInput():
            raise EingabeFehler(
                f"Bitte als {self._bezeichnung} eine Zahl zwischen 0 und "
                f"{self._maximum:.0f} mit höchstens sechs Nachkommastellen eingeben.")
        wert, gueltig = self.validator().locale().toDouble(text)
        if not gueltig:
            raise EingabeFehler(f"Bitte als {self._bezeichnung} eine gültige Zahl eingeben.")
        return wert

    def setze_wert(self, wert: float | None) -> None:
        self._original_wert = wert
        self._original_text = "" if wert is None else f"{wert:g}".replace(".", ",")
        self.setText(self._original_text)


class DatumFeld(QDateEdit):
    """Datum mit Kalender, standardmäßig heute."""

    def __init__(self) -> None:
        super().__init__()
        # Das Mindestdatum dient nur als sichtbarer Leerzustand für Altdaten.
        # Fehlende Daten beim Laden niemals durch das heutige Datum ersetzen.
        self.setMinimumDate(QDate(1, 1, 1))
        self.setSpecialValueText("nicht angegeben")
        self.setCalendarPopup(True)
        self.setDisplayFormat("dd.MM.yyyy")
        self.setDate(QDate.currentDate())

    def wert(self) -> date | None:
        return None if self.date() == self.minimumDate() else _pydate(self.date())

    def setze_wert(self, wert: date | None) -> None:
        self.setDate(_qdate(wert) if wert else self.minimumDate())


class OptionalesDatumFeld(QWidget):
    """Datum, das auch leer bleiben darf (Häkchen = Datum vorhanden)."""

    def __init__(self, beschriftung: str, vorbelegt: bool = False) -> None:
        super().__init__()
        self.haken = QCheckBox(beschriftung)
        self.datum = DatumFeld()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.haken)
        layout.addWidget(self.datum, 1)
        self.haken.toggled.connect(self.datum.setEnabled)
        self.haken.setChecked(vorbelegt)
        self.datum.setEnabled(vorbelegt)

    def wert(self) -> date | None:
        return self.datum.wert() if self.haken.isChecked() else None

    def setze_wert(self, wert: date | None) -> None:
        self.haken.setChecked(wert is not None)
        # Der Haken bewahrt hier den Leerzustand; bei bewusstem Aktivieren
        # soll der Kalender weiterhin heute vorschlagen.
        self.datum.setze_wert(wert if wert is not None else date.today())


def datum_text(d: date | None) -> str:
    return d.strftime("%d.%m.%Y") if d else "—"
