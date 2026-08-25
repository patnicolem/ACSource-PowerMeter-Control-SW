import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from conftest import FakeVISA
from instruments.ac_source import ACSource


@pytest.fixture
def ac():
    resource = FakeVISA()
    resource.resource_name = "ASRL13::INSTR"
    return ACSource(resource)


def test_configure_sends_voltage_and_frequency(ac):
    ac.configure({"voltage": 230, "frequency": 50})

    written = ac.instrument.written
    assert "OUTP:VOLT:AC 230" in written
    assert "OUTP:FREQ 50" in written


def test_configure_turns_output_off_first(ac):
    ac.configure({"voltage": 230, "frequency": 50})
    written = ac.instrument.written

    assert written.index("OUTP OFF") < written.index("OUTP:VOLT:AC 230")


def test_output_on_off(ac):
    ac.output_on()
    ac.output_off()

    written = ac.instrument.written
    assert "OUTP ON" in written
    assert "OUTP OFF" in written[-1]


def test_set_limits_defaults(ac):
    ac.set_limits()
    written = ac.instrument.written

    assert "SYST:VOLT:AC:HIGH 310" in written
    assert "SYST:VOLT:AC:LOW 0" in written
    assert "SYST:FREQ:HIGH 1200" in written
    assert "SYST:FREQ:LOW 5" in written


def test_close_turns_output_off_and_unlocks_before_closing(ac):
    resource = ac.instrument
    ac.close()

    written = resource.written
    assert "OUTP OFF" in written
    assert "SYST:LOCK OFF" in written
    assert written.index("OUTP OFF") < written.index("SYST:LOCK OFF")
    assert resource.closed
