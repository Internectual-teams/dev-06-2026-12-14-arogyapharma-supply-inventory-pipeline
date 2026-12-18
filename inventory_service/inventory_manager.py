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