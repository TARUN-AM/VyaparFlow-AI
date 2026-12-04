from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class ExtractedOrderItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    product_text: str = Field(min_length=1, max_length=120)
    quantity: Decimal = Field(gt=0, max_digits=12, decimal_places=3)
    unit: str | None = Field(default=None, max_length=32)

class OrderExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid")
    language: Literal["en", "hi", "kn", "mixed"]
    items: list[ExtractedOrderItem] = Field(max_length=50)
    needs_clarification: bool
    clarification_question: str | None = Field(default=None, max_length=500)
