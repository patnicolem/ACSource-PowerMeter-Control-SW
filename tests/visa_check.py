import pyvisa
import yaml

# Load config
with open("config/settings.yaml", "r") as f:
    config = yaml.safe_load(f)

rm = pyvisa.ResourceManager()

# Extract only configured instruments
resources = [
    config["instruments"]["ac_source"]["resource"],
    config["instruments"]["power_meter"]["resource"]
]

print("Testing configured VISA resources:\n")

for r in resources:
    try:
        inst = rm.open_resource(r)

        inst.timeout = 5000

        # If SERIAL (ASRL), configure first
        if "ASRL" in r:
            print(f"{r} → Configuring serial settings...")

            inst.baud_rate = 115200
            inst.data_bits = 8
            inst.parity = pyvisa.constants.Parity.none
            inst.stop_bits = pyvisa.constants.StopBits.one
            inst.write_termination = '\n'
            inst.read_termination = '\n'

        response = inst.query("*IDN?")
        print(f"{r} → {response}")

    except Exception as e:
        print(f"{r} → Failed ({e})")