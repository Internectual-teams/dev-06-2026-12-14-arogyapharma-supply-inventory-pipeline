
from datetime import datetime


class MedicineBatch:
    batch_id: str
    medicine_name: str
    category: str
    quantity: int
    expiry_date: str

    def __init__(
        self,
        batch_id: str,
        medicine_name: str,
        category: str,
        quantity: int,
        expiry_date: str
    ) -> None:

        if not isinstance(batch_id, str) or not batch_id.strip():
            raise ValueError("Batch ID cannot be empty")

        if not isinstance(medicine_name, str) or not medicine_name.strip():
            raise ValueError("Medicine name cannot be empty")

        if not isinstance(category, str) or not category.strip():
            raise ValueError("Category cannot be empty")

        if type(quantity) is not int or quantity < 0:
            raise ValueError("Quantity must be a non-negative integer")

        if not isinstance(expiry_date, str):
            raise ValueError("Expiry date must be a string")

        try:
            datetime.strptime(expiry_date, "%Y-%m-%d")
        except ValueError:
            raise ValueError("Expiry date must use YYYY-MM-DD format")

        self.batch_id = batch_id.strip()
        self.medicine_name = medicine_name.strip()
        self.category = category.strip()
        self.quantity = quantity
        self.expiry_date = expiry_date

    def to_dict(self) -> dict[str, str | int]:
        return {
            "batch_id": self.batch_id,
            "medicine_name": self.medicine_name,
            "category": self.category,
            "quantity": self.quantity,
            "expiry_date": self.expiry_date
        }

    def __repr__(self) -> str:
        return (
            f"MedicineBatch(batch_id='{self.batch_id}', "
            f"medicine_name='{self.medicine_name}')"
        )
"""Medicine batch data model."""

from dataclasses import dataclass


@dataclass
class MedicineBatch:
    product_id: str
    category: str
    stock_level: int
    expiry_date: str
    status: str

    def to_dict(self):
        return {
            "product_id": self.product_id,
            "category": self.category,
            "stock_level": self.stock_level,
            "expiry_date": self.expiry_date,
            "status": self.status
        }
