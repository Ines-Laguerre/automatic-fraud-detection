"""Data contract of a transaction received from the real-time API."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

Category = Literal[
    "entertainment",
    "food_dining",
    "gas_transport",
    "grocery_net",
    "grocery_pos",
    "health_fitness",
    "home",
    "kids_pets",
    "misc_net",
    "misc_pos",
    "personal_care",
    "shopping_net",
    "shopping_pos",
    "travel",
]


class Transaction(BaseModel):
    """One transaction as sent by the API, checked field by field."""

    model_config = ConfigDict(strict=True, extra="ignore", frozen=True)

    api_index: int = Field(ge=0)
    trans_num: str = Field(pattern=r"^[0-9a-f]{32}$")
    current_time: int = Field(gt=0)
    amt: float = Field(gt=0)
    category: Category
    merchant: str = Field(min_length=1)
    state: str = Field(pattern=r"^[A-Z]{2}$")
    is_fraud: Literal[0, 1]
    cc_num: int
    first: str
    last: str
    gender: str
    street: str
    city: str
    zip: int
    lat: float
    long: float
    city_pop: int
    job: str
    dob: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    merch_lat: float
    merch_long: float


def validate_record(record: dict) -> Transaction | str:
    """Return the validated transaction, or the reason why it is rejected."""
    try:
        return Transaction.model_validate(record)
    except ValidationError as error:
        # Built from field and message only: str(error) would copy personal values.
        return "; ".join(
            f"{'.'.join(map(str, detail['loc']))}: {detail['msg']}"
            for detail in error.errors()
        )
