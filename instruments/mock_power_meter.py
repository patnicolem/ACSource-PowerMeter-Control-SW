import random
from datetime import datetime

class MockPowerMeter:

    def __init__(self):
        pass

    def initialize(self, voltage_range=None, current_range=None, update_rate=None):
        print("Mock Power Meter initialized.")
        if voltage_range is not None:
            print(f"Mock voltage range set to {voltage_range} V")
        if current_range is not None:
            print(f"Mock current range set to {current_range} A")
        if update_rate is not None:
            print(f"Mock update rate set to {update_rate}")

    def read_all(self):
        return {
            "voltage": round(random.uniform(220, 240), 2),
            "current": round(random.uniform(0.8, 1.2), 2),
            "power": round(random.uniform(200, 300), 2),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")
        }

    def close(self):
        print("Mock Power Meter closed.")
