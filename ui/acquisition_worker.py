import time
from PyQt5.QtCore import QThread, pyqtSignal as Signal


class AcquisitionWorker(QThread):
    reading_ready = Signal(dict)
    error_occurred = Signal(str)

    def __init__(self, controller, interval_ms=100, parent=None):
        super().__init__(parent)
        self.controller = controller
        self.interval_ms = interval_ms
        self._running = True

    def run(self):
        while self._running and self.controller.running:
            start = time.perf_counter()
            try:
                data = self.controller.read_power_meter()

                if self.controller.logger.enabled:
                    self.controller.logger.log(data)

                self.reading_ready.emit(data)
            except Exception as e:
                self.error_occurred.emit(str(e))

            elapsed_ms = (time.perf_counter() - start) * 1000
            sleep_s = max(0.0, (self.interval_ms - elapsed_ms) / 1000.0)
            time.sleep(sleep_s)

    def stop(self):
        self._running = False
