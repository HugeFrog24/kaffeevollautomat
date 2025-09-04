import sys
import pygame
import logging

from PyQt6.QtCore import QSize, Qt, QThread, pyqtSignal
from PyQt6.QtGui import QAction, QIcon, QPixmap
from PyQt6.QtWidgets import (QApplication, QDialog, QGridLayout,
                             QLabel, QMainWindow, QMessageBox,
                             QPushButton, QProgressBar, QTextEdit, QToolButton,
                             QVBoxLayout, QWidget, QStackedLayout)

import Backend

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('coffee_machine.log')
    ]
)

# Create logger for the coffee machine
logger = logging.getLogger('CoffeeMachine')

# Usage: Backend.Class().method()
app = QApplication(sys.argv)


class DrinkPreparationThread(QThread):
    progress_updated = pyqtSignal(int)
    preparation_finished = pyqtSignal()
    water_tank_updated = pyqtSignal(int)  # Signal to update water tank in the GUI
    coffee_grounds_updated = pyqtSignal(int)  # Signal to update coffee grounds in the GUI
    bean_hopper_updated = pyqtSignal(int)  # Signal to update bean hopper in the GUI
    drink_stats_updated = pyqtSignal()  # Signal to update drink statistics

    def __init__(self, drink_id):
        super().__init__()
        self.drink_id = drink_id
        self.water_volumes = {0: 150, 1: 200, 2: 180, 3: 120, 4: 100, 5: 250, 6: 220, 7: 110}
        # Fetch the current and total water volumes from the database
        current_water, total_water = Backend.Database().get_water_tank_volume()
        self.current_water = current_water  # Use the fetched current water volume
        self.total_water = total_water

    def run(self):
        # Check and consume beans before starting brewing
        beans = Backend.Beans()
        if not beans.consume_beans(self.drink_id):
            print("Cannot make drink: insufficient beans!")
            self.preparation_finished.emit()
            return
        
        # Emit updated bean level
        current_beans, _ = beans.get_bean_hopper_level()
        self.bean_hopper_updated.emit(current_beans)
        
        drink_water = self.water_volumes.get(self.drink_id, 150)
        pygame.mixer.init()
        sound = pygame.mixer.Sound("./res/Heisswasser.wav")
        sound.play()

        duration = sound.get_length() * 1000  # Get sound duration in milliseconds
        elapsed_time = 0
        interval = 100  # Update interval in milliseconds
        water_per_interval = (drink_water / duration) * interval
        db_update_counter = 0  # Counter to reduce database write frequency

        start_time = pygame.time.get_ticks()
        
        while pygame.mixer.get_busy():
            current_time = pygame.time.get_ticks()
            elapsed_time = current_time - start_time

            # Calculate progress percentage
            progress = (elapsed_time / duration) * 100
            if progress > 100:
                progress = 100  # Ensure progress does not exceed 100%

            self.progress_updated.emit(int(progress))

            # Calculate the new water level
            self.current_water -= water_per_interval
            if self.current_water < 0:
                self.current_water = 0  # Ensure water level does not go negative

            # Update the water level in the database only every 10 iterations (1 second)
            db_update_counter += 1
            if db_update_counter >= 10:
                try:
                    Backend.Database().set_water_tank_volume(self.current_water)
                    db_update_counter = 0  # Reset counter
                except Exception as e:
                    print(f"Database error during brewing: {e}")

            self.water_tank_updated.emit(int(self.current_water))

            # Check if elapsed time has completed the duration
            if elapsed_time >= duration:
                break

            pygame.time.delay(interval)  # Wait for the next update interval

        # Ensure the final water level is also updated in the database
        try:
            Backend.Database().set_water_tank_volume(self.current_water)
        except Exception as e:
            print(f"Database error during final update: {e}")
        
        # Increment coffee grounds if this drink produces grounds
        if Backend.Grounds.is_ejection_required(self.drink_id):
            try:
                grounds = Backend.Grounds()
                grounds.set_grounds_count(increment=1)
                # Emit signal with updated grounds count
                new_grounds_count = grounds.get_grounds_count()
                self.coffee_grounds_updated.emit(new_grounds_count)
            except Exception as e:
                print(f"Error updating coffee grounds: {e}")
        
        # Increment drink statistics
        try:
            drink_stats = Backend.DrinkStats()
            drink_stats.increment_drink_count(self.drink_id)
            self.drink_stats_updated.emit()
        except Exception as e:
            print(f"Error updating drink statistics: {e}")
        
        self.preparation_finished.emit()  # Signal that preparation is finished


