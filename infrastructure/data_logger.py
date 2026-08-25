import csv

class DataLogger:

    def __init__(self, filename="data.csv"):
        self.filename = filename
        self.enabled = False
        self.file = None
        self.writer = None

    def start_logging(self):
        if not self.enabled:
            try:
                self.file = open(self.filename, "a", newline="")
                self.writer = None
                self.enabled = True
                print("Data logging started.")
            except Exception as e:
                print(f"Failed to start logging: {e}")

    def stop_logging(self):
        if self.enabled:
            try:
                self.file.close()
                print("Data logging stopped.")
            except Exception as e:
                print(f"Error closing file: {e}")
            finally:
                self.enabled = False
                self.writer = None

    def log(self, data):
        if not self.enabled:
            return

        ordered_data = {
            "Date & Time": data["timestamp"],
            "Voltage (V)": data["voltage"],
            "Current (A)": data["current"],
            "Power (W)": data["power"]
        }

        if self.writer is None:
            self.writer = csv.DictWriter(
                self.file,
                fieldnames=list(ordered_data.keys())
            )

            if self.file.tell() == 0:
                self.writer.writeheader()

        self.writer.writerow(ordered_data)
        self.file.flush()

    def is_logging(self):
        return self.enabled
