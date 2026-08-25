class BaseInstrument:

    def __init__(self, visa_resource):
        self.instrument = visa_resource

    def write(self, cmd):
        print(f">>{cmd}")  #debug logging
        self.instrument.write(cmd)

    def query(self, cmd):
        print(f">>{cmd}")  #debug logging
        try: #add time-out safe query
            return self.instrument.query(cmd)
        except Exception as e:
            raise Exception(f"Query failed : {cmd} -> {str(e)}")

    def identify(self):
        return self.query("*IDN?")

    def reset(self):
        self.write("*RST")

    def check_error(self):
        while True:
            err = self.query("SYST:ERR?")
            if err.startswith("0"):
                break
            else:
                raise Exception(err)

    def wait_opc(self): 
        self.query("*OPC?")

    def initialize(self):
        print("Initializing instrument...")
        self.reset()


    def close(self):
        print("Closing instrument connection...")
        try:
            self.instrument.close()
        except Exception as e:
            print(f"Error closing instrument: {e}")


