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
            # Allow the connection to be used in multiple threads
            cls._instance._conn = sqlite3.connect('appdata.db', check_same_thread=False)  
        return cls._instance

    def get_connection(self):
        # Check if the connection is closed and reconnect if necessary
        try:
            if self._conn is None:
                self._conn = sqlite3.connect('appdata.db', check_same_thread=False)
            else:
                # Test if connection is still valid
                self._conn.execute("SELECT 1")
        except (sqlite3.ProgrammingError, sqlite3.OperationalError):
            # Connection is invalid, create a new one
            self._conn = sqlite3.connect('appdata.db', check_same_thread=False)
        return self._conn

    def close_connection(self):
        if hasattr(self, '_conn'):
            self._conn.close()
            self._conn = None  # Set the connection to None instead of deleting

    def __del__(self):
        self.close_connection()  # Ensure connection is closed when the instance is destroyed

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
        c.execute("""
            CREATE TABLE IF NOT EXISTS devicemeters (
                sensor VARCHAR UNIQUE,
                value INTEGER
            )
        """)
        # Initialize default values if they don't exist
        c.execute("INSERT OR IGNORE INTO devicemeters VALUES ('coffee_grounds', 0)")
        c.execute("INSERT OR IGNORE INTO devicemeters VALUES ('current_water_tank_volume', 1800)")
        c.execute("INSERT OR IGNORE INTO devicemeters VALUES ('total_water_tank_volume', 1800)")
        c.execute("INSERT OR IGNORE INTO devicemeters VALUES ('current_bean_hopper_volume', 500)")  # 500g of beans
        c.execute("INSERT OR IGNORE INTO devicemeters VALUES ('total_bean_hopper_volume', 500)")
        
        # Initialize drink counters for all 8 drink types
        c.execute("INSERT OR IGNORE INTO devicemeters VALUES ('drinks_hot_milk', 0)")
        c.execute("INSERT OR IGNORE INTO devicemeters VALUES ('drinks_latte_macchiato', 0)")
        c.execute("INSERT OR IGNORE INTO devicemeters VALUES ('drinks_cappuccino', 0)")
        c.execute("INSERT OR IGNORE INTO devicemeters VALUES ('drinks_espresso_with_milk', 0)")
        c.execute("INSERT OR IGNORE INTO devicemeters VALUES ('drinks_hot_water', 0)")
        c.execute("INSERT OR IGNORE INTO devicemeters VALUES ('drinks_long_coffee', 0)")
        c.execute("INSERT OR IGNORE INTO devicemeters VALUES ('drinks_coffee', 0)")
        c.execute("INSERT OR IGNORE INTO devicemeters VALUES ('drinks_espresso', 0)")
        c.execute("INSERT OR IGNORE INTO devicemeters VALUES ('total_drinks_brewed', 0)")
        conn.commit()
        c.close()
        conn.close()
        return True

    def get_water_tank_volume(self):
        conn = self.get_connection()
        c = conn.cursor()
        c.execute("SELECT value FROM devicemeters WHERE sensor = 'current_water_tank_volume'")
        current_volume = c.fetchone()
        c.execute("SELECT value FROM devicemeters WHERE sensor = 'total_water_tank_volume'")
        total_volume = c.fetchone()
        c.close()
        conn.close()
        return current_volume[0] if current_volume else None, total_volume[0] if total_volume else 1800

    def set_water_tank_volume(self, volume):
        if volume is None:
            raise ValueError("Volume must not be None")
        rounded_volume = round(volume)  # Ensure volume is an integer
        conn = None
        c = None
        try:
            conn = self.get_connection()
            c = conn.cursor()
            c.execute("UPDATE devicemeters SET value = ? WHERE sensor = 'current_water_tank_volume'", (rounded_volume,))
            if c.rowcount == 0:  # Check if the update was successful
                print("No rows updated, check if the sensor entry exists.")
            conn.commit()
        except sqlite3.InterfaceError as e:
            print(f"SQLite Interface Error: {e}")
            raise  # Re-raise to allow caller to handle
        except sqlite3.OperationalError as e:
            print(f"SQLite Operational Error: {e}")
            raise  # Re-raise to allow caller to handle
        except Exception as e:
            print(f"Database error in set_water_tank_volume: {e}")
            raise  # Re-raise to allow caller to handle
        finally:
            if c:
                c.close()
            if conn:
                conn.close()

    def get_bean_hopper_volume(self):
        conn = self.get_connection()
        c = conn.cursor()
        try:
            c.execute("SELECT value FROM devicemeters WHERE sensor = 'current_bean_hopper_volume'")
            current_volume = c.fetchone()
            c.execute("SELECT value FROM devicemeters WHERE sensor = 'total_bean_hopper_volume'")
            total_volume = c.fetchone()
            return current_volume[0] if current_volume else 500, total_volume[0] if total_volume else 500
        finally:
            c.close()
            conn.close()

    def set_bean_hopper_volume(self, volume):
        if volume is None:
            raise ValueError("Bean volume must not be None")
        rounded_volume = max(0, round(volume))  # Ensure volume is non-negative integer
        conn = None
        c = None
        try:
            conn = self.get_connection()
            c = conn.cursor()
            c.execute("UPDATE devicemeters SET value = ? WHERE sensor = 'current_bean_hopper_volume'", (rounded_volume,))
            if c.rowcount == 0:
                print("No rows updated for bean hopper, check if the sensor entry exists.")
            conn.commit()
        except sqlite3.InterfaceError as e:
            print(f"SQLite Interface Error in bean hopper: {e}")
            raise
        except sqlite3.OperationalError as e:
            print(f"SQLite Operational Error in bean hopper: {e}")
            raise
        except Exception as e:
            print(f"Database error in set_bean_hopper_volume: {e}")
            raise
        finally:
            if c:
                c.close()
            if conn:
                conn.close()


