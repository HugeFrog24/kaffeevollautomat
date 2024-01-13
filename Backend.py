import sqlite3
import pygame
from PyQt5.QtCore import QObject, pyqtSignal

print("Establishing connection to local database...")
conn = sqlite3.connect('appdata.db')
print("Connected to local database")


class Database:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Database, cls).__new__(cls)
            cls._instance.conn = sqlite3.connect('appdata.db')
        return cls._instance

    def init_connection(self):
        self.conn = sqlite3.connect('appdata.db')

    def exists(self):
        try:
            c = conn.cursor()
            c.execute("SELECT * FROM devicemeters")
            c.close()
        except sqlite3.OperationalError:
            print("Database file not found, creating new one...")
            if self.create():
                return True
        finally:
            return True

    def create(self):
        c = conn.cursor()
        c.execute("CREATE TABLE IF NOT EXISTS devicemeters (sensor VARCHAR UNIQUE, value INTEGER UNIQUE)")
        c.execute("INSERT OR IGNORE INTO devicemeters VALUES ('Kaffeesatz','0')")
        conn.commit()
        c.close()
        return True


class Drink:
    drink_friendly_names = ("Heiße Milch", "Latte Macchiato", "Cappuccino", "Espresso mit Milch", "Heißes Wasser", "Kaffee Lang", "Kaffee", "Espresso")

    def make(self, drink_id):
        drink_friendly_names = self.drink_friendly_names
        print("Deine Wahl:", drink_friendly_names[drink_id])
        pygame.mixer.init()
        pygame.mixer.music.load("./res/Heisswasser.wav")
        pygame.mixer.music.play()
        grounds = Grounds()  # Create a single instance of Grounds
        if Grounds.is_ejection_required(drink_id):
            if Database().exists():  # Check if the database exists first
                if not grounds.is_treshold_exceeded():  # Then check if the threshold is exceeded
                    print("Ausgabe beginnt:", drink_friendly_names[drink_id] + "...")
                    grounds.set_grounds_count(grounds.get_grounds_count() + 1)  # Update the grounds count
                    print("Ausgabe abgeschlossen:", drink_friendly_names[drink_id])
                else:
                    print("Threshold exceeded, cannot make the drink.")
        else:
            print("Dieses Getränk hat keinen Kaffeesatz.")


class ActionHandler:
    def get_drink_icons(self, drink_id):
        drink_icons = ("res/Heisse_Milch.png", "res/Latte_Macchiato.png", "res/Cappuccino.png", "res/Espresso_mit_Milch.png", "res/Heisses_Wasser.png", "res/Kaffee_Lang.png", "res/Kaffee.png", "res/Espresso.png")
        if drink_id == "ALL":
            print(drink_icons)
            return drink_icons
        else:
            return str(drink_icons[drink_id])

    def get_program_version(self):
        return "0.0.1c"     # Abruf aus DB in späteren Versionen


class Grounds(QObject):
    coffeeAvailabilityChanged = pyqtSignal(bool)

    def __init__(self):
        super().__init__()

    @staticmethod
    def is_ejection_required(drink_id):
       return drink_id not in (0, 4)

    def get_grounds_count(self, verbose=None):
        db = Database()
        with db.conn:
            c = db.conn.cursor()
            c.execute("SELECT value FROM devicemeters WHERE `sensor` = 'Kaffeesatz'")
            grounds_count = c.fetchone()
            c.close()
            if grounds_count is not None:
                if verbose:
                    print("Akt. Menge von Kaffeesatz:", grounds_count[0])
                return grounds_count[0]
            else:
                if verbose:
                    print("Akt. Menge von Kaffeesatz: 0")
                return 0

    def set_grounds_count(self, grounds_count):
        db = Database()
        if db.exists():
            print("Kaffeesatz: bevorstehende Änderung")
            with db.conn:
                c = db.conn.cursor()
                c.execute("UPDATE devicemeters SET value = ? WHERE sensor = 'Kaffeesatz'", (grounds_count,))
                db.conn.commit()
                c.close()
            print("Änderung gespeichert.", end=" ")
            self.get_grounds_count(verbose=True)
            exceeded = self.is_treshold_exceeded()
            self.coffeeAvailabilityChanged.emit(not exceeded)  # Emit the signal here
            
    def is_treshold_exceeded(self):
        if Database().exists():
            count = self.get_grounds_count()
            exceeded = count > 7
            print(f"Threshold exceeded: {exceeded}")  # Debug print
            return exceeded
        return False
