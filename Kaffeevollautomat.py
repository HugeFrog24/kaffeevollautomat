import sys
import time

import PyQt5.QtCore
from PyQt5.QtCore import QSize, Qt, QTimer
from PyQt5.QtGui import QIcon, QPixmap
from PyQt5.QtWidgets import (QAction, QApplication, QDialog, QGridLayout,
                             QLabel, QLineEdit, QMainWindow, QMessageBox,
                             QPushButton, QStatusBar, QTextEdit, QToolButton,
                             QVBoxLayout, QWidget)

import Backend

# Usage: Backend.Class().method()
app = QApplication(sys.argv)
# https://stackoverflow.com/questions/42247583/pyqt-why-does-new-window-close-immediately-after-opening-it
# https://stackoverflow.com/questions/35819538/using-lambda-expression-to-connect-slots-in-pyqt


class HomeLayout(QWidget):

    def __init__(self):
        super().__init__()
        self.grounds = Backend.Grounds()
        self.grounds.coffeeAvailabilityChanged.connect(self.set_coffee_availability)
        self.layout = QGridLayout(self)
        self.widgets = []  # Initialize the widgets list
        self.mk_layout()

    def mk_layout(self):
        row = 1
        column = 1
        drink_id = 0

        for _ in range(8):  # Assuming you want 8 buttons
            button = QToolButton()
            button.setMinimumSize(200, 200)
            drink_icon = Backend.ActionHandler().get_drink_icons(drink_id)
            button.setIcon(QIcon(drink_icon))
            button.setIconSize(QSize(200, 200))
            button.clicked.connect(lambda state, button=button: self.make_drink(self.widgets.index(button)))
            self.widgets.append(button)
            self.layout.addWidget(button, row, column)
            drink_id += 1
            column += 1
            if column > 4:
                column = 1
                row += 1

        # Initially set the coffee availability based on the current grounds count
        self.set_coffee_availability(not self.grounds.is_treshold_exceeded())

    def make_drink(self, button_index):
        drink_id = button_index  # Assuming the button index corresponds to the drink ID
        Backend.Drink().make(drink_id)

    def set_coffee_availability(self, available):
        for index, widget in enumerate(self.widgets):
            if index not in (0, 4):  # Assuming buttons at index 0 and 4 don't require disabling
                widget.setEnabled(available)
                widget.setToolTip(None if available else 'Kaffeesatz leeren!')

class MainWidget(QWidget):
    # Haupt-Widget, welches im MainWindow eingebettet ist
    def __init__(self):
        super().__init__()
        print("Mainwidget - init")
        self.update_layout(HomeLayout().layout)

    def update_layout(self, layout_name):
        print("Updating layout in", self)
        self.setLayout(layout_name)


class MyMainWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self.homeLayout = HomeLayout()  # Keep a reference to HomeLayout
        self.setCentralWidget(self.homeLayout)  # Set homeLayout as the central widget
        menu = self.menuBar()  # Use self.menuBar() instead of MyMainWindow.menuBar(self)
        maintenanceMenu = menu.addMenu('Wartung')
        kaffeesatz_reset = QAction("Kaffeesatz leeren", self)
        kaffeesatz_reset.triggered.connect(lambda: self.homeLayout.grounds.set_grounds_count(0))
        maintenanceMenu.addAction(kaffeesatz_reset)
        kaffeesatz_abfragen = QAction("Anzahl Kaffeesatz", self)
        kaffeesatz_abfragen.triggered.connect(lambda: self.homeLayout.grounds.get_grounds_count(verbose=True))
        maintenanceMenu.addAction(kaffeesatz_abfragen)
        helpMenu = menu.addMenu('Help')
        about = AboutWidget()
        aboutMenuBarItem = QAction("&About...", self)
        aboutMenuBarItem.triggered.connect(lambda: about.show())
        helpMenu.addAction(aboutMenuBarItem)
        self.setWindowTitle("Kaffeevollautomat")
        self.setWindowIcon(QIcon("res/Philips_Saeco.png"))
        self.setWindowFlags(self.windowFlags() | PyQt5.QtCore.Qt.MSWindowsFixedSizeDialogHint)

class AboutWidget(QDialog):

    def __init__(self):

        super().__init__()
        layout = QVBoxLayout(self)
        self.setWindowTitle("About")
        self.setWindowIcon(QIcon("res/Philips_Saeco.png"))
        self.setWindowFlags(self.windowFlags() | PyQt5.QtCore.Qt.MSWindowsFixedSizeDialogHint)
        label = QLabel()
        label.setText("Kaffeevollautomat\nEntwickler: HugeFrog24\nApp Version: " + Backend.ActionHandler().get_program_version())
        layout.addWidget(label)
        textedit = QTextEdit()
        textedit.setText("Changelog:\n\n***NEW FEATURES!***\nLorem ipsum dolor sit amet, consectetur adipiscing elit. Mauris id massa viverra nisl aliquam ornare. Pellentesque lacinia venenatis quam a rutrum. Integer dapibus tempor turpis a auctor.\n\n***BUG FIXES***\nAliquam facilisis ultrices neque id fermentum. Donec eleifend magna elit, a consectetur enim fermentum eget.")
        textedit.setReadOnly(True)
        textedit.setEnabled(False)
        textedit.setStyleSheet("QTextEdit { color: black }")
        layout.addWidget(textedit)
        ok = QPushButton("OK")
        ok.setFixedWidth(80)
        ok.clicked.connect(lambda: self.close())
        layout.addWidget(ok, alignment=Qt.AlignRight)
        layout.setSpacing(20)       # Platz zwischen den einzelnen Layout-Widgets
        layout.setContentsMargins(30, 20, 30, 20)   # Platz rund ums layout
        self.setMinimumWidth(500)


class ErrorMessage(QMessageBox):
    errormessages_to_display = []

    def __init__(self):
        super().__init__()
        self.setWindowFlags(PyQt5.QtCore.Qt.Dialog | PyQt5.QtCore.Qt.CustomizeWindowHint | PyQt5.QtCore.Qt.WindowTitleHint | PyQt5.QtCore.Qt.WindowCloseButtonHint)

    def close(self):
        print("window closed")

    def display(self, title, msg):
        self.errormessages_to_display.append([title, msg])
        print(self.errormessages_to_display[0])
        self.setWindowTitle(self.errormessages_to_display[0][0])
        self.setText(self.errormessages_to_display[0][1])
        self.show()

mainwindow = MyMainWindow()
mainwindow.show()
sys.exit(app.exec_())