class StatsWindow(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Stats")
        self.setFixedSize(250, 200)  # Increased size for drink statistics
        current_water, total_water = Backend.Database().get_water_tank_volume()
        self.current_water = current_water
        self.total_water = total_water
        
        # Get initial coffee grounds count
        grounds = Backend.Grounds()
        self.current_grounds = grounds.get_grounds_count()
        
        # Get initial bean hopper level
        beans = Backend.Beans()
        self.current_beans, self.total_beans = beans.get_bean_hopper_level()
        
        # Get initial drink statistics
        self.drink_stats = Backend.DrinkStats()
        self.total_drinks = self.drink_stats.get_total_drinks()
        
        layout = QVBoxLayout(self)
        # Reduce spacing and margins for compact layout
        layout.setSpacing(3)  # Minimal spacing between widgets
        layout.setContentsMargins(8, 8, 8, 8)  # Smaller margins
        
        self.water_tank_label = QLabel(f"Water Tank: {self.current_water} ml / {self.total_water} ml")
        self.coffee_grounds_label = QLabel(f"Coffee Grounds: {self.current_grounds}")
        self.bean_hopper_label = QLabel(f"Bean Hopper: {self.current_beans}g / {self.total_beans}g")
        self.total_drinks_label = QLabel(f"Total Drinks: {self.total_drinks}")
        
        # Make labels more compact with smaller font
        font = self.water_tank_label.font()
        font.setPointSize(8)
        for label in [self.water_tank_label, self.coffee_grounds_label, self.bean_hopper_label, self.total_drinks_label]:
            label.setFont(font)
            label.setWordWrap(True)
        
        layout.addWidget(self.water_tank_label)
        layout.addWidget(self.coffee_grounds_label)
        layout.addWidget(self.bean_hopper_label)
        layout.addWidget(self.total_drinks_label)
        layout.addStretch()  # Add stretch to push content to top

    def update_water_tank(self, current_water):
        self.current_water = current_water
        self.water_tank_label.setText(f"Water Tank: {self.current_water} ml / {self.total_water} ml")
        # Remove database write here - it's already handled in the thread
    
    def update_coffee_grounds(self, grounds_count):
        self.current_grounds = grounds_count
        self.coffee_grounds_label.setText(f"Coffee Grounds: {self.current_grounds}")
    
    def update_bean_hopper(self, bean_level):
        self.current_beans = bean_level
        self.bean_hopper_label.setText(f"Bean Hopper: {self.current_beans}g / {self.total_beans}g")
    
    def update_drink_stats(self):
        self.total_drinks = self.drink_stats.get_total_drinks()
        self.total_drinks_label.setText(f"Total Drinks: {self.total_drinks}")


class HomeLayout(QWidget):
    def __init__(self):
        super().__init__()
        self.grounds = Backend.Grounds()
        self.grounds.coffee_availability_changed.connect(self.set_coffee_availability)
        
        # Initialize beans tracking
        self.beans = Backend.Beans()
        self.beans.bean_availability_changed.connect(self.set_bean_availability)
        
        # Initialize drink statistics tracking
        self.drink_stats = Backend.DrinkStats()
        
        self.main_layout = QGridLayout()
        self.widgets = []  # Initialize the widgets list
        self.create_layout()
        
        self.progress_layout = QVBoxLayout()
        self.drink_icon_label = QLabel()
        self.drink_name_label = QLabel()  # Add a label for the drink name
        self.progress_bar = QProgressBar()
        self.cancel_button = QPushButton("Cancel")  # Add a cancel button
        self.cancel_button.clicked.connect(self.cancel_preparation)  # Connect the cancel button to a slot
        self.progress_layout.addWidget(self.drink_icon_label, alignment=Qt.AlignmentFlag.AlignCenter)
        self.progress_layout.addWidget(self.drink_name_label, alignment=Qt.AlignmentFlag.AlignCenter)  # Add the drink name label to the layout
        self.progress_layout.addWidget(self.progress_bar)
        self.progress_layout.addWidget(self.cancel_button, alignment=Qt.AlignmentFlag.AlignCenter)  # Add the cancel button to the layout
        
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
            button.setMinimumSize(150, 150)  # Reduced from 200x200 to 150x150
            drink_icon = Backend.ActionHandler().get_drink_icon(drink_id)
            button.setIcon(QIcon(drink_icon))
            button.setIconSize(QSize(150, 150))  # Reduced icon size to match button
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
        
        # Set the drink name label
        drink_name = Backend.Drink.DRINK_NAMES[drink_id]
        self.drink_name_label.setText(drink_name)
        
        # Start the drink preparation in a separate thread
        logger.info(f"Starting brewing process for: {drink_name}")
        self.preparation_thread = DrinkPreparationThread(drink_id)
        self.preparation_thread.progress_updated.connect(self.update_progress)
        self.preparation_thread.preparation_finished.connect(self.preparation_finished)
        self.preparation_thread.water_tank_updated.connect(self.parent().stats_window.update_water_tank)  # Connect the signal to update the water tank value
        self.preparation_thread.coffee_grounds_updated.connect(self.parent().stats_window.update_coffee_grounds)  # Connect the signal to update the coffee grounds value
        self.preparation_thread.bean_hopper_updated.connect(self.parent().stats_window.update_bean_hopper)  # Connect the signal to update the bean hopper value
        self.preparation_thread.drink_stats_updated.connect(self.parent().stats_window.update_drink_stats)  # Connect the signal to update drink statistics
        logger.debug("Connected all brewing signals to UI update slots")
        self.preparation_thread.start()
        
    def update_progress(self, progress):
        self.progress_bar.setValue(progress)
        
    def preparation_finished(self):
        logger.info("Brewing process completed successfully")
        # Coffee availability is already updated by the grounds signal when incremented
        # No need to check again here since set_grounds_count() already handles it
        
        # Switch back to the main layout
        self.stacked_layout.setCurrentIndex(0)
        
        # Enable all drink buttons
        for widget in self.widgets:
            widget.setEnabled(True)
        
        logger.debug("UI returned to main menu after successful brewing")
        
    def cancel_preparation(self):
        # Log the cancellation with structured logging
        logger.warning("User manually canceled the brewing process")
        
        # Stop the drink preparation thread
        if hasattr(self, 'preparation_thread') and self.preparation_thread.isRunning():
            drink_name = Backend.Drink.DRINK_NAMES[self.preparation_thread.drink_id]
            logger.info(f"Terminating brewing thread for drink: {drink_name}")
            self.preparation_thread.terminate()
            
            # Stop the sound playback
            pygame.mixer.stop()
            logger.info("Sound playback stopped")
        else:
            logger.warning("No active brewing thread to cancel")
        
        # Switch back to the main layout
        self.stacked_layout.setCurrentIndex(0)
        
        # Enable all drink buttons
        for widget in self.widgets:
            widget.setEnabled(True)
        
        logger.info("Brewing cancellation completed - returned to main menu")
        
    def set_coffee_availability(self, available):
        for index, widget in enumerate(self.widgets):
            if Backend.Grounds.is_ejection_required(index):  # Check if the drink produces grounds
                widget.setEnabled(available)
                widget.setToolTip(None if available else 'Empty coffee grounds!')
    
    def set_bean_availability(self, available):
        for index, widget in enumerate(self.widgets):
            if Backend.Beans.requires_beans(index):  # Check if the drink requires beans
                widget.setEnabled(available)
                widget.setToolTip(None if available else 'Refill bean hopper!')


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
        
        # Add bean hopper maintenance options
        maintenance_menu.addSeparator()
        refill_beans = QAction("Refill bean hopper", self)
        refill_beans.triggered.connect(lambda: self.home_layout.beans.set_bean_hopper_level(500))
        maintenance_menu.addAction(refill_beans)
        check_beans = QAction("Check bean hopper", self)
        check_beans.triggered.connect(lambda: self.home_layout.beans.get_bean_hopper_level(verbose=True))
        maintenance_menu.addAction(check_beans)
        
        # Add drink statistics maintenance options
        maintenance_menu.addSeparator()
        view_stats = QAction("View drink statistics", self)
        view_stats.triggered.connect(self.show_detailed_drink_stats)
        maintenance_menu.addAction(view_stats)
        reset_stats = QAction("Reset drink counters", self)
        reset_stats.triggered.connect(lambda: self.home_layout.drink_stats.reset_all_counters())
        maintenance_menu.addAction(reset_stats)
        help_menu = menu.addMenu('Help')
        about = AboutWidget()
        about_menu_item = QAction("&About...", self)
        about_menu_item.triggered.connect(lambda: about.show())
        help_menu.addAction(about_menu_item)
        self.setWindowTitle("Coffee Machine")
        self.setWindowIcon(QIcon("res/Philips_Saeco.png"))
        self.setFixedSize(600, 350)  # Reduced window size to fit smaller buttons better
        
        self.stats_window = StatsWindow(self)  # Ensure it's a separate window and stays on top
        self.stats_window.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.WindowStaysOnTopHint)  # Ensure it's a separate window and stays on top
        
        # Connect the grounds signal to update the stats window
        self.home_layout.grounds.coffee_availability_changed.connect(self.update_grounds_display)
        
        # Connect the beans signal to update the stats window
        self.home_layout.beans.bean_availability_changed.connect(self.update_beans_display)
        
        self.stats_window.show()  # Show the stats window
        self.position_stats_window()  # Position the stats window initially
    
    def position_stats_window(self):
        # Position the stats window to the right of the main window
        main_geometry = self.geometry()
        self.stats_window.move(main_geometry.right() + 10, main_geometry.top())
    
    def moveEvent(self, event):
        # Override moveEvent to make stats window follow the main window
        super().moveEvent(event)
        if hasattr(self, 'stats_window') and self.stats_window.isVisible():
            self.position_stats_window()
    
    def resizeEvent(self, event):
        # Override resizeEvent to reposition stats window if main window is resized
        super().resizeEvent(event)
        if hasattr(self, 'stats_window') and self.stats_window.isVisible():
            self.position_stats_window()
    
    def showEvent(self, event):
        # Override showEvent to position stats window when main window is shown
        super().showEvent(event)
        if hasattr(self, 'stats_window'):
            self.position_stats_window()
    
    def update_grounds_display(self, available):
        # Update the grounds count in the stats window when it changes
        current_grounds = self.home_layout.grounds.get_grounds_count()
        self.stats_window.update_coffee_grounds(current_grounds)
    
    def update_beans_display(self, available):
        # Update the bean hopper level in the stats window when it changes
        current_beans, _ = self.home_layout.beans.get_bean_hopper_level()
        self.stats_window.update_bean_hopper(current_beans)
    
    def show_detailed_drink_stats(self):
        # Show detailed drink statistics in a message box
        drink_counts = self.home_layout.drink_stats.get_drink_counts()
        total_drinks = self.home_layout.drink_stats.get_total_drinks()
        most_popular_id, most_popular_count = self.home_layout.drink_stats.get_most_popular_drink()
        
        stats_text = f"=== DRINK STATISTICS ===\n\nTotal Drinks Brewed: {total_drinks}\n\n"
        
        for drink_id, count in drink_counts.items():
            drink_name = Backend.Drink.DRINK_NAMES[drink_id]
            stats_text += f"{drink_name}: {count}\n"
        
        if most_popular_id is not None:
            most_popular_name = Backend.Drink.DRINK_NAMES[most_popular_id]
            stats_text += f"\nMost Popular: {most_popular_name} ({most_popular_count} drinks)"
        
        msg = QMessageBox()
        msg.setWindowTitle("Drink Statistics")
        msg.setText(stats_text)
        msg.setIcon(QMessageBox.Icon.Information)
        msg.exec()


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
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.CustomizeWindowHint | Qt.WindowType.WindowTitleHint | Qt.WindowType.WindowCloseButtonHint)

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