class Drink:
    DRINK_NAMES = ("Hot Milk", "Latte Macchiato", "Cappuccino", "Espresso with Milk",
                   "Hot Water", "Long Coffee", "Coffee", "Espresso")

    def make(self, drink_id, progress_callback, finished_callback):
        print("Your choice:", self.DRINK_NAMES[drink_id])
        return self.DRINK_NAMES[drink_id]  # Return the drink name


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
        c = None
        try:
            c = conn.cursor()
            c.execute("SELECT value FROM devicemeters WHERE sensor = 'coffee_grounds'")
            grounds_count = c.fetchone()
            if grounds_count is not None:
                if verbose:
                    print("Current coffee grounds count:", grounds_count[0])
                return grounds_count[0]
            else:
                if verbose:
                    print("Current coffee grounds count: 0")
                return 0
        finally:
            if c:
                c.close()
            conn.close()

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


class Beans(QObject):
    bean_availability_changed = pyqtSignal(bool)

    def __init__(self):
        super().__init__()

    @staticmethod
    def get_bean_consumption(drink_id):
        # Bean consumption in grams per drink type
        bean_consumption = {
            0: 0,   # Hot Milk - no beans
            1: 18,  # Latte Macchiato - 18g
            2: 15,  # Cappuccino - 15g
            3: 12,  # Espresso with Milk - 12g
            4: 0,   # Hot Water - no beans
            5: 20,  # Long Coffee - 20g
            6: 15,  # Coffee - 15g
            7: 8    # Espresso - 8g
        }
        return bean_consumption.get(drink_id, 0)

    @staticmethod
    def requires_beans(drink_id):
        return Beans.get_bean_consumption(drink_id) > 0

    def get_bean_hopper_level(self, verbose=None):
        db = Database()
        current_beans, total_beans = db.get_bean_hopper_volume()
        if verbose:
            print(f"Current bean hopper level: {current_beans}g / {total_beans}g")
        return current_beans, total_beans

    def set_bean_hopper_level(self, volume):
        db = Database()
        if db.exists():
            try:
                db.set_bean_hopper_volume(volume)
                current_beans, total_beans = self.get_bean_hopper_level()
                print(f"Bean hopper updated: {current_beans}g / {total_beans}g")
                # Check if beans are low (less than 50g)
                low_beans = current_beans < 50
                self.bean_availability_changed.emit(not low_beans)
            except Exception as e:
                print(f"Error updating bean hopper: {e}")

    def consume_beans(self, drink_id):
        if not self.requires_beans(drink_id):
            return True  # No beans needed for this drink
        
        consumption = self.get_bean_consumption(drink_id)
        current_beans, total_beans = self.get_bean_hopper_level()
        
        if current_beans < consumption:
            print(f"Insufficient beans! Need {consumption}g, have {current_beans}g")
            return False
        
        new_level = current_beans - consumption
        self.set_bean_hopper_level(new_level)
        print(f"Consumed {consumption}g beans for drink. Remaining: {new_level}g")
        return True

    def is_bean_level_low(self):
        current_beans, _ = self.get_bean_hopper_level()
        return current_beans < 50  # Low when less than 50g


