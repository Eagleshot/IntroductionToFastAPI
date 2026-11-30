from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Path, Query
from pydantic import BaseModel, Field

app = FastAPI()

class Item(BaseModel):
    """Data model for an item on a shopping list."""
    name: str = Field(min_length=1, max_length=50)
    description: str | None = Field(default=None, max_length=200)
    price: float = Field(gt=0)
    quantity: int = Field(default=1, ge=1, le=100)

class ItemPreview(BaseModel):
    """Short version of an item, without price and description."""
    name: str
    quantity: int

items: list[Item] = []

def valid_item_id(item_id: Annotated[int, Path(ge=0)]) -> int:
    """Dependency: check that an item with this index exists and return the index."""
    if item_id >= len(items):
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
    return item_id

@app.post("/items", status_code=201)
def create_item(item: Item) -> Item:
    """Create a new item and add it to the items list."""
    items.append(item)
    return item

@app.get("/items")
def list_items(limit: Annotated[int | None, Query(ge=1)] = None) -> list[Item]:
    """List all items in the items list. Optionally limit the number of items returned."""
    if limit is not None:
        return items[0:limit]
    return items

@app.get("/items/preview", response_model=list[ItemPreview])
def list_item_previews():
    """List all items without price and description."""
    return items

@app.get("/items/{item_id}")
def get_item(item_id: Annotated[int, Depends(valid_item_id)]) -> Item:
    """Get a specific item from the items list."""
    return items[item_id]

@app.put("/items/{item_id}")
def update_item(item_id: Annotated[int, Depends(valid_item_id)], item: Item) -> Item:
    """Replace a specific item in the items list."""
    items[item_id] = item
    return item

@app.delete("/items/{item_id}")
def delete_item(item_id: Annotated[int, Depends(valid_item_id)]) -> list[Item]:
    """Delete a specific item from the items list."""
    items.pop(item_id)
    return items
