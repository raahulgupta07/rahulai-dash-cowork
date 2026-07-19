from typing import Optional
from pydantic import BaseModel, Field


class ReadInstructionInput(BaseModel):
    """Input schema for read_instruction tool.

    Fetch the full text of ONE instruction by id — used to pull an entry from the
    compact instruction CATALOG block (the ids shown there) into full context when
    it looks relevant to the current question.
    """

    instruction_id: str = Field(
        ...,
        description="The id of the instruction to fetch (as shown in the CATALOG block).",
    )


class ReadInstructionOutput(BaseModel):
    """Output schema for read_instruction tool response."""

    success: bool = Field(..., description="Whether the fetch succeeded")
    id: Optional[str] = Field(None, description="The instruction id")
    title: Optional[str] = Field(None, description="The instruction title")
    text: Optional[str] = Field(None, description="The full instruction text")
    category: Optional[str] = Field(None, description="The instruction category")
    message: Optional[str] = Field(None, description="Status or error message")