class DrinkStats(QObject):
    drink_stats_updated = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.drink_sensors = [
            'drinks_hot_milk',
            'drinks_latte_macchiato',
            'drinks_cappuccino',
            'drinks_espresso_with_milk',
            'drinks_hot_water',
            'drinks_long_coffee',
            'drinks_coffee',
            'drinks_espresso'
        ]

    def increment_drink_count(self, drink_id):
        """Increment the counter for a specific drink type"""
        if 0 <= drink_id < len(self.drink_sensors):
            sensor_name = self.drink_sensors[drink_id]
            db = Database()
            
            try:
                # Get current count
                conn = db.get_connection()
                c = conn.cursor()
                c.execute("SELECT value FROM devicemeters WHERE sensor = ?", (sensor_name,))
                current_count = c.fetchone()
                current_count = current_count[0] if current_count else 0
                
                # Increment count
                new_count = current_count + 1
                c.execute("UPDATE devicemeters SET value = ? WHERE sensor = ?", (new_count, sensor_name))
                
                # Also increment total drinks counter
                c.execute("SELECT value FROM devicemeters WHERE sensor = 'total_drinks_brewed'")
                total_count = c.fetchone()
                total_count = total_count[0] if total_count else 0
                c.execute("UPDATE devicemeters SET value = ? WHERE sensor = 'total_drinks_brewed'", (total_count + 1,))
                
                conn.commit()
                c.close()
                conn.close()
                
                drink_name = Drink.DRINK_NAMES[drink_id]
                print(f"Drink counter updated: {drink_name} = {new_count}, Total drinks = {total_count + 1}")
                self.drink_stats_updated.emit()
                
            except Exception as e:
                print(f"Error updating drink statistics: {e}")

    def get_drink_counts(self):
        """Get all individual drink counts"""
        db = Database()
        counts = {}
        
        try:
            conn = db.get_connection()
            c = conn.cursor()
            
            for i, sensor_name in enumerate(self.drink_sensors):
                c.execute("SELECT value FROM devicemeters WHERE sensor = ?", (sensor_name,))
                count = c.fetchone()
                counts[i] = count[0] if count else 0
            
            c.close()
            conn.close()
            return counts
            
        except Exception as e:
            print(f"Error getting drink counts: {e}")
            return {i: 0 for i in range(len(self.drink_sensors))}

    def get_total_drinks(self):
        """Get total number of drinks brewed"""
        db = Database()
        try:
            conn = db.get_connection()
            c = conn.cursor()
            c.execute("SELECT value FROM devicemeters WHERE sensor = 'total_drinks_brewed'")
            total = c.fetchone()
            c.close()
            conn.close()
            return total[0] if total else 0
        except Exception as e:
            print(f"Error getting total drinks: {e}")
            return 0

    def get_most_popular_drink(self):
        """Get the most popular drink type"""
        counts = self.get_drink_counts()
        if not counts or all(count == 0 for count in counts.values()):
            return None, 0
        
        max_drink_id = max(counts, key=counts.get)
        max_count = counts[max_drink_id]
        return max_drink_id, max_count

    def reset_all_counters(self):
        """Reset all drink counters (for maintenance)"""
        db = Database()
        try:
            conn = db.get_connection()
            c = conn.cursor()
            
            # Reset individual drink counters
            for sensor_name in self.drink_sensors:
                c.execute("UPDATE devicemeters SET value = 0 WHERE sensor = ?", (sensor_name,))
            
            # Reset total counter
            c.execute("UPDATE devicemeters SET value = 0 WHERE sensor = 'total_drinks_brewed'")
            
            conn.commit()
            c.close()
            conn.close()
            print("All drink counters reset to 0")
            self.drink_stats_updated.emit()
            
        except Exception as e:
            print(f"Error resetting drink counters: {e}")

