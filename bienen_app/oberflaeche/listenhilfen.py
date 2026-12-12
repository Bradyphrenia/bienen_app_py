"""Gemeinsame Hilfen für die Listen der Module Zucht und Honigverarbeitung.

Die id eines Datensatzes wird in der ersten Spalte unsichtbar gemerkt
(Qt.UserRole) und nie angezeigt.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QTableWidget, QTableWidgetItem

GRAU = QColor("#8a8a8a")


def tabelle_anlegen(spalten: list[str]) -> QTableWidget:
    tabelle = QTableWidget(0, len(spalten))
    tabelle.setHorizontalHeaderLabels(spalten)
    tabelle.verticalHeader().setVisible(False)
    tabelle.setSelectionBehavior(QAbstractItemView.SelectRows)
    tabelle.setSelectionMode(QAbstractItemView.SingleSelection)
    tabelle.setEditTriggers(QAbstractItemView.NoEditTriggers)
    tabelle.setAlternatingRowColors(True)
    kopfzeile = tabelle.horizontalHeader()
    kopfzeile.setSectionResizeMode(QHeaderView.Stretch)
    kopfzeile.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
    tabelle.verticalHeader().setDefaultSectionSize(30)
    return tabelle


def zeile_fuellen(tabelle: QTableWidget, zeile: int, zellen: list[str],
                   datensatz_id: int) -> None:
    for spalte, text in enumerate(zellen):
        item = QTableWidgetItem(text)
        if spalte == 0:
            schrift = item.font()
            schrift.setBold(True)
            item.setFont(schrift)
            # id im Hintergrund merken; sie wird nicht angezeigt.
            item.setData(Qt.UserRole, datensatz_id)
        if text == "—":
            item.setForeground(GRAU)
        tabelle.setItem(zeile, spalte, item)


def ausgewaehlte_id(tabelle: QTableWidget) -> int | None:
    zeilen = tabelle.selectionModel().selectedRows()
    if not zeilen:
        return None
    return tabelle.item(zeilen[0].row(), 0).data(Qt.UserRole)


def zeile_auswaehlen(tabelle: QTableWidget, datensatz_id: int | None) -> None:
    for zeile in range(tabelle.rowCount()):
        if tabelle.item(zeile, 0).data(Qt.UserRole) == datensatz_id:
            tabelle.selectRow(zeile)
            return


def zellentext(wert) -> str:
    # Leere Werte grau als „—“, nie als 0 oder leer.
    return "—" if wert is None or wert == "" else str(wert)
