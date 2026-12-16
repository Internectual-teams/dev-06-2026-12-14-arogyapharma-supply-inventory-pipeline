
from datetime import datetime


class MedicineBatch:
    def __init__(self, batch_id, medicine_name, category, quantity, expiry_date):

        # Validate batch ID
        if not isinstance(batch_id, str) or not batch_id.strip():
            raise ValueError("Batch ID cannot be empty")

        # Validate medicine name
        if not isinstance(medicine_name, str) or not medicine_name.strip():
            raise ValueError("Medicine name cannot be empty")

        # Validate category
        if not isinstance(category, str) or not category.strip():
            raise ValueError("Category cannot be empty")

        # Validate quantity
        if type(quantity) is not int or quantity < 0:
            raise ValueError("Quantity must be a non-negative integer")

        # Validate expiry date
        if not isinstance(expiry_date, str):
            raise ValueError("Expiry date must be a string")

        try:
            datetime.strptime(expiry_date, "%Y-%m-%d")
        except ValueError:
            raise ValueError("Expiry date must use YYYY-MM-DD format")

        # Store medicine batch details
        self.batch_id = batch_id.strip()
        self.medicine_name = medicine_name.strip()
        self.category = category.strip()
        self.quantity = quantity
        self.expiry_date = expiry_date

    def to_dict(self):
        """Convert medicine batch information into a dictionary."""
        return {
            "batch_id": self.batch_id,
            "medicine_name": self.medicine_name,
            "category": self.category,
            "quantity": self.quantity,
            "expiry_date": self.expiry_date
        }

    def __repr__(self):
        return (
            f"MedicineBatch(batch_id='{self.batch_id}', "
            f"medicine_name='{self.medicine_name}')"
        )
