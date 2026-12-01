
from typing import Literal

from pydantic import BaseModel, Field, model_validator


AustralianState = Literal[
    "NSW", "VIC", "QLD", "WA",
    "SA", "TAS", "ACT", "NT",
]

PropertyType = Literal[
    "house", "townhouse", "apartment", "unit",
]


class BuyerRequirements(BaseModel):
    suburb: str | None = Field(
        default=None,
        min_length=2,
        max_length=80,
    )

    state: AustralianState | None = None

    postcode: str | None = Field(
        default=None,
        pattern=r"^\d{4}$",
    )

    property_type: PropertyType | None = None

    budget_min: float | None = Field(
        default=None,
        ge=0,
    )

    budget_max: float | None = Field(
        default=None,
        ge=0,
    )

    min_bedrooms: int = Field(
        default=0,
        ge=0,
        le=20,
    )

    min_bathrooms: int = Field(
        default=0,
        ge=0,
        le=20,
    )

    @model_validator(mode="after")
    def check_budget_range(self):
        if (
            self.budget_min is not None
            and self.budget_max is not None
            and self.budget_min > self.budget_max
        ):
            raise ValueError(
                "Minimum budget cannot exceed maximum budget."
            )

        return self
