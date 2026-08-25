import os
import sys
import yaml

from infrastructure.visa_manager import VisaManager
from infrastructure.data_logger import DataLogger
from instruments.ac_source import ACSource
from instruments.power_meter import PowerMeter
from controllers.test_controller import TestController
from ui.main_ui import MainUI
from datetime import datetime
from PyQt5.QtWidgets import QApplication

REQUIRED_KEYS = ["instruments.ac_source.resource", "instruments.power_meter.resource"]


def get_config_path():
    # works both from source and inside a frozen (PyInstaller) executable
    base = getattr(sys, "_MEIPASS", os.path.abspath("."))
    return os.path.join(base, "config", "settings.yaml")


def load_config(path=None):
    if path is None:
        path = get_config_path()
    with open(path, "r") as f:
        config = yaml.safe_load(f)

    #validate required keys
    for key in REQUIRED_KEYS:
        node = config
        for part in key.split("."):
            if not isinstance(node, dict) or part not in node:
                raise KeyError(f"Missing required config key: {key}")
            node = node[part]

    #validate simulation flag
    if "simulation" not in config or not isinstance(config["simulation"], bool):
        raise KeyError("Missing or invalid config key: simulation (must be true/false)")

    #validate markets
    markets = config.get("markets")
    if not markets:
        raise KeyError("Missing required config section: markets")
    for code, settings in markets.items():
        for field in ("voltage", "frequency"):
            if field not in settings:
                raise KeyError(f"Market '{code}' is missing '{field}'")

    #validate logging interval
    interval_ms = int(config.get("logging", {}).get("interval_ms", 100))
    if interval_ms <= 0:
        raise ValueError(f"logging.interval_ms must be positive, got {interval_ms}")

    return config


def main():
    print("Starting system...")

    config = load_config()

    pm_config = config["instruments"]["power_meter"]

    if config["simulation"]:
        from instruments.mock_ac_source import MockACSource
        from instruments.mock_power_meter import MockPowerMeter

        ac = MockACSource()
        pm = MockPowerMeter()
        print("Running in simulation mode...")

    else:
        vm = VisaManager()

        ac = ACSource(vm.open(config["instruments"]["ac_source"]["resource"]))
        pm = PowerMeter(vm.open(pm_config["resource"]))

    filename = f"log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    logger = DataLogger(filename)

    logging_cfg = config.get("logging", {})
    interval_ms = int(logging_cfg.get("interval_ms", 100))

    controller = TestController(
        ac, pm, logger,
        markets=config.get("markets"),
        pm_voltage_range=pm_config.get("voltage_range"),
        pm_current_range=pm_config.get("current_range"),
        pm_update_rate=pm_config.get("update_rate"),
        logging_interval_ms=interval_ms,
    )

    print("System initialized successfully.")

    app = QApplication(sys.argv)
    ui = MainUI(controller)
    ui.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Fatal error: {e}")
