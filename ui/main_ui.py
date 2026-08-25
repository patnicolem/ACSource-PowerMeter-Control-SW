import os
import time

from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (
    QWidget, QMainWindow, QLabel, QPushButton, QComboBox,
    QGroupBox, QHBoxLayout, QVBoxLayout, QMessageBox
)

from ui.acquisition_worker import AcquisitionWorker

LOG_BLINK_ON = "color:#27a344; font-weight:bold;"
LOG_BLINK_OFF = "color:#3a3d45; font-weight:bold;"

STYLESHEET = """
QWidget {
    background-color: #1e1f24;
    color: #e6e6e6;
    font-family: 'Segoe UI';
    font-size: 13px;
}
QGroupBox {
    border: 1px solid #3a3d45;
    border-radius: 10px;
    margin-top: 14px;
    padding: 12px 12px 12px 12px;
    font-weight: bold;
    color: #9ab4ff;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 14px;
    padding: 0 5px;
}
QLabel {
    background-color: transparent;
}
QPushButton {
    background-color: #2c2f38;
    border: 1px solid #3a3d45;
    border-radius: 8px;
    padding: 9px 18px;
    font-weight: bold;
}
QPushButton:hover {
    background-color: #363a45;
}
QPushButton:pressed {
    background-color: #262932;
}
QPushButton:disabled {
    color: #666;
    background-color: #26282e;
}
QPushButton#acButton:checked {
    background-color: #1f7a33;
    border-color: #27a344;
}
QPushButton#acButton:!checked {
    background-color: #8b2222;
    border-color: #b03030;
}
QPushButton#logButton:checked {
    background-color: #1f7a33;
    border-color: #27a344;
}
QComboBox {
    background-color: #2c2f38;
    border: 1px solid #3a3d45;
    border-radius: 8px;
    padding: 7px 12px;
}
QComboBox QAbstractItemView {
    background-color: #2c2f38;
    selection-background-color: #3d6db5;
}
QMessageBox {
    background-color: #1e1f24;
}
"""

STATUS_ON = "background-color:#27a344; border-radius:10px; color:white; font-weight:bold;"
STATUS_OFF = "background-color:#b03030; border-radius:10px; color:white; font-weight:bold;"
STATUS_IDLE = "background-color:#55595f; border-radius:10px; color:#dddddd;"


