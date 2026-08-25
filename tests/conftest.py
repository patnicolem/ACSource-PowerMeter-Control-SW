import os
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["AC_TEST_MODE"] = "1"  # skip exit confirmation dialogs in UI tests

from controllers.test_controller import TestController
from infrastructure.data_logger import DataLogger
from instruments.mock_ac_source import MockACSource
from instruments.mock_power_meter import MockPowerMeter

MARKETS = {
    "US": {"voltage": 120, "frequency": 60},
    "EU": {"voltage": 230, "frequency": 50},
    "JP": {"voltage": 100, "frequency": 50},
}


@pytest.fixture
def mock_ac():
    return MockACSource()


@pytest.fixture
def mock_pm():
    return MockPowerMeter()


@pytest.fixture
def logger(tmp_path):
    return DataLogger(str(tmp_path / "test_log.csv"))


@pytest.fixture
def controller(mock_ac, mock_pm, logger):
    ctrl = TestController(
        mock_ac, mock_pm, logger,
        markets=MARKETS,
        pm_voltage_range=300,
        pm_current_range=5,
        pm_update_rate="100ms",
        logging_interval_ms=100,
    )
    yield ctrl


class FakeVISA:
    """Fake VISA resource that records writes and returns scripted query responses."""

    def __init__(self, query_responses=None):
        self.written = []
        self.query_responses = list(query_responses or [])
        self.closed = False

    def write(self, cmd):
        self.written.append(cmd)

    def query(self, cmd):
        self.written.append(cmd)
        if self.query_responses:
            return self.query_responses.pop(0)
        return ""

    def close(self):
        self.closed = True


@pytest.fixture
def fake_visa():
    return FakeVISA
