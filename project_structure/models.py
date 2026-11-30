from pydantic import BaseModel, Field


class Item(BaseModel):
    """Data model for an item on a shopping list."""
    name: str = Field(min_length=1, max_length=50)
    description: str | None = Field(default=None, max_length=200)
    price: float = Field(gt=0)
    quantity: int = Field(default=1, ge=1, le=100)
