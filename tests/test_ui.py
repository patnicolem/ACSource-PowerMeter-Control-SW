import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from PyQt5.QtCore import Qt

import re

from ui.main_ui import MainUI


@pytest.fixture
def ui(qtbot, controller):
    window = MainUI(controller)
    qtbot.addWidget(window)
    window.show()

    yield window

    if window.worker is not None:
        window.worker.stop()
        window.worker.wait(3000)


def test_window_builds(ui):
    # either untouched or already showing a live sample from the worker
    assert re.fullmatch(r"No Data|V=\d+\.\d{2} V\s+I=\d+\.\d{2} A\s+P=\d+\.\d{2} W",
                        ui.measure_label.text())
    assert not ui.apply_btn.isEnabled()
    assert not ui.ac_btn.isEnabled()  # disabled until settings applied
    assert ui.log_btn.text() == "Start Logging"


def test_status_pills_reflect_controller(ui, controller):
    # both instruments initialized successfully by MainUI constructor
    assert controller.ac_status is True
    assert "#27a344" in ui.ac_status_label.styleSheet()
    assert "#27a344" in ui.pm_status_label.styleSheet()


def test_market_dropdown_contents(ui, controller):
    items = [ui.market_combo.itemText(i) for i in range(ui.market_combo.count())]
    assert items[0] == "-SELECT-"
    assert set(items[1:]) == set(controller.markets.keys())


def test_selecting_market_updates_preview_and_apply(ui):
    index = ui.market_combo.findText("EU")
    ui.market_combo.setCurrentIndex(index)

    assert "Voltage: 230 V" in ui.vf_label.text()
    assert "Frequency: 50 Hz" in ui.vf_label.text()
    assert ui.apply_btn.isEnabled()

    ui.market_combo.setCurrentIndex(0)
    assert not ui.apply_btn.isEnabled()


def test_apply_market_configures_source(ui, qtbot, controller):
    ui.market_combo.setCurrentIndex(ui.market_combo.findText("JP"))
    qtbot.mouseClick(ui.apply_btn, Qt.LeftButton)

    assert controller.ac.voltage == 100
    assert controller.ac.frequency == 50


def test_measurement_update_formats_readout(ui):
    ui.update_measurement({"voltage": 230.151, "current": 1.054, "power": 242.55})

    text = ui.measure_label.text()
    assert "V=230.15 V" in text
    assert "I=1.05 A" in text
    assert "P=242.55 W" in text


def _select_and_apply(ui, code):
    ui.market_combo.setCurrentIndex(ui.market_combo.findText(code))
    ui.apply_btn.click()


def test_ac_button_disabled_until_settings_applied(ui, controller):
    # clicking the disabled button must have no effect
    ui.ac_btn.click()
    assert controller.ac.output is False

    _select_and_apply(ui, "EU")
    assert ui.ac_btn.isEnabled()


def test_output_on_locks_market_settings(ui, controller):
    _select_and_apply(ui, "EU")
    ui.ac_btn.click()  # output ON

    assert controller.output_on is True
    assert not ui.market_combo.isEnabled()
    assert not ui.apply_btn.isEnabled()

    ui.ac_btn.click()  # output OFF

    assert controller.output_on is False
    assert ui.market_combo.isEnabled()
    assert ui.apply_btn.isEnabled()


def test_full_happy_path_lock_and_change(ui, controller):
    # select + apply EU, enable output
    _select_and_apply(ui, "EU")
    ui.ac_btn.click()
    assert controller.ac.voltage == 230

    # settings locked while ON - cannot even click Apply
    assert not ui.apply_btn.isEnabled()

    # turn off, change to JP and re-apply
    ui.ac_btn.click()
    _select_and_apply(ui, "JP")
    assert controller.ac.voltage == 100
    assert controller.ac.frequency == 50


def test_ac_toggle_calls_controller(ui, qtbot, controller):
    _select_and_apply(ui, "US")
    qtbot.mouseClick(ui.ac_btn, Qt.LeftButton)

    assert controller.output_on is True
    assert ui.ac_btn.text() == "AC Output ON"


def test_logging_toggle_calls_controller(ui, qtbot, controller):
    qtbot.mouseClick(ui.log_btn, Qt.LeftButton)

    assert controller.is_logging() is True
    assert ui.log_btn.text() == "Stop Logging"

    qtbot.mouseClick(ui.log_btn, Qt.LeftButton)

    assert controller.is_logging() is False
    assert ui.log_btn.text() == "Start Logging"


def test_worker_emits_at_configured_rate(ui, controller, qapp=None):
    from PyQt5.QtWidgets import QApplication

    app = QApplication.instance()
    received = []
    ui.worker.reading_ready.connect(received.append)

    deadline = time.time() + 1.3
    while time.time() < deadline:
        app.processEvents()
        time.sleep(0.01)

    gaps_ok = len(received) >= 8 and len(received) <= 25
    assert gaps_ok, f"Expected ~13 samples in 1.3s at 100ms interval, got {len(received)}"


# --- logging indicator + elapsed timer ---

def test_logging_indicator_initial_state(ui):
    assert not ui.logging_indicator.isVisibleTo(ui)
    assert ui.log_timer_label.text() == "00:00:00"
    assert not ui._blink_timer.isActive()
    assert not ui._elapsed_timer.isActive()


def test_logging_indicator_lifecycle(ui, controller):
    ui.log_btn.click()

    assert controller.is_logging() is True
    assert ui.logging_indicator.isVisibleTo(ui)
    assert ui._blink_timer.isActive()
    assert ui._elapsed_timer.isActive()

    ui.log_btn.click()

    assert controller.is_logging() is False
    assert not ui.logging_indicator.isVisibleTo(ui)
    assert ui.log_timer_label.text() == "00:00:00"
    assert not ui._blink_timer.isActive()
    assert not ui._elapsed_timer.isActive()


def test_elapsed_time_formatting(ui):
    ui.log_btn.click()

    ui._log_start_time = time.monotonic() - 3661  # 01:01:01
    ui._update_elapsed()
    assert ui.log_timer_label.text() == "01:01:01"

    ui._log_start_time = time.monotonic() - 59   # 00:00:59
    ui._update_elapsed()
    assert ui.log_timer_label.text() == "00:00:59"

    ui._log_start_time = time.monotonic() - 360000  # 100:00:00
    ui._update_elapsed()
    assert ui.log_timer_label.text() == "100:00:00"

    ui.log_btn.click()


def test_blink_indicator_toggles(ui):
    ui.log_btn.click()

    style_on = ui.logging_indicator.styleSheet()
    ui._blink_indicator()
    style_off = ui.logging_indicator.styleSheet()
    assert style_on != style_off
    ui._blink_indicator()
    assert ui.logging_indicator.styleSheet() == style_on

    ui.log_btn.click()