class MainUI(QMainWindow):

    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.worker = None
        self.setWindowTitle("AC Source & Measurement Control")
        self.setMinimumSize(480, 560)
        self.setStyleSheet(STYLESHEET)

        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(18, 18, 18, 18)
        root_layout.setSpacing(10)

        # STATUS SECTION
        status_box = QGroupBox("Status")
        status_row = QHBoxLayout(status_box)
        status_row.setSpacing(20)

        self.ac_status_label = self._make_status_pill("AC SOURCE", status_row)
        self.pm_status_label = self._make_status_pill("POWER METER", status_row)

        root_layout.addWidget(status_box)

        # CONFIGURATION SECTION
        config_box = QGroupBox("Configuration")
        config_layout = QVBoxLayout(config_box)

        market_row = QHBoxLayout()
        market_row.addWidget(QLabel("Market:"))
        self.market_combo = QComboBox()
        self.market_combo.addItem("-SELECT-", None)
        for code in sorted(self.controller.markets):
            self.market_combo.addItem(code, code)
        self.market_combo.currentIndexChanged.connect(self.on_market_change)
        market_row.addWidget(self.market_combo, stretch=1)
        config_layout.addLayout(market_row)

        self.vf_label = QLabel("Voltage: ---   Frequency: ---")
        self.vf_label.setAlignment(Qt.AlignCenter)
        config_layout.addWidget(self.vf_label)

        self.apply_btn = QPushButton("Apply Settings")
        self.apply_btn.setEnabled(False)
        self.apply_btn.clicked.connect(self.apply_market)
        config_layout.addWidget(self.apply_btn)

        root_layout.addWidget(config_box)

        # CONTROL SECTION
        control_box = QGroupBox("Control")
        control_layout = QVBoxLayout(control_box)

        self.ac_btn = QPushButton("AC Output OFF")
        self.ac_btn.setObjectName("acButton")
        self.ac_btn.setCheckable(True)
        self.ac_btn.setEnabled(False)  # enabled once settings are applied
        self.ac_btn.toggled.connect(self.toggle_ac)
        control_layout.addWidget(self.ac_btn)

        self.log_btn = QPushButton("Start Logging")
        self.log_btn.setObjectName("logButton")
        self.log_btn.setCheckable(True)
        self.log_btn.toggled.connect(self.toggle_logging)
        control_layout.addWidget(self.log_btn)

        # LOGGING STATUS ROW: blinking indicator + elapsed timer
        log_status_row = QHBoxLayout()
        self.logging_indicator = QLabel("\u25cf REC")
        self.logging_indicator.setStyleSheet(LOG_BLINK_ON)
        self.logging_indicator.hide()
        log_status_row.addWidget(self.logging_indicator)
        log_status_row.addStretch()

        self.log_timer_label = QLabel("00:00:00")
        self.log_timer_label.setFont(QFont("Consolas", 12, QFont.Bold))
        log_status_row.addWidget(self.log_timer_label)
        control_layout.addLayout(log_status_row)

        self._log_start_time = None
        self._blink_state = True
        self._blink_timer = QTimer(self)
        self._blink_timer.setInterval(500)
        self._blink_timer.timeout.connect(self._blink_indicator)
        self._elapsed_timer = QTimer(self)
        self._elapsed_timer.setInterval(500)
        self._elapsed_timer.timeout.connect(self._update_elapsed)

        root_layout.addWidget(control_box)

        # MEASUREMENT SECTION
        meas_box = QGroupBox("Power Meter")
        meas_layout = QVBoxLayout(meas_box)
        self.measure_label = QLabel("No Data")
        measure_font = QFont("Consolas", 15, QFont.Bold)
        self.measure_label.setFont(measure_font)
        self.measure_label.setAlignment(Qt.AlignCenter)
        self.measure_label.setStyleSheet("color:#7dd48a;")
        meas_layout.addWidget(self.measure_label)
        root_layout.addWidget(meas_box)

        # Initialize system and start acquisition
        self.initialize_system()
        self.start_acquisition()
        self._sync_controls()

    @staticmethod
    def _make_status_pill(text, layout):
        label = QLabel(text)
        label.setAlignment(Qt.AlignCenter)
        label.setFixedHeight(28)
        label.setStyleSheet(STATUS_IDLE)
        layout.addWidget(label)
        return label

    def initialize_system(self):
        self.controller.initialize()

        self.ac_status_label.setStyleSheet(
            STATUS_ON if self.controller.ac_status else STATUS_OFF)
        self.pm_status_label.setStyleSheet(
            STATUS_ON if self.controller.pm_status else STATUS_OFF)

    def start_acquisition(self):
        self.worker = AcquisitionWorker(self.controller, interval_ms=self.controller.logging_interval_ms)
        self.worker.reading_ready.connect(self.update_measurement)
        self.worker.error_occurred.connect(self.on_read_error)
        self.worker.start()

    # Market selection
    def on_market_change(self, index):
        code = self.market_combo.itemData(index)
        if code:
            settings = self.controller.markets[code]
            self.vf_label.setText(
                f"Voltage: {settings['voltage']} V   Frequency: {settings['frequency']} Hz")
        else:
            self.vf_label.setText("Voltage: ---   Frequency: ---")
        self._sync_controls()

    # Enable/disable controls from controller state
    def _sync_controls(self):
        applied = self.controller.settings_applied
        locked = self.controller.output_on  # settings locked while output is ON

        has_market = self.market_combo.currentData() is not None

        # settings section: locked while AC output is ON
        self.market_combo.setEnabled(not locked)
        self.apply_btn.setEnabled(has_market and not locked)

        # AC output requires applied settings; force-uncheck if gating re-engages
        if not applied and self.ac_btn.isChecked():
            self.ac_btn.blockSignals(True)
            self.ac_btn.setChecked(False)
            self.ac_btn.blockSignals(False)
            self.ac_btn.setText("AC Output OFF")
        self.ac_btn.setEnabled(applied)

    def apply_market(self):
        try:
            self.controller.apply_market(self.market_combo.currentText())
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to apply settings:\n{e}")
        finally:
            self._sync_controls()

    # AC Output Toggle
    def toggle_ac(self, checked):
        try:
            self.controller.toggle_ac_output(checked)
            self.ac_btn.setText("AC Output ON" if checked else "AC Output OFF")
        except Exception as e:
            self.ac_btn.blockSignals(True)
            self.ac_btn.setChecked(not checked)
            self.ac_btn.blockSignals(False)
            QMessageBox.critical(self, "Error", f"Failed to toggle AC output:\n{e}")
        finally:
            self._sync_controls()

    # Logging Toggle
    def toggle_logging(self, checked):
        try:
            if checked:
                self.controller.start_logging()
                self.log_btn.setText("Stop Logging")
                self._start_log_timers()
            else:
                self.controller.stop_logging()
                self.log_btn.setText("Start Logging")
                self._stop_log_timers()
        except Exception as e:
            self.log_btn.blockSignals(True)
            self.log_btn.setChecked(not checked)
            self.log_btn.blockSignals(False)
            QMessageBox.critical(self, "Error", f"Failed to toggle logging:\n{e}")

    # Logging indicator + elapsed time
    def _start_log_timers(self):
        self._log_start_time = time.monotonic()
        self._blink_state = True
        self.logging_indicator.setStyleSheet(LOG_BLINK_ON)
        self.logging_indicator.show()
        self._update_elapsed()
        self._blink_timer.start()
        self._elapsed_timer.start()

    def _stop_log_timers(self):
        self._blink_timer.stop()
        self._elapsed_timer.stop()
        self._log_start_time = None
        self.logging_indicator.hide()
        self.log_timer_label.setText("00:00:00")

    def _blink_indicator(self):
        self._blink_state = not self._blink_state
        self.logging_indicator.setStyleSheet(
            LOG_BLINK_ON if self._blink_state else LOG_BLINK_OFF)

    def _update_elapsed(self):
        if self._log_start_time is None:
            return
        elapsed = int(time.monotonic() - self._log_start_time)
        hours, rem = divmod(elapsed, 3600)
        minutes, seconds = divmod(rem, 60)
        self.log_timer_label.setText(f"{hours:02d}:{minutes:02d}:{seconds:02d}")

    # Live measurement update (called via queued signal from worker thread)
    def update_measurement(self, data):
        text = (f"V={data['voltage']:.2f} V   "
                f"I={data['current']:.2f} A   "
                f"P={data['power']:.2f} W")
        self.measure_label.setText(text)

    def on_read_error(self, message):
        print(f"Acquisition error: {message}")

    # Close
    def closeEvent(self, event):
        if os.environ.get("AC_TEST_MODE") != "1":
            reply = QMessageBox.question(
                self, "Exit", "Are you sure you want to exit?",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)

            if reply != QMessageBox.Yes:
                event.ignore()
                return

        if self.worker is not None:
            self.worker.stop()
            self.worker.wait(3000)
        self.controller.shutdown()
        event.accept()

    def run(self):
        self.show()
