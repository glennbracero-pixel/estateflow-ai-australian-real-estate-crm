
from datetime import datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


FollowUpStatus = Literal["pending", "completed", "cancelled"]


class FollowUpCreate(BaseModel):
    lead_id: str
    scheduled_for: datetime
    notes: Optional[str] = Field(default=None, max_length=1000)

    @field_validator("scheduled_for")
    @classmethod
    def validate_scheduled_for(cls, value):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError(
                "Follow-up date must include a timezone offset."
            )

        if value.astimezone(timezone.utc) <= datetime.now(timezone.utc):
            raise ValueError(
                "Follow-up date must be in the future."
            )

        return value


class FollowUpStatusUpdate(BaseModel):
    status: FollowUpStatus
