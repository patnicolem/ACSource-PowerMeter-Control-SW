import time

class MockACSource:

    def __init__(self):
        self.voltage = 0
        self.frequency = 0
        self.output = False

    def initialize(self):
        print("Mock AC Source initialized")

    def configure(self, settings):
        self.voltage = settings.get("voltage", 0)
        self.frequency = settings.get("frequency", 0)

        print(f"[MOCK] Set Voltage: {self.voltage}")
        print(f"[MOCK] Set Frequency: {self.frequency}")

    def output_on(self):
        self.output = True
        print("[MOCK] AC Output ON")

    def output_off(self):
        self.output = False
        print("[MOCK] AC Output OFF")

    def read_all(self):
        return {
            "voltage": self.voltage,
            "current": 1.0 if self.output else 0.0,
            "frequency": self.frequency,
            "timestamp": time.time()
        }

    def close(self):
        print("Mock AC Source closed.")