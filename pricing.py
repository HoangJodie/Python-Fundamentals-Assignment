import re
from datetime import datetime, time, timedelta
from decimal import ROUND_CEILING, Decimal


CENT = Decimal("0.01")
DATETIME_FORMAT = "%Y-%m-%d %H:%M"


def normalize_plate(value):
    value = value.strip().upper()
    match = re.fullmatch(r"([0-9]{2}[A-Z])[ -]?([0-9]{5})", value)
    if not match:
        raise ValueError("Invalid car identity. Example: 59C-12345.")
    return "-".join(match.groups())


def validate_frequent_number(value):
    value = value.strip()
    if not value:
        return None
    if re.fullmatch(r"[0-9]{5}", value):
        weighted_sum = sum(int(digit) * weight for digit, weight in zip(value[:4], (5, 4, 3, 2)))
        if (-weighted_sum) % 11 == int(value[-1]):
            return value
    raise ValueError("Invalid frequent parking number.")


def parse_datetime(value):
    return datetime.strptime(value.strip(), DATETIME_FORMAT)


class ParkingTariff:
    DAY_RATES = {
        0: (10, 2), 1: (10, 2), 2: (10, 2), 3: (10, 2), 4: (10, 2),
        5: (3, 4), 6: (2, 8),
    }
    OVERNIGHT_RATE = Decimal("20")
    EVENING_RATE = Decimal("5")

    @staticmethod
    def _hours(start, end):
        return (end - start + timedelta(hours=1) - timedelta(microseconds=1)) // timedelta(hours=1)

    def calculate(self, arrival, departure, frequent_number=None):
        if departure <= arrival:
            raise ValueError("Leave time must be after arrival time.")

        frequent = validate_frequent_number(frequent_number or "") is not None
        day_discount = Decimal("0.90") if frequent else Decimal("1")
        off_peak_discount = Decimal("0.50") if frequent else Decimal("1")
        total = Decimal("0")
        midnight = datetime.combine(arrival.date(), time.min)

        while midnight < departure:
            morning = midnight + timedelta(hours=8)
            evening = midnight + timedelta(hours=17)
            next_midnight = midnight + timedelta(days=1)

            if max(arrival, midnight) < min(departure, morning):
                total += self.OVERNIGHT_RATE * off_peak_discount

            day_start, day_end = max(arrival, morning), min(departure, evening)
            if day_start < day_end:
                hours = self._hours(day_start, day_end)
                rate, max_hours = self.DAY_RATES[midnight.weekday()]
                total += rate * (min(hours, max_hours) + 2 * max(0, hours - max_hours)) * day_discount

            evening_start, evening_end = max(arrival, evening), min(departure, next_midnight)
            if evening_start < evening_end:
                total += self._hours(evening_start, evening_end) * self.EVENING_RATE * off_peak_discount

            midnight = next_midnight

        return total.quantize(CENT, rounding=ROUND_CEILING)