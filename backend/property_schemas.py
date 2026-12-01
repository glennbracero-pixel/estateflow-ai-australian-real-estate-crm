
from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


AustralianState = Literal[
    "NSW", "VIC", "QLD", "WA",
    "SA", "TAS", "ACT", "NT",
]

PropertyType = Literal[
    "house", "townhouse", "apartment", "unit",
]

ListingStatus = Literal[
    "available", "under_offer", "sold",
]

ViewingStatus = Literal[
    "requested", "confirmed", "completed", "cancelled",
]


class PropertyCreate(BaseModel):
    address: str = Field(min_length=5, max_length=200)
    suburb: str = Field(min_length=2, max_length=80)
    state: AustralianState
    postcode: str = Field(pattern=r"^\d{4}$")
    property_type: PropertyType
    bedrooms: int = Field(ge=0, le=20)
    bathrooms: int = Field(ge=0, le=20)
    price_aud: float = Field(gt=0, le=100_000_000)
    listing_status: ListingStatus = "available"

    @model_validator(mode="after")
    def check_postcode_matches_state(self):
        postcode = int(self.postcode)

        postcode_ranges = {
            "NSW": [(1000, 2599), (2619, 2899), (2921, 2999)],
            "VIC": [(3000, 3999)],
            "QLD": [(4000, 4999)],
            "SA": [(5000, 5999)],
            "WA": [(6000, 6999)],
            "TAS": [(7000, 7999)],
            "NT": [(800, 999)],
            "ACT": [(200, 299), (2600, 2618), (2900, 2920)],
        }

        valid_ranges = postcode_ranges[self.state]

        if not any(
            start <= postcode <= end
            for start, end in valid_ranges
        ):
            raise ValueError(
                f"Postcode {self.postcode} does not match state {self.state}."
            )

        return self


class PropertyStatusUpdate(BaseModel):
    listing_status: ListingStatus


class PropertyMatchRequest(BaseModel):
    suburb: str = Field(min_length=2, max_length=80)
    state: AustralianState
    postcode: str | None = Field(
        default=None,
        pattern=r"^\d{4}$",
    )
    property_type: PropertyType
    budget_min: float = Field(ge=0)
    budget_max: float = Field(gt=0)
    min_bedrooms: int = Field(default=0, ge=0, le=20)
    min_bathrooms: int = Field(default=0, ge=0, le=20)

    @model_validator(mode="after")
    def check_budget_range(self):
        if self.budget_min > self.budget_max:
            raise ValueError(
                "Minimum budget cannot exceed maximum budget."
            )

        return self


class ConfirmedBuyerLeadMatchRequest(BaseModel):
    lead_id: UUID = Field(
        description="The ID of an existing buyer lead with agent-confirmed requirements.",
    )


class ViewingRequestCreate(BaseModel):
    lead_id: UUID
    property_id: UUID
    requested_date: datetime
    customer_notes: str | None = Field(
        default=None,
        max_length=1000,
    )

    @model_validator(mode="after")
    def validate_requested_date(self):
        requested_date = self.requested_date

        if (
            requested_date.tzinfo is None
            or requested_date.utcoffset() is None
        ):
            raise ValueError(
                "Viewing date must include a timezone offset, "
                "for example +11:00."
            )

        now_utc = datetime.now(timezone.utc)
        requested_date_utc = requested_date.astimezone(timezone.utc)

        if requested_date_utc <= now_utc:
            raise ValueError(
                "Viewing date must be in the future."
            )

        return self


class ViewingStatusUpdate(BaseModel):
    status: ViewingStatus
