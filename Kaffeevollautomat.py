import sys

from PyQt6.QtCore import QSize, Qt, QThread, pyqtSignal
from PyQt6.QtGui import QAction, QIcon, QPixmap
from PyQt6.QtWidgets import (QApplication, QDialog, QGridLayout,
                             QLabel, QMainWindow, QMessageBox,
                             QPushButton, QProgressBar, QTextEdit, QToolButton,
                             QVBoxLayout, QWidget, QStackedLayout)

import Backend

# Usage: Backend.Class().method()
app = QApplication(sys.argv)


class DrinkPreparationThread(QThread):
    progress_updated = pyqtSignal(int)
    preparation_finished = pyqtSignal()

    def __init__(self, drink_id):
        super().__init__()
        self.drink_id = drink_id

    def run(self):
        Backend.Drink().make(self.drink_id, self.update_progress, self.emit_finished)

    def update_progress(self, progress):
        self.progress_updated.emit(progress)

    def emit_finished(self):
        self.preparation_finished.emit()


class HomeLayout(QWidget):
    def __init__(self):
        super().__init__()
        self.grounds = Backend.Grounds()
        self.grounds.coffee_availability_changed.connect(self.set_coffee_availability)
        
        self.main_layout = QGridLayout()
        self.widgets = []  # Initialize the widgets list
        self.create_layout()
        
        self.progress_layout = QVBoxLayout()
        self.drink_icon_label = QLabel()
        self.progress_bar = QProgressBar()
        self.progress_layout.addWidget(self.drink_icon_label, alignment=Qt.AlignmentFlag.AlignCenter)
        self.progress_layout.addWidget(self.progress_bar)
        
        self.stacked_layout = QStackedLayout(self)
        
        main_widget = QWidget()
        main_widget.setLayout(self.main_layout)
        self.stacked_layout.addWidget(main_widget)
        
        progress_widget = QWidget()
        progress_widget.setLayout(self.progress_layout)
        self.stacked_layout.addWidget(progress_widget)
        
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
            self.main_layout.addWidget(button, row, column)
            drink_id += 1
            column += 1
            if column > 4:
                column = 1
                row += 1

        # Initially set the coffee availability based on the current grounds count
        self.set_coffee_availability(not self.grounds.is_threshold_exceeded())

    def make_drink(self, button_index):
        drink_id = button_index  # Assuming the button index corresponds to the drink ID
        
        # Disable all drink buttons
        for widget in self.widgets:
            widget.setEnabled(False)
        
        # Switch to the progress layout
        self.stacked_layout.setCurrentIndex(1)
        
        # Set the drink icon
        drink_icon = Backend.ActionHandler().get_drink_icon(drink_id)
        self.drink_icon_label.setPixmap(QPixmap(drink_icon).scaled(200, 200, Qt.AspectRatioMode.KeepAspectRatio))
        
        # Start the drink preparation in a separate thread
        self.preparation_thread = DrinkPreparationThread(drink_id)
        self.preparation_thread.progress_updated.connect(self.update_progress)
        self.preparation_thread.preparation_finished.connect(self.preparation_finished)
        self.preparation_thread.start()
        
    def update_progress(self, progress):
        self.progress_bar.setValue(progress)
        
    def preparation_finished(self):
        # Check the coffee availability after making the drink
        self.set_coffee_availability(not self.grounds.is_threshold_exceeded())
        
        # Switch back to the main layout
        self.stacked_layout.setCurrentIndex(0)
        
        # Enable all drink buttons
        for widget in self.widgets:
            widget.setEnabled(True)
        
    def set_coffee_availability(self, available):
        for index, widget in enumerate(self.widgets):
            if Backend.Grounds.is_ejection_required(index):  # Check if the drink produces grounds
                widget.setEnabled(available)
                widget.setToolTip(None if available else 'Empty coffee grounds!')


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
