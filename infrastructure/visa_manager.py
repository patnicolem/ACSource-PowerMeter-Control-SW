import pyvisa

class VisaManager:
    def __init__(self):
        self.rm = pyvisa.ResourceManager()

    def open(self, resource):
        inst = self.rm.open_resource(resource)
        inst.timeout = 5000
        inst.write_termination = '\n'
        inst.read_termination = '\n'
        return inst