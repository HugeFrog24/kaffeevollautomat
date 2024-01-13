import sys
import time
from PyQt5.QtWidgets import QApplication, QMainWindow, QDialog, QWidget, QPushButton, QToolButton, QVBoxLayout, QGridLayout, QAction, QLabel, QLineEdit, QTextEdit, QStatusBar, QMessageBox
from PyQt5.QtGui import QIcon, QPixmap
import PyQt5.QtCore
from PyQt5.QtCore import QSize, QTimer, Qt
import Backend
# Usage: Backend.Class().method()
app = QApplication(sys.argv)
# https://stackoverflow.com/questions/42247583/pyqt-why-does-new-window-close-immediately-after-opening-it
# https://stackoverflow.com/questions/35819538/using-lambda-expression-to-connect-slots-in-pyqt


class HomeLayout(QWidget):
    layout = QGridLayout()
    drink1btn, drink2btn, drink3btn, drink4btn, drink5btn, drink6btn, drink7btn, drink8btn = QToolButton(), QToolButton(), QToolButton(), QToolButton(), QToolButton(), QToolButton(), QToolButton(), QToolButton()
    widgets = (drink1btn, drink2btn, drink3btn, drink4btn, drink5btn, drink6btn, drink7btn, drink8btn)

    def __init__(self):
        super().__init__()
        layout = self.layout
        widgets = self.widgets

    def mk_layout(self):
        row = 1
        column = 1
        drink_id = 0
        for widget in self.widgets:
            widget.setMinimumSize(200, 200)
            drink_icon = Backend.ActionHandler().get_drink_icons(drink_id)
            widget.setIcon(QIcon(drink_icon))
            widget.setIconSize(QSize(200, 200))
            widget.clicked.connect(lambda state, x=drink_id: Backend.Drink().make(x))
            drink_id += 1
            self.layout.addWidget(widget, row, column)  # widgets hinzufügen
            # print("Widget added to Layout.", widget, "Row =", row, "Column =", column)
            if column >= 4:     # wenn 4 Buttons horizontal belegt sind
                column = 1      # Zeilenanfang
                row += 1        # Zeilensprung
            else:
                column += 1     # Reihe weiter belegen
            if Backend.Grounds().is_treshold_exceeded():
                self.set_coffee_availability(False)

    def set_coffee_availability(self, bool):
        if bool:
            for widget in self.widgets:
                if widget not in (self.widgets[0], self.widgets[4]):
                    widget.setEnabled(True)
                    widget.setToolTip(None)
        else:
            for widget in self.widgets:
                if widget not in (self.widgets[0], self.widgets[4]):
                    widget.setEnabled(False)
                    widget.setToolTip('Kaffeesatz leeren!')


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
    main_layout = QVBoxLayout()

    def __init__(self):
        super().__init__()
        main_layout = self.main_layout
        mainwidget = MainWidget()
        main_layout.addWidget(mainwidget)
        menu = MyMainWindow.menuBar(self)
        maintenanceMenu = menu.addMenu('Wartung')
        kaffeesatz_reset = QAction("Kaffeesatz leeren", menu)
        kaffeesatz_reset.triggered.connect(lambda: Backend.Grounds().set_grounds_count(0))
        maintenanceMenu.addAction(kaffeesatz_reset)
        kaffeesatz_abfragen = QAction("Anzahl Kaffeesatz", menu)
        kaffeesatz_abfragen.triggered.connect(lambda: Backend.Grounds().get_grounds_count(verbose=True))
        maintenanceMenu.addAction(kaffeesatz_abfragen)
        helpMenu = menu.addMenu('Help')    # '&'-Zeichen wird vor Hotkey gesetzt
        about = AboutWidget()
        aboutMenuBarItem = QAction("&About...", menu)
        aboutMenuBarItem.triggered.connect(lambda: about.show())
        helpMenu.addAction(aboutMenuBarItem)
        self.setCentralWidget(mainwidget)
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
        label.setText(("Kaffeevollautomat\nEntwickler: HugeFrog24\nApp Version: " + Backend.ActionHandler().get_program_version()))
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

HomeLayout().mk_layout()
mainwindow = MyMainWindow()
mainwindow.show()
sys.exit(app.exec_())
