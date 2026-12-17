import json
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation

from pricing import CENT, DATETIME_FORMAT, ParkingTariff, normalize_plate, validate_frequent_number


class ParkingSystem:
    def __init__(self, data_file, report_dir):
        self.data_file = data_file
        self.report_dir = report_dir
        self.tariff = ParkingTariff()

    def _load(self):
        try:
            return json.loads(self.data_file.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}

    def _save(self, records):
        self.data_file.parent.mkdir(parents=True, exist_ok=True)
        temporary_file = self.data_file.with_suffix(".tmp")
        temporary_file.write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
        temporary_file.replace(self.data_file)

    @staticmethod
    def _find(records, plate):
        try:
            return records[plate]
        except KeyError:
            raise ValueError(f"Car not found: {plate}.") from None

    def park(self, plate, arrival, frequent_number="", planned_hours=None):
        plate = normalize_plate(plate)
        frequent_number = validate_frequent_number(frequent_number)
        if planned_hours is not None and (type(planned_hours) is not int or planned_hours <= 0):
            raise ValueError("Planned hours must be a positive whole number.")
        estimate = None
        if planned_hours is not None:
            estimate = self.tariff.calculate(arrival, arrival + timedelta(hours=planned_hours), frequent_number)
        records = self._load()
        car = records.setdefault(plate, {"active": None, "credit": "0.00", "history": []})
        if car["active"] is not None:
            raise ValueError(f"Car is already parked: {plate}.")
        car["active"] = {
            "arrival": arrival.isoformat(),
            "frequent_number": frequent_number,
            "planned_hours": planned_hours,
        }
        self._save(records)
        return plate, estimate

    def _quote(self, car, departure):
        active = car["active"]
        if active is None:
            raise ValueError("This car is not currently parked.")
        arrival = datetime.fromisoformat(active["arrival"])
        fee = self.tariff.calculate(arrival, departure, active["frequent_number"])
        credit = Decimal(car["credit"])
        return fee, min(fee, credit)

    def quote(self, plate, departure):
        return self._quote(self._find(self._load(), normalize_plate(plate)), departure)

    @staticmethod
    def _payment_amount(payment):
        try:
            amount = Decimal(payment)
            if amount.is_finite() and amount >= 0 and amount == amount.quantize(CENT):
                return amount.quantize(CENT)
        except InvalidOperation:
            pass
        raise ValueError("Enter a non-negative payment amount with no fractions of a cent.")

    def pickup(self, plate, departure, payment):
        plate = normalize_plate(plate)
        records = self._load()
        car = self._find(records, plate)
        fee, credit_used = self._quote(car, departure)
        amount = self._payment_amount(payment)
        amount_due = fee - credit_used
        if amount < amount_due:
            raise ValueError(f"Payment must be at least ${amount_due:.2f}.")

        remaining_credit = Decimal(car["credit"]) - credit_used + (amount - amount_due)
        car["history"].append({
            "arrival": car["active"]["arrival"],
            "departure": departure.isoformat(),
            "fee": str(fee),
            "payment": str(amount),
            "credit_used": str(credit_used),
        })
        car["active"] = None
        car["credit"] = str(remaining_credit)
        self._save(records)
        return remaining_credit

    def export_history(self, plate):
        plate = normalize_plate(plate)
        car = self._find(self._load(), plate)
        total = sum((Decimal(stay["fee"]) for stay in car["history"]), Decimal("0"))
        lines = [f"Total payment: ${total:.2f}", f"Available credits: ${car['credit']}", "Parked Dates:"]
        for stay in car["history"]:
            arrival = datetime.fromisoformat(stay["arrival"]).strftime(DATETIME_FORMAT)
            departure = datetime.fromisoformat(stay["departure"]).strftime(DATETIME_FORMAT)
            lines.append(f"{arrival} \u2013 {departure} ${stay['fee']}")

        self.report_dir.mkdir(parents=True, exist_ok=True)
        report = self.report_dir / f"{plate}.txt"
        report.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return report