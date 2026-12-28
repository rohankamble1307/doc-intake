"""The fields we extract, and the business rules that decide what a human must check."""

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field, ValidationError

CENT = Decimal("0.01")


class LineItem(BaseModel):
    description: str
    amount: Decimal


class Invoice(BaseModel):
    vendor_name: str = Field(min_length=1)
    invoice_number: str = Field(min_length=1)
    invoice_date: date
    due_date: date | None = None
    line_items: list[LineItem] = Field(min_length=1)
    tax: Decimal = Decimal(0)
    total: Decimal = Field(gt=0)


def invoice_key(inv: Invoice) -> str:
    return f"{inv.vendor_name.strip().casefold()}|{inv.invoice_number.strip().casefold()}"


def parse(data: dict) -> tuple[Invoice | None, list[str]]:
    try:
        return Invoice.model_validate(data), []
    except ValidationError as error:
        return None, [
            f"{'.'.join(str(p) for p in e['loc'])}: missing or invalid" for e in error.errors()
        ]


def rule_failures(inv: Invoice, known_vendors: set[str], today: date | None = None) -> list[str]:
    """Empty list = safe to write without a human."""
    reasons = []
    if abs(sum((li.amount for li in inv.line_items), Decimal(0)) + inv.tax - inv.total) > CENT:
        reasons.append("line items + tax do not add up to total")
    if inv.vendor_name.strip().casefold() not in known_vendors:
        reasons.append("unknown vendor")
    if inv.invoice_date > (today or date.today()):
        reasons.append("invoice date is in the future")
    if inv.due_date and inv.due_date < inv.invoice_date:
        reasons.append("due date is before invoice date")
    return reasons
