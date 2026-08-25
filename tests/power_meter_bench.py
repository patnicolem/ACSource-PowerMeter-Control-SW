import yaml
import time

from infrastructure.visa_manager import VisaManager
from infrastructure.data_logger import DataLogger
from instruments.power_meter import PowerMeter

def main():
    print("Start script")
    #load the configuration for power meter resource
    with open("config/settings.yaml", "r") as f:
        config = yaml.safe_load(f)

    print("Loading config...")
    print("Config loaded ", config)
    resource_name = config["instruments"]["power_meter"]["resource"]
    print("Resource ", resource_name)
    
    #initialize VISA
    vm = VisaManager()
    resource = vm.open(resource_name)

    #initialize logger
    logger = DataLogger("power_meter_log.csv")

    #initialize power meter
    pm = PowerMeter(resource, logger=logger)

    try:
        print("\n ===INITIALIZING POWER METER ===")
        pm.initialize()

        print("\n ===START LOGGING ===")
        logger.start_logging()

        print("\n ===ACQUIRING DATA ===")
        data = pm.acquire(duration=10)

        print("\n=== STOP LOGGING ===")
        logger.stop_logging()

        print("\n===SAMPLE DATA====")
        for d in data[:5]:
            print(d)

    except Exception as e:
        print(f"\n ERROR: {e}")

    finally:
        print("\n===CLOSING CONNECTION===")
        pm.close()

if __name__ == "__main__":
    main()







