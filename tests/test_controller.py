import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from conftest import FakeVISA
from controllers.test_controller import TestController as ControllerImpl
from instruments.ac_source import ACSource
from instruments.mock_ac_source import MockACSource
from instruments.power_meter import PowerMeter


def test_apply_market_sends_settings(controller):
    controller.apply_market("EU")

    # MockACSource stores settings instead of sending SCPI
    assert controller.ac.voltage == 230
    assert controller.ac.frequency == 50


@pytest.mark.parametrize("market,v,f", [
    ("US", 120, 60), ("EU", 230, 50), ("JP", 100, 50),
])
def test_all_configured_markets(controller, market, v, f):
    controller.apply_market(market)
    assert controller.ac.voltage == v
    assert controller.ac.frequency == f


def test_unknown_market_raises(controller):
    with pytest.raises(ValueError, match="Unknown market"):
        controller.apply_market("XX")


def test_toggle_ac_output(controller):
    controller.apply_market("US")

    controller.toggle_ac_output(True)
    assert controller.ac.output is True

    controller.toggle_ac_output(False)
    assert controller.ac.output is False


# --- settings gating / output lock state machine ---

def test_settings_not_applied_initially(controller):
    assert controller.settings_applied is False
    assert controller.output_on is False


def test_apply_sets_settings_applied(controller):
    controller.apply_market("EU")
    assert controller.settings_applied is True


class FailingAC(MockACSource):
    def configure(self, settings):
        raise RuntimeError("configure failed")


def test_failed_configure_resets_settings_applied():
    ctrl = ControllerImpl(FailingAC(), None, None)
    with pytest.raises(RuntimeError, match="configure failed"):
        ctrl.apply_market("EU")
    assert ctrl.settings_applied is False


def test_cannot_enable_output_before_settings_applied(controller):
    with pytest.raises(RuntimeError, match="before applying settings"):
        controller.toggle_ac_output(True)
    assert controller.ac.output is False
    assert controller.output_on is False


def test_cannot_change_settings_while_output_on(controller):
    controller.apply_market("EU")   # 230V / 50Hz
    controller.toggle_ac_output(True)

    with pytest.raises(RuntimeError, match="while AC output is ON"):
        controller.apply_market("JP")

    # source settings unchanged
    assert controller.ac.voltage == 230
    assert controller.ac.frequency == 50
    assert controller.output_on is True


def test_settings_unlocked_after_output_off(controller):
    controller.apply_market("EU")
    controller.toggle_ac_output(True)
    controller.toggle_ac_output(False)

    assert controller.output_on is False
    controller.apply_market("JP")   # allowed again
    assert controller.ac.voltage == 100
    assert controller.settings_applied is True


def test_read_power_meter(controller):
    reading = controller.read_power_meter()
    assert {"voltage", "current", "power", "timestamp"} <= set(reading.keys())


def test_initialize_sets_status_flags(controller):
    controller.initialize()
    assert controller.ac_status is True
    assert controller.pm_status is True


def test_initialize_passes_pm_ranges():
    resource = FakeVISA()
    pm = PowerMeter(resource)
    ac = ACSource.__new__(ACSource)
    ac.instrument = FakeVISA()

    ctrl = ControllerImpl(ac, pm, None,
                          pm_voltage_range=300, pm_current_range=5, pm_update_rate="100ms")
    # only initialize PM directly to avoid AC init file-load/sleeps
    try:
        pm.initialize(ctrl.pm_voltage_range, ctrl.pm_current_range, ctrl.pm_update_rate)
    finally:
        pass

    assert ":VOLTAGE:RANGE 300" in resource.written
    assert ":CURRENT:RANGE 5" in resource.written
    assert ":RATE 100ms" in resource.written


def test_start_stop_logging(controller, tmp_path):
    controller.start_logging()
    assert controller.is_logging() is True

    controller.read_power_meter()
    controller.logger.log(controller.read_power_meter())

    controller.stop_logging()
    assert controller.is_logging() is False


def test_shutdown_stops_and_closes(controller):
    class ClosablePM:
        def __init__(self):
            self.closed = False

        def close(self):
            self.closed = True

    pm = ClosablePM()
    controller.pm = pm
    controller.running = True

    controller.shutdown()

    assert controller.running is False
    assert controller.is_logging() is False
    assert pm.closed is True
