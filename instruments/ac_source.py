from instruments.base_instrument import BaseInstrument
import time
import pyvisa

class ACSource(BaseInstrument):


    def initialize(self):

        # Detect if serial connection
        resource_name = str(self.instrument.resource_name)

        if "ASRL" in resource_name:
            print("Configuring serial settings for AC Source...")

            self.instrument.baud_rate = 115200
            self.instrument.data_bits = 8
            self.instrument.parity = pyvisa.constants.Parity.none
            self.instrument.stop_bits = pyvisa.constants.StopBits.one
            self.instrument.write_termination = '\n'
            self.instrument.read_termination = '\n'

            self.instrument.timeout = 5000

        super().initialize()

        idn = self.identify()
        print(f"Connected to AC Source: {idn}")


        # load file
        self.write('MAN:FILE:LOAD "TEST1"')
        print("Loading file...")
        time.sleep(1)

        
        # apply default restrictions
        self.set_limits()

        # lock AC Source
        self.lock("ON")

        # ensure output is off for safety
        self.output_off()

        print("AC Source initialized.")

    #closing
    def close(self):
        try:
            self.output_off()
            self.lock("OFF")
            print("AC Source output off and unlocked.")
        except Exception as e:
            print(f"Warning during close: {e}")

        super().close()

    #control lock
    def lock(self, state):
        """
        state = "ON" or "OFF"
        """
        self.write(f"SYST:LOCK {state}")
        print(f"System lock set to: {state}")

    #protection limits settings
    def set_limits(self, v_high=310, v_low=0, f_high=1200, f_low=5):
        self.write(f"SYST:VOLT:AC:HIGH {v_high}")
        self.write(f"SYST:VOLT:AC:LOW {v_low}")
        self.write(f"SYST:FREQ:HIGH {f_high}")
        self.write(f"SYST:FREQ:LOW {f_low}")

        print("Protection limits configured.")

    #configure using settings from UI
    def configure(self, settings):
        """
        UI-driven config:
        settings = {
            "voltage": 230,
            "frequency": 60
        }
        """
        #turn off before changing settings
        self.output_off()
        time.sleep(0.5)

        voltage = settings.get("voltage")
        frequency = settings.get("frequency")

        if voltage is not None:
            self.write(f"OUTP:VOLT:AC {voltage}")
            self.write(f"OUTP:FREQ {frequency}")

        print("AC Source configured")

    #output control
    def output_on(self):
        self.write("OUTP ON")

    def output_off(self):
        self.write("OUTP OFF")
