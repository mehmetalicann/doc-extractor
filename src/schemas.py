"""Pydantic v2 schemas and validators for Turkish invoice extraction."""

from datetime import date as dt_date
from pydantic import BaseModel, Field, field_validator


class InvoiceItem(BaseModel):
    """Single line item extracted from an invoice."""

    name: str = Field(description="Product or service description")
    quantity: float | None = Field(default=None, ge=0, description="Item quantity")
    unit_price: float | None = Field(default=None, ge=0, description="Unit price as float")
    total: float | None = Field(default=None, ge=0, description="Line total amount as float")


class InvoiceData(BaseModel):
    """Structured representation of core Turkish invoice fields."""

    vendor: str | None = Field(default=None, description="Seller company or person name")
    buyer: str | None = Field(default=None, description="Buyer or customer name")
    invoice_no: str | None = Field(default=None, description="Invoice identifier")
    date: str | None = Field(default=None, description="Invoice date normalized to YYYY-MM-DD")
    items: list[InvoiceItem] = Field(default_factory=list, description="Extracted invoice line items")
    tax_amount: float | None = Field(default=None, ge=0, description="Total VAT/KDV amount")
    total_amount: float | None = Field(default=None, ge=0, description="Grand total amount")

    @field_validator("date")
    @classmethod
    def validate_iso_date(cls, value: str | None) -> str | None:
        """Ensure non-null dates strictly follow YYYY-MM-DD calendar format."""
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        if len(cleaned) != 10:
            raise ValueError("date must be in YYYY-MM-DD format")
        dt_date.fromisoformat(cleaned)
        return cleaned
