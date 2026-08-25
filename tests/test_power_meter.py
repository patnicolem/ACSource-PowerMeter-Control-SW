import math
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from conftest import FakeVISA
from instruments.power_meter import PowerMeter


@pytest.fixture
def pm():
    resource = FakeVISA()
    meter = PowerMeter(resource)
    yield meter
    meter.instrument.written.clear()


def test_configure_sends_ranges_and_rate(pm):
    pm.configure(voltage_range=300, current_range=5, update_rate="100ms")

    written = pm.instrument.written
    assert ":VOLTAGE:RANGE 300" in written
    assert ":CURRENT:RANGE 5" in written
    assert ":RATE 100ms" in written


def test_configure_without_ranges_skips_commands(pm):
    pm.configure()

    written = pm.instrument.written
    assert not any(":VOLTAGE:RANGE" in c for c in written)
    assert not any(":CURRENT:RANGE" in c for c in written)


def test_configure_sets_measurement_items_and_continuous(pm):
    pm.configure()
    written = pm.instrument.written

    assert ":NUMERIC:NORMAL:ITEM1 U" in written
    assert ":NUMERIC:NORMAL:ITEM2 I" in written
    assert ":NUMERIC:NORMAL:ITEM3 P" in written
    assert ":INIT:CONT ON" in written


def test_read_all_parses_values(pm):
    pm.instrument.query_responses = ["230.15,1.05,241.66"]

    reading = pm.read_all()

    assert reading["voltage"] == pytest.approx(230.15)
    assert reading["current"] == pytest.approx(1.05)
    assert reading["power"] == pytest.approx(241.66)
    assert "timestamp" in reading


def test_read_all_retries_on_nan_then_raises(pm):
    pm.instrument.query_responses = ["nan,nan,nan", "nan,nan,nan"]

    with pytest.raises(ValueError, match="range"):
        pm.read_all()


def test_read_all_nan_recovers_on_retry(pm):
    pm.instrument.query_responses = ["nan,nan,nan", "228.0,0.9,205.2"]

    reading = pm.read_all()
    assert reading["voltage"] == pytest.approx(228.0)


def test_read_all_invalid_response_raises(pm):
    pm.instrument.query_responses = ["230.5"]

    with pytest.raises(ValueError, match="Invalid response"):
        pm.read_all()


def test_close_stops_continuous_mode():
    resource = FakeVISA()
    meter = PowerMeter(resource)
    meter.close()

    assert ":INIT:CONT OFF" in resource.written
    assert resource.closed
