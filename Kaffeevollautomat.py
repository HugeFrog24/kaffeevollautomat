import sys

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QAction, QIcon
from PyQt6.QtWidgets import (QApplication, QDialog, QGridLayout,
                             QLabel, QMainWindow, QMessageBox,
                             QPushButton, QTextEdit, QToolButton,
                             QVBoxLayout, QWidget)

import Backend

# Usage: Backend.Class().method()
app = QApplication(sys.argv)


class HomeLayout(QWidget):
    def __init__(self):
        super().__init__()
        self.grounds = Backend.Grounds()
        self.grounds.coffee_availability_changed.connect(self.set_coffee_availability)
        self.layout = QGridLayout(self)
        self.widgets = []  # Initialize the widgets list
        self.create_layout()

    def create_layout(self):
        row = 1
        column = 1
        drink_id = 0

        for _ in range(8):  # Assuming you want 8 buttons
            button = QToolButton()
            button.setMinimumSize(200, 200)
            drink_icon = Backend.ActionHandler().get_drink_icon(drink_id)
            button.setIcon(QIcon(drink_icon))
            button.setIconSize(QSize(200, 200))
            button.clicked.connect(lambda _, button=button: self.make_drink(self.widgets.index(button)))
            self.widgets.append(button)
            self.layout.addWidget(button, row, column)
            drink_id += 1
            column += 1
            if column > 4:
                column = 1
                row += 1

        # Initially set the coffee availability based on the current grounds count
        self.set_coffee_availability(not self.grounds.is_threshold_exceeded())

    def make_drink(self, button_index):
        drink_id = button_index  # Assuming the button index corresponds to the drink ID
        Backend.Drink().make(drink_id)
        # Check the coffee availability after making the drink
        self.set_coffee_availability(not self.grounds.is_threshold_exceeded())

    def set_coffee_availability(self, available):
        for index, widget in enumerate(self.widgets):
            if Backend.Grounds.is_ejection_required(index):  # Check if the drink produces grounds
                widget.setEnabled(available)
                widget.setToolTip(None if available else 'Empty coffee grounds!')


class MainWidget(QWidget):
    # Haupt-Widget, welches im MainWindow eingebettet ist
    def __init__(self):
        super().__init__()
        print("MainWidget - init")
        self.update_layout(HomeLayout().layout)

    def update_layout(self, layout_name):
        print("Updating layout in", self)
        self.setLayout(layout_name)


class MyMainWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self.home_layout = HomeLayout()  # Keep a reference to HomeLayout
        self.setCentralWidget(self.home_layout)  # Set homeLayout as the central widget
        menu = self.menuBar()  # Use self.menuBar() instead of MyMainWindow.menuBar(self)
        maintenance_menu = menu.addMenu('Maintenance')
        reset_grounds = QAction("Reset coffee grounds", self)
        reset_grounds.triggered.connect(lambda: self.home_layout.grounds.set_grounds_count(value=0))
        maintenance_menu.addAction(reset_grounds)
        check_grounds = QAction("Check coffee grounds", self)
        check_grounds.triggered.connect(lambda: self.home_layout.grounds.get_grounds_count(verbose=True))
        maintenance_menu.addAction(check_grounds)
        help_menu = menu.addMenu('Help')
        about = AboutWidget()
        about_menu_item = QAction("&About...", self)
        about_menu_item.triggered.connect(lambda: about.show())
        help_menu.addAction(about_menu_item)
        self.setWindowTitle("Coffee Machine")
        self.setWindowIcon(QIcon("res/Philips_Saeco.png"))
        self.setFixedSize(self.size())

class AboutWidget(QDialog):

    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        self.setWindowTitle("About")
        self.setWindowIcon(QIcon("res/Philips_Saeco.png"))
        self.setFixedSize(self.size())
        label = QLabel()
        label.setText("Coffee Machine\nDeveloper: HugeFrog24\nApp Version: " + Backend.ActionHandler().get_program_version())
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
        layout.addWidget(ok, alignment=Qt.AlignmentFlag.AlignRight)
        layout.setSpacing(20)       # Platz zwischen den einzelnen Layout-Widgets
        layout.setContentsMargins(30, 20, 30, 20)   # Platz rund ums layout
        self.setMinimumWidth(500)


class ErrorMessage(QMessageBox):
    error_messages_to_display = []

    def __init__(self):
        super().__init__()
        self.setWindowFlags(PyQt6.QtCore.Qt.Dialog | PyQt6.QtCore.Qt.CustomizeWindowHint | PyQt6.QtCore.Qt.WindowTitleHint | PyQt6.QtCore.Qt.WindowCloseButtonHint)

    def close(self):
        print("window closed")

    def display(self, title, msg):
        self.error_messages_to_display.append([title, msg])
        print(self.error_messages_to_display[0])
        self.setWindowTitle(self.error_messages_to_display[0][0])
        self.setText(self.error_messages_to_display[0][1])
        self.show()

mainwindow = MyMainWindow()
mainwindow.show()
sys.exit(app.exec())
