
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from backend.ai_schemas import BuyerRequirements


class BuyerEnquiryRequest(BaseModel):
    customer_message: str = Field(
        min_length=10,
        max_length=2000,
        description="The buyer's original property enquiry.",
    )


class BuyerLeadExtractionRequest(BaseModel):
    lead_id: UUID = Field(
        description="The ID of an existing buyer lead.",
    )


class ConfirmedBuyerRequirements(BaseModel):
    requirements: BuyerRequirements

    agent_confirmed: bool = Field(
        description="Must be true before property matching.",
    )

    @model_validator(mode="after")
    def require_agent_confirmation(self):
        if not self.agent_confirmed:
            raise ValueError(
                "An agent must confirm buyer requirements before matching."
            )

        return self


class ConfirmBuyerRequirementsRequest(BaseModel):
    lead_id: UUID = Field(
        description="The ID of the existing buyer lead.",
    )

    requirements: BuyerRequirements = Field(
        description="The buyer requirements reviewed and approved by the agent.",
    )

    agent_confirmed: bool = Field(
        description="Must be true to save confirmed requirements.",
    )

    @model_validator(mode="after")
    def require_agent_confirmation(self):
        if not self.agent_confirmed:
            raise ValueError(
                "An agent must confirm buyer requirements before saving."
            )

        return self

from backend.ai_api_schemas import (
    BuyerEnquiryRequest,
    BuyerLeadExtractionRequest,
    ConfirmedBuyerRequirements,
    ConfirmBuyerRequirementsRequest,
)

from backend.confirmed_requirements import (
    save_confirmed_buyer_requirements,
)