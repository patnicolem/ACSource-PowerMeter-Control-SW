import yaml

from infrastructure.visa_manager import VisaManager
from instruments.ac_source import ACSource

def main():
    print("Start script")
    #load configuration
    with open("config/settings.yaml", "r") as f:
        config = yaml.safe_load(f)
    
    print("Loading config...")
    print("Config loaded ", config)
    resource_name = config["instruments"]["ac_source"]["resource"]
    print("Resource ", resource_name)

    #initialize VISA
    vm = VisaManager()
    print("Opening resource...")
    resource = vm.open(resource_name)
    print("Resource opened...")

    #create AC Source instance
    ac = ACSource(resource)

    try:
        print("\n===INITIALIZING AC SOURCE===")
        ac.initialize()

        print("\n===MANUAL CONTROL MODE===")

        while True:
            print("\nSelect an action:")
            print("1 - Configure Voltage & Frequency")
            print("2 - Output ON")
            print("3 - Output OFF")
            print("4 - Exit")

            choice = input("Enter choice: ").strip()

            #configure settings
            if choice == "1":
                try:
                    voltage = float(input("Enter voltage (V): "))
                    frequency = float(input("Enter frequency (Hz): "))

                    settings = {
                        "voltage" : voltage,
                        "frequency": frequency
                    }

                    ac.configure(settings)

                except ValueError:
                    print("Invalid input. Please enter numeric values")

            elif choice == "2":
                ac.output_on()
                print("Output turned ON.")

            elif choice == "3":
                ac.output_off()
                print("Output turned OFF.")

            elif choice == "4":
                print("Exiting test...")
                break
            
            else:
                print("Invalid selection. Try again.")

    except Exception as e:
        print(f"Error: {e}")

    finally:
        print("\n=== CLOSING AC SOURCE ===")
        ac.close()

if __name__ == "__main__":
    main()
