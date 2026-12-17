from datetime import datetime
from pathlib import Path

from parking import ParkingSystem
from pricing import parse_datetime


def park(system):
    arrival = parse_datetime(input("Arrival time (YYYY-MM-DD HH:MM): "))
    plate = input("Car identity: ")
    frequent_number = input("Frequent parking number (optional): ")
    planned = input("Planned hours (optional, whole number): ").strip()
    planned_hours = int(planned) if planned else None
    plate, estimate = system.park(plate, arrival, frequent_number, planned_hours)
    print(f"Car {plate} parked.")
    if estimate is not None:
        print(f"Estimated fee: ${estimate:.2f}")


def pickup(system):
    plate = input("Car identity: ")
    leave = input("Leave time (YYYY-MM-DD HH:MM, Enter for now): ").strip()
    departure = parse_datetime(leave) if leave else datetime.now()
    fee, credit_used = system.quote(plate, departure)
    print(f"Parking fee: ${fee:.2f}")
    print(f"Credit applied: ${credit_used:.2f}")
    print(f"Amount due: ${fee - credit_used:.2f}")

    while True:
        payment = input("Payment amount (Enter to cancel): ").strip()
        if not payment:
            return
        try:
            credit = system.pickup(plate, departure, payment)
        except ValueError as error:
            print(f"Error: {error}")
        else:
            print(f"Pickup completed. Available credit: ${credit:.2f}")
            return


def history(system):
    report = system.export_history(input("Car identity: "))
    print(f"History exported to {report}")


def main():
    root = Path(__file__).resolve().parent
    system = ParkingSystem(root / "data" / "parking.json", root / "reports")
    options = {"1": park, "in": park, "2": pickup, "out": pickup, "3": history, "history": history}
    while True:
        try:
            print("\n1. Park (in)\n2. Pickup (out)\n3. History\n0. Exit")
            choice = input("Option: ").strip().lower()
            if choice in {"0", "exit"}:
                break
            action = options.get(choice)
            if action is None:
                print("Invalid option.")
            else:
                action(system)
        except (ValueError, OSError, OverflowError) as error:
            print(f"Error: {error}")
        except (EOFError, KeyboardInterrupt):
            print()
            break


if __name__ == "__main__":
    main()