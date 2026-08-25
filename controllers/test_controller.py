class TestController:

    DEFAULT_MARKETS = {
        "US": {"voltage": 120, "frequency": 60},
        "EU": {"voltage": 230, "frequency": 50},
        "JP": {"voltage": 100, "frequency": 50}
    }

    def __init__(self, ac, pm, logger, markets=None,
                 pm_voltage_range=None, pm_current_range=None,
                 pm_update_rate=None, logging_interval_ms=100):
        self.ac = ac
        self.pm = pm
        self.logger = logger
        self.markets = markets if markets else self.DEFAULT_MARKETS

        self.pm_voltage_range = pm_voltage_range
        self.pm_current_range = pm_current_range
        self.pm_update_rate = pm_update_rate
        self.logging_interval_ms = logging_interval_ms

        self.ac_status = False
        self.pm_status = False
        self.running = True

        self.settings_applied = False
        self.output_on = False

    #instruments initialization
    def initialize(self):
        try:
            self.ac.initialize()
            self.ac_status = True
        except:
            self.ac_status= False

        try:
            self.pm.initialize(
                self.pm_voltage_range, self.pm_current_range, self.pm_update_rate)
            self.pm_status = True
        except:
            self.pm_status = False

    #apply market settings
    def apply_market(self, market):
        if self.output_on:
            raise RuntimeError("Cannot change settings while AC output is ON")

        settings = self.markets.get(market)
        if not settings:
            raise ValueError(f"Unknown market: {market}")

        try:
            self.ac.configure(settings)
            self.settings_applied = True
        except Exception:
            self.settings_applied = False
            raise

    #toggle ac output
    def toggle_ac_output(self, state):
        if state and not self.settings_applied:
            raise RuntimeError("Cannot turn AC output ON before applying settings")

        if state:
            self.ac.output_on()
        else:
            self.ac.output_off()

        self.output_on = state

    #read power meter
    def read_power_meter(self):
        return self.pm.read_all()

    #logging control
    def start_logging(self):
        self.logger.start_logging()

    def stop_logging(self):
        self.logger.stop_logging()

    def is_logging(self):
        return self.logger.is_logging()

    #shutdown
    def shutdown(self):
        self.running = False
        self.logger.stop_logging()
        try:
            self.ac.close()
        finally:
            self.pm.close()
