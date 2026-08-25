from instruments.base_instrument import BaseInstrument
import math
import time
from datetime import datetime

class PowerMeter(BaseInstrument):

    def __init__(self, visa_resource, logger=None):
        super().__init__(visa_resource)
        self.logger = logger

    #initialize connection
    def initialize(self, voltage_range=None, current_range=None, update_rate=None):
        super().initialize()
        self.verify()
        self.configure(voltage_range, current_range, update_rate)

    #close connection
    def close(self):
        try:
            self.write(":INIT:CONT OFF")
            print("Power Meter stopped measurement")
        except Exception as e:
            print(f"Warning: Failed to stop Power Meter: {e}")

        super().close()

    # Verify connection
    def verify(self):
        idn = self.identify()
        print(f"Connected to: {idn}")
        return idn

    # Configure measurement
    def configure(self, voltage_range=None, current_range=None, update_rate=None):
        self.reset()

        if voltage_range is not None:
            self.write(f":VOLTAGE:RANGE {voltage_range}")

        if current_range is not None:
            self.write(f":CURRENT:RANGE {current_range}")

        if update_rate is not None:
            self.write(f":RATE {update_rate}")

        # Configure measurement items
        self.write(":NUMERIC:NORMAL:ITEM1 U")  # Voltage
        self.write(":NUMERIC:NORMAL:ITEM2 I")  # Current
        self.write(":NUMERIC:NORMAL:ITEM3 P")  # Power

        # Continuous measurement
        self.write(":INIT:CONT ON")

        self.wait_opc()
        print("Power meter configured")

    # Read measurement values
    def read_all(self):
        response = self.query(":NUMERIC:NORMAL:VALUE?")

        values = [float(x) for x in response.split(",")]

        if len(values) < 3:
            raise ValueError("Invalid response from Power Meter.")

        if any(math.isnan(v) for v in values[:3]):
            time.sleep(0.05)
            response = self.query(":NUMERIC:NORMAL:VALUE?")
            values = [float(x) for x in response.split(",")]

        if len(values) < 3 or any(math.isnan(v) for v in values[:3]):
            raise ValueError("Power Meter returned NaN readings - check voltage/current range configuration.")

        reading = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f"),
            "voltage": values[0],
            "current": values[1],
            "power": values[2],
        }

        return reading

    # Acquire continuously + log data
    def acquire(self, duration=10):
        data = []
        start_time = time.time()

        while (time.time() - start_time) < duration:
            reading = self.read_all()

            # Store locally
            data.append(reading)

            # Log using data_logger.py
            if self.logger:
                self.logger.log(reading)

            time.sleep(1)

        return data
