import sqlite3
import pygame

print("Establishing connection to local database...")
conn = sqlite3.connect('appdata.db')
print("Connected to local database")


class Database:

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
        if Grounds.is_ejection_required(drink_id):
            if not Grounds().is_treshold_exceeded():
                if Database().exists():
                    print("Ausgabe beginnt:", drink_friendly_names[drink_id] + "...")
                    Grounds().set_grounds_count(Grounds().get_grounds_count() + 1)
                    print("Ausgabe abgeschlossen:", drink_friendly_names[drink_id])

        else:
            print("Dieses Geträmk hat keinen Kaffeesatz.")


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


class Grounds:

    def is_ejection_required(drink_id):
        if drink_id in (0, 4):   # checks if drink_id is 0 or 4
            return False
        else:
            return True     # Getränk erfordert Auswurf von Kaffeesatz

    def get_grounds_count(self, verbose=None):
        if Database().exists():
            c = conn.cursor()
            c.execute("SELECT value FROM devicemeters WHERE `sensor` = 'Kaffeesatz'")
            grounds_count = c.fetchone()
            c.close()
            if verbose:
                return print("Akt. Menge von Kaffeesatz:", grounds_count[0])
            else:
                return grounds_count[0]  # tuple an Position 0 auflösen

    def set_grounds_count(self, grounds_count):
        if Database().exists():
            print("Kaffeesatz: bevorstehende Änderung")
            c = conn.cursor()
            c.execute("UPDATE devicemeters SET value = ? WHERE `sensor` = 'Kaffeesatz'", (grounds_count,))
            conn.commit()
            c.close()
            print("Änderung gespeichert.", end=" ")
            self.get_grounds_count(verbose=True)
            self.is_treshold_exceeded()

    def is_treshold_exceeded(self):
        from Kaffeevollautomat import HomeLayout
        if Database().exists():
            if self.get_grounds_count() > 7:
                HomeLayout().set_coffee_availability(False)
                return True
            else:
                HomeLayout().set_coffee_availability(True)
                return False
