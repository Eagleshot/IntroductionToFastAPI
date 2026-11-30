from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query

from models import Item

# All routes in this file start with /items and are grouped under "items" in /docs
router = APIRouter(prefix="/items", tags=["items"])

items: list[Item] = []


def valid_item_id(item_id: Annotated[int, Path(ge=0)]) -> int:
    """Dependency: check that an item with this index exists and return the index."""
    if item_id >= len(items):
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
    return item_id


@router.post("", status_code=201)
def create_item(item: Item) -> Item:
    """Create a new item and add it to the items list."""
    items.append(item)
    return item


@router.get("")
def list_items(limit: Annotated[int | None, Query(ge=1)] = None) -> list[Item]:
    """List all items in the items list. Optionally limit the number of items returned."""
    if limit is not None:
        return items[0:limit]
    return items


@router.get("/{item_id}")
def get_item(item_id: Annotated[int, Depends(valid_item_id)]) -> Item:
    """Get a specific item from the items list."""
    return items[item_id]


@router.delete("/{item_id}")
def delete_item(item_id: Annotated[int, Depends(valid_item_id)]) -> list[Item]:
    """Delete a specific item from the items list."""
    items.pop(item_id)
    return items
