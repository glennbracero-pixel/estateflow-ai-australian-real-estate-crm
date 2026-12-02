
from uuid import UUID

from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, Field, model_validator


LeadStatus = Literal["new", "contacted", "qualified", "closed"]

AustralianState = Literal[
    "NSW",
    "VIC",
    "QLD",
    "WA",
    "SA",
    "TAS",
    "ACT",
    "NT",
]


class LeadCreate(BaseModel):
    customer_name: str = Field(min_length=2, max_length=100)
    customer_email: EmailStr
    lead_type: Literal["buyer", "seller"]

    state: AustralianState
    suburb: str = Field(min_length=2, max_length=80)
    postcode: str = Field(pattern=r"^\d{4}$")

    property_type: Optional[
        Literal["house", "townhouse", "apartment", "unit"]
    ] = None

    budget_min: Optional[float] = Field(default=None, ge=0)
    budget_max: Optional[float] = Field(default=None, ge=0)

    buying_or_selling_timeframe: Optional[str] = Field(
        default=None,
        max_length=100,
    )

    assigned_agent_id: Optional[UUID] = None

    @model_validator(mode="after")
    def check_budget_range(self):
        if (
            self.budget_min is not None
            and self.budget_max is not None
            and self.budget_min > self.budget_max
        ):
            raise ValueError(
                "Minimum budget cannot be higher than maximum budget."
            )

        return self

    customer_message: str = Field(min_length=10, max_length=2000)

    status: LeadStatus = "new"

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

class LeadStatusUpdate(BaseModel):
    status: LeadStatus
class AgentCreate(BaseModel):
    agent_name: str = Field(min_length=2, max_length=100)
    agent_email: EmailStr
class LeadAgentAssignmentUpdate(BaseModel):
    assigned_agent_id: Optional[UUID]