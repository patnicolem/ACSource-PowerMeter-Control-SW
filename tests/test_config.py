import os
import sys

import pytest
import yaml

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from main import load_config


@pytest.fixture
def config_file(tmp_path):
    def _write(content):
        path = tmp_path / "settings.yaml"
        path.write_text(content)
        return str(path)

    return _write


VALID = """
simulation: true
instruments:
  ac_source:
    resource: "ASRL13::INSTR"
  power_meter:
    resource: "TCPIP0::192.168.0.100::inst0::INSTR"
    voltage_range: 300
    current_range: 5
    update_rate: "100ms"
logging:
  interval_ms: 100
markets:
  US: { voltage: 120, frequency: 60 }
  EU: { voltage: 230, frequency: 50 }
"""


def test_valid_config_loads(config_file):
    config = load_config(config_file(VALID))
    assert config["instruments"]["ac_source"]["resource"] == "ASRL13::INSTR"
    assert set(config["markets"].keys()) == {"US", "EU"}
    assert config["logging"]["interval_ms"] == 100


def test_real_config_loads():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    config = load_config(os.path.join(root, "config", "settings.yaml"))
    expected = ["AU", "CN", "EU", "IN", "JP-50HZ", "JP-60HZ", "KR", "UK", "US"]
    assert sorted(config["markets"].keys()) == expected


def test_missing_ac_resource_raises(config_file):
    content = VALID.replace('resource: "ASRL13::INSTR"', "")
    with pytest.raises(KeyError, match="ac_source.resource"):
        load_config(config_file(content))


def test_missing_power_meter_resource_raises(config_file):
    content = VALID.replace("power_meter:\n    resource: \"TCPIP0::192.168.0.100::inst0::INSTR\"", "power_meter:")
    with pytest.raises(KeyError, match="power_meter.resource"):
        load_config(config_file(content))


def test_missing_markets_section_raises(config_file):
    content = "\n".join(l for l in VALID.splitlines() if not l.startswith(("markets:", "  US:", "  EU:")))
    with pytest.raises(KeyError, match="markets"):
        load_config(config_file(content))


def test_market_missing_field_raises(config_file):
    content = VALID.replace("US: { voltage: 120, frequency: 60 }", "US: { voltage: 120 }")
    with pytest.raises(KeyError, match="'US' is missing 'frequency'"):
        load_config(config_file(content))


def test_non_positive_interval_raises(config_file):
    content = VALID.replace("interval_ms: 100", "interval_ms: 0")
    with pytest.raises(ValueError, match="interval_ms"):
        load_config(config_file(content))


def test_simulation_flag_read(config_file):
    config = load_config(config_file(VALID))
    assert config["simulation"] is True

    content = VALID.replace("simulation: true", "simulation: false")
    config = load_config(config_file(content))
    assert config["simulation"] is False


def test_missing_simulation_flag_raises(config_file):
    content = VALID.replace("simulation: true\n", "")
    with pytest.raises(KeyError, match="simulation"):
        load_config(config_file(content))


def test_invalid_simulation_flag_raises(config_file):
    content = VALID.replace("simulation: true", "simulation: yes-please")
    with pytest.raises(KeyError, match="simulation"):
        load_config(config_file(content))
