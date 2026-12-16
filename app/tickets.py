import os
import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.guardrails.input_guard import EMPLOYEE_ID, validate
from app.guardrails.output_guard import sanitize

TicketId = Annotated[int, Field(gt=0, le=2147483647)]
Category = Literal["HR", "IT"]
CREDENTIAL = re.compile(
    r"\b(?:pass(?:word|code|wd|phrase)s?|pwd|secrets?|tokens?|bearer|otp|pin|"
    r"private key|access key|apikey|authorization|login details)\b|"
    r"\b(?:sk-|ghp_|AKIA)[\w-]{8,}", re.I
)


def current_employee() -> str:
    return os.getenv("DEMO_EMPLOYEE_ID", "E102").strip().upper()


class TicketCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category: Category
    subject: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=500)

    @field_validator("subject", "description")
    @classmethod
    def clean(cls, value: str) -> str:
        text = validate(value, current_employee())
        normalized = re.sub(r"[-_]+", " ", text)
        if not text or CREDENTIAL.search(text) or CREDENTIAL.search(normalized):
            raise ValueError("Invalid ticket text")
        return EMPLOYEE_ID.sub("[REDACTED]", sanitize(text))

    @model_validator(mode="after")
    def check_lengths(self):
        if len(self.subject) > 200 or len(self.description) > 500:
            raise ValueError("Ticket text too long")
        return self


class TicketResult(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    ticket_id: TicketId
    category: Category
    status: str = Field(pattern=r"^[A-Za-z][A-Za-z -]{0,29}$")

    @field_validator("status")
    @classmethod
    def clean_status(cls, value: str) -> str:
        return sanitize(value)
