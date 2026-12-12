"""Hauptfenster: Modulauswahl, Menü „Module“ und Reiter für parallel geöffnete Module.

Module: Völker, Zucht, Honigverarbeitung und Gewichte.
Module werden als Reiter nebeneinander geöffnet und bleiben offen, bis ihr
Reiter geschlossen wird. Über das Menü „Module“ (oder Strg/⌘+Zahl) lässt
sich jederzeit ein Modul öffnen oder zu ihm wechseln, ohne den Umweg über
die Modulauswahl. Ein neues Modul: Widget anlegen und in ``_module_anlegen``
sowie im Menü eintragen.
"""

from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QLabel, QMainWindow, QPushButton, QTabBar, QTabWidget, QVBoxLayout, QWidget,
)

from ..datenzugriff import BeispielDatenquelle
from .ernte import TITEL_ERNTE, ErnteModul
from .gewichte import TITEL_GEWICHTE, GewichteModul
from .voelkeruebersicht import Voelkeruebersicht
from .zucht import ZuchtModul

TITEL_MODULAUSWAHL = "Modulauswahl"
TITEL_VOELKER = "Völker & Durchsichten"
TITEL_ZUCHT = "Zucht & Königinnen"


class Hauptfenster(QMainWindow):
    def __init__(self, daten: BeispielDatenquelle) -> None:
        super().__init__()
        self.resize(1000, 600)

        # Reiter statt Seitenwechsel: mehrere Module können gleichzeitig offen sein.
        self.seiten = QTabWidget()
        self.seiten.setDocumentMode(True)
        self.seiten.setTabsClosable(True)
        self.seiten.tabCloseRequested.connect(self._reiter_schliessen)
        self.seiten.currentChanged.connect(self._fenstertitel_setzen)
        self.setCentralWidget(self.seiten)

        self.modulauswahl = self._modulauswahl_anlegen()
        # Alle Module teilen dieselbe Datenquelle. Beim Wechseln werden weder
        # Daten neu geladen noch die Auswahl des Volkes vergessen.
        self.voelkeruebersicht = Voelkeruebersicht(daten)
        self.voelkeruebersicht.zurueck.connect(self.module_zeigen)
        self.zucht = ZuchtModul(daten)
        self.zucht.zurueck.connect(self.module_zeigen)
        self.ernte = ErnteModul(daten)
        self.ernte.zurueck.connect(self.module_zeigen)
        self.gewichte = GewichteModul(daten)
        self.gewichte.zurueck.connect(self.module_zeigen)

        self.seiten.addTab(self.modulauswahl, TITEL_MODULAUSWAHL)
        # Die Modulauswahl bleibt immer offen (kein Schließen-Knopf).
        self.seiten.tabBar().setTabButton(0, QTabBar.RightSide, None)
        self.seiten.tabBar().setTabButton(0, QTabBar.LeftSide, None)

        self._menue_anlegen()

        # Datenquelle dauerhaft sichtbar machen (in allen Modulen).
        self.datenquelle_hinweis = QLabel(daten.beschreibung)
        self.datenquelle_hinweis.setStyleSheet("color: #8a5a00; padding: 2px 8px;")
        self.statusBar().addWidget(self.datenquelle_hinweis, 1)
        self.module_zeigen()

    # ------------------------------------------------------------------
    def _modulauswahl_anlegen(self) -> QWidget:
        seite = QWidget()
        layout = QVBoxLayout(seite)
        layout.setContentsMargins(40, 32, 40, 32)
        titel = QLabel("Bienen-App")
        schrift = titel.font()
        schrift.setPointSize(24)
        schrift.setBold(True)
        titel.setFont(schrift)
        layout.addWidget(titel)
        layout.addWidget(QLabel("Meine Imkerei · Module (auch über das Menü „Module“)"))
        layout.addSpacing(28)

        self.voelker_knopf = QPushButton("Völker && Durchsichten")
        self.voelker_knopf.setMinimumHeight(56)
        self.voelker_knopf.clicked.connect(self.voelker_oeffnen)
        layout.addWidget(self.voelker_knopf)
        layout.addWidget(QLabel("Aktive Völker, Durchsichten, Behandlungen und Fütterungen"))
        layout.addSpacing(20)

        # „&“ ist in Qt-Beschriftungen ein Tastenkürzel-Zeichen -> verdoppeln.
        self.zucht_knopf = QPushButton(TITEL_ZUCHT.replace("&", "&&"))
        self.zucht_knopf.setMinimumHeight(56)
        self.zucht_knopf.clicked.connect(self.zucht_oeffnen)
        layout.addWidget(self.zucht_knopf)
        layout.addWidget(QLabel("Zuchtserien und Königinnen"))
        layout.addSpacing(20)

        self.ernte_knopf = QPushButton(TITEL_ERNTE.replace("&", "&&"))
        self.ernte_knopf.setMinimumHeight(56)
        self.ernte_knopf.clicked.connect(self.ernte_oeffnen)
        layout.addWidget(self.ernte_knopf)
        layout.addWidget(QLabel("Honigernte je Volk, Schleuderungen und Abfüllungen"))
        layout.addSpacing(20)

        self.gewichte_knopf = QPushButton(TITEL_GEWICHTE)
        self.gewichte_knopf.setMinimumHeight(56)
        self.gewichte_knopf.clicked.connect(self.gewichte_oeffnen)
        layout.addWidget(self.gewichte_knopf)
        layout.addWidget(QLabel("Gewichtsmessungen je Volk mit Datum und Uhrzeit"))
        layout.addStretch(1)
        return seite

    def _menue_anlegen(self) -> None:
        menue = self.menuBar().addMenu("&Module")

        self.aktion_modulauswahl = QAction(TITEL_MODULAUSWAHL, self)
        self.aktion_modulauswahl.setShortcut(QKeySequence("Ctrl+0"))
        self.aktion_modulauswahl.triggered.connect(self.module_zeigen)
        menue.addAction(self.aktion_modulauswahl)
        menue.addSeparator()

        self.aktion_voelker = QAction(TITEL_VOELKER.replace("&", "&&"), self)
        self.aktion_voelker.setShortcut(QKeySequence("Ctrl+1"))
        self.aktion_voelker.triggered.connect(self.voelker_oeffnen)
        menue.addAction(self.aktion_voelker)

        self.aktion_zucht = QAction(TITEL_ZUCHT.replace("&", "&&"), self)
        self.aktion_zucht.setShortcut(QKeySequence("Ctrl+2"))
        self.aktion_zucht.triggered.connect(self.zucht_oeffnen)
        menue.addAction(self.aktion_zucht)

        self.aktion_ernte = QAction(TITEL_ERNTE.replace("&", "&&"), self)
        self.aktion_ernte.setShortcut(QKeySequence("Ctrl+3"))
        self.aktion_ernte.triggered.connect(self.ernte_oeffnen)
        menue.addAction(self.aktion_ernte)

        self.aktion_gewichte = QAction(TITEL_GEWICHTE, self)
        self.aktion_gewichte.setShortcut(QKeySequence("Ctrl+4"))
        self.aktion_gewichte.triggered.connect(self.gewichte_oeffnen)
        menue.addAction(self.aktion_gewichte)

        menue.addSeparator()
        self.aktion_reiter_schliessen = QAction("Modul schließen", self)
        self.aktion_reiter_schliessen.setShortcut(QKeySequence("Ctrl+W"))
        self.aktion_reiter_schliessen.triggered.connect(
            lambda: self._reiter_schliessen(self.seiten.currentIndex()))
        menue.addAction(self.aktion_reiter_schliessen)

        beenden = QAction("Beenden", self)
        beenden.setShortcut(QKeySequence.Quit)
        beenden.setMenuRole(QAction.QuitRole)  # macOS: im Programm-Menü
        beenden.triggered.connect(self.close)
        menue.addAction(beenden)

    # ------------------------------------------------------------------
    def _modul_zeigen(self, modul: QWidget, titel: str) -> None:
        """Öffnet ein Modul als Reiter (falls noch nicht offen) und wechselt hin."""
        if self.seiten.indexOf(modul) < 0:
            # „&“ ist in Qt-Beschriftungen ein Tastenkürzel-Zeichen -> verdoppeln.
            self.seiten.addTab(modul, titel.replace("&", "&&"))
        self.seiten.setCurrentWidget(modul)

    def voelker_oeffnen(self) -> None:
        self.voelkeruebersicht.aktualisieren()
        self._modul_zeigen(self.voelkeruebersicht, TITEL_VOELKER)

    def zucht_oeffnen(self) -> None:
        # Neu einlesen aus der Arbeitskopie, z. B. nach einem neuen Volksnamen.
        self.zucht.aktualisieren()
        self._modul_zeigen(self.zucht, TITEL_ZUCHT)

    def ernte_oeffnen(self) -> None:
        self.ernte.aktualisieren()
        self._modul_zeigen(self.ernte, TITEL_ERNTE)

    def gewichte_oeffnen(self) -> None:
        self._modul_zeigen(self.gewichte, TITEL_GEWICHTE)

    def module_zeigen(self) -> None:
        self.seiten.setCurrentWidget(self.modulauswahl)

    def _reiter_schliessen(self, index: int) -> None:
        # Die Modulauswahl bleibt; ein geschlossenes Modul behält seinen Zustand
        # (das Widget wird nur ausgeblendet) und kann wieder geöffnet werden.
        if index <= 0 or self.seiten.widget(index) is self.modulauswahl:
            return
        self.seiten.removeTab(index)

    def _fenstertitel_setzen(self, _index: int = 0) -> None:
        titel = self.seiten.tabText(self.seiten.currentIndex()).replace("&&", "&")
        titel = titel or TITEL_MODULAUSWAHL
        self.setWindowTitle(f"Bienen-App – {titel}")
