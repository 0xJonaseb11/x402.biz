from decimal import Decimal


def normalize_budget(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.000001"))
