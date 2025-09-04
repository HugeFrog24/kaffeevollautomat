from PyQt6.QtWidgets import QMessageBox
from PyQt6.QtCore import Qt

class ErrorMessage(QMessageBox):
    error_messages_to_display = []

    def __init__(self):
        super().__init__()
        # Adjust the window flags according to PyQt6 documentation
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.CustomizeWindowHint | Qt.WindowType.WindowTitleHint | Qt.WindowType.WindowCloseButtonHint)

    def log_error(self, msg):
        with open("error_log.txt", "a") as log_file:
            log_file.write(f"{msg}\n")

    def display(self, title, msg):
        self.log_error(f"Error - {title}: {msg}")
        self.error_messages_to_display.append([title, msg])
        if not self.isVisible():
            self.show_next_error()
        else:
            # Update the currently displayed message
            self.setWindowTitle(title)
            self.setText(msg)
            self.show()

    def show_next_error(self):
        if self.error_messages_to_display:
            title, msg = self.error_messages_to_display.pop(0)
            self.setWindowTitle(title)
            self.setText(msg)
            self.show()
        else:
            self.hide()

    def closeEvent(self, event):
        self.show_next_error()
        event.accept()
