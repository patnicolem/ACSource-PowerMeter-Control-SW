import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from infrastructure.data_logger import DataLogger

SAMPLE = {
    "timestamp": "2026-08-25 21:27:54.176975",
    "voltage": 230.15,
    "current": 1.05,
    "power": 241.66,
}


def _read_rows(path):
    with open(path, newline="") as f:
        return list(csv.reader(f))


def test_log_flushes_each_row_to_disk(tmp_path):
    path = str(tmp_path / "log.csv")
    dl = DataLogger(path)
    dl.start_logging()

    dl.log(SAMPLE)

    rows = _read_rows(path)
    assert len(rows) == 2
    assert rows[1][1] == "230.15"

    dl.log({**SAMPLE, "voltage": 228.4})
    assert len(_read_rows(path)) == 3


def test_header_written_once(tmp_path):
    path = str(tmp_path / "log.csv")
    dl = DataLogger(path)
    dl.start_logging()
    dl.log(SAMPLE)
    dl.log(SAMPLE)
    dl.stop_logging()

    rows = _read_rows(path)
    assert rows[0] == ["Date & Time", "Voltage (V)", "Current (A)", "Power (W)"]
    assert len(rows) == 3


def test_is_logging_state(tmp_path):
    dl = DataLogger(str(tmp_path / "log.csv"))

    assert dl.is_logging() is False

    dl.start_logging()
    assert dl.is_logging() is True

    dl.stop_logging()
    assert dl.is_logging() is False


def test_log_disabled_writes_nothing(tmp_path):
    path = str(tmp_path / "log.csv")
    dl = DataLogger(path)

    dl.log(SAMPLE)

    assert not os.path.exists(path)


def test_stop_logging_reopens_appends(tmp_path):
    path = str(tmp_path / "log.csv")
    dl = DataLogger(path)
    dl.start_logging()
    dl.log(SAMPLE)
    dl.stop_logging()

    dl.start_logging()
    dl.log({**SAMPLE, "voltage": 225.0})
    dl.stop_logging()

    rows = _read_rows(path)
    assert len(rows) == 3
