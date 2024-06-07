import sqlite3

import pygame
from PyQt6.QtCore import QObject, pyqtSignal

print("Establishing connection to local database...")
conn = sqlite3.connect('appdata.db')
print("Connected to local database")


class Database:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def get_connection(self):
        return sqlite3.connect('appdata.db')

    def exists(self):
        conn = self.get_connection()
        try:
            c = conn.cursor()
            c.execute("SELECT * FROM devicemeters")
            c.close()
        except sqlite3.OperationalError:
            print("Database file not found, creating new one...")
            if self.create():
                return True
        finally:
            conn.close()
            return True

    def create(self):
        conn = self.get_connection()
        c = conn.cursor()
        c.execute("CREATE TABLE IF NOT EXISTS devicemeters (sensor VARCHAR UNIQUE, value INTEGER UNIQUE)")
        c.execute("INSERT OR IGNORE INTO devicemeters VALUES ('coffee_grounds', 0)")
        conn.commit()
        c.close()
        conn.close()
        return True


class Drink:
    DRINK_NAMES = ("Hot Milk", "Latte Macchiato", "Cappuccino", "Espresso with Milk",
                   "Hot Water", "Long Coffee", "Coffee", "Espresso")

    def make(self, drink_id, progress_callback, finished_callback):
        print("Your choice:", self.DRINK_NAMES[drink_id])
        pygame.mixer.init()
        sound = pygame.mixer.Sound("./res/Heisswasser.wav")
        sound.play()
        
        duration = sound.get_length()
        start_time = pygame.time.get_ticks()
        
        def update_progress():
            current_time = pygame.time.get_ticks()
            progress = (current_time - start_time) / (duration * 1000) * 100
            progress_callback(int(progress))  # Convert progress to an integer
            if progress < 100:
                pygame.time.delay(100)
                update_progress()
            else:
                finished_callback()
        
        update_progress()
        
        grounds = Grounds()
        if Grounds.is_ejection_required(drink_id):
            if Database().exists():
                if not grounds.is_threshold_exceeded():
                    print("Preparing:", self.DRINK_NAMES[drink_id] + "...")
                    grounds.set_grounds_count()  # Increment by default value of 1
                    print("Finished:", self.DRINK_NAMES[drink_id])
                else:
                    print("Threshold exceeded, cannot make the drink.")
        else:
            print("This drink does not produce coffee grounds.")


class ActionHandler:
    def get_drink_icon(self, drink_id):
        drink_icons = ("res/Heisse_Milch.png", "res/Latte_Macchiato.png", "res/Cappuccino.png",
                       "res/Espresso_mit_Milch.png", "res/Heisses_Wasser.png", "res/Kaffee_Lang.png",
                       "res/Kaffee.png", "res/Espresso.png")
        if drink_id == "ALL":
            print(drink_icons)
            return drink_icons
        else:
            return str(drink_icons[drink_id])

    def get_program_version(self):
        return "0.0.1c"


class Grounds(QObject):
    coffee_availability_changed = pyqtSignal(bool)

    def __init__(self):
        super().__init__()

    @staticmethod
    def is_ejection_required(drink_id):
        return drink_id not in (0, 4)

    def get_grounds_count(self, verbose=None):
        db = Database()
        conn = db.get_connection()
        with conn:
            c = conn.cursor()
            c.execute("SELECT value FROM devicemeters WHERE sensor = 'coffee_grounds'")
            grounds_count = c.fetchone()
            c.close()
            if grounds_count is not None:
                if verbose:
                    print("Current coffee grounds count:", grounds_count[0])
                return grounds_count[0]
            else:
                if verbose:
                    print("Current coffee grounds count: 0")
                return 0

    def set_grounds_count(self, value=None, increment=1):
        db = Database()
        if db.exists():
            print("Coffee grounds: upcoming change")
            if value is not None:
                new_count = value
            else:
                current_count = self.get_grounds_count()
                new_count = current_count + increment
            conn = db.get_connection()
            with conn:
                c = conn.cursor()
                c.execute("UPDATE devicemeters SET value = ? WHERE sensor = 'coffee_grounds'", (new_count,))
                conn.commit()
                c.close()
            print("Change saved.", end=" ")
            self.get_grounds_count(verbose=True)
            exceeded = self.is_threshold_exceeded()
            self.coffee_availability_changed.emit(not exceeded)

    def is_threshold_exceeded(self):
        if Database().exists():
            count = self.get_grounds_count()
            exceeded = count > 7
            print(f"Threshold exceeded: {exceeded}")
            return exceeded
        return False
