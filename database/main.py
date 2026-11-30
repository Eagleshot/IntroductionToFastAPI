import sqlite3
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

DB_PATH = Path(__file__).parent / "shopping_list.db"
FRONTEND_PATH = Path(__file__).parent / "index.html"

app = FastAPI()

class Item(BaseModel):
    """Data model for an item on a shopping list (as sent by the client)."""
    name: str = Field(min_length=1, max_length=50)
    description: str | None = Field(default=None, max_length=200)
    price: float = Field(gt=0)
    quantity: int = Field(default=1, ge=1, le=100)

class StoredItem(Item):
    """Item as stored in the database, with its unique ID."""
    id: int

def get_db():
    """Dependency: open a database connection for one request and close it afterwards."""
    # FastAPI may run the dependency and the endpoint in different threads,
    # so the connection must be allowed to be used from another thread.
    connection = sqlite3.connect(DB_PATH, check_same_thread=False)
    connection.row_factory = sqlite3.Row  # Access columns by name
    try:
        yield connection
    finally:
        connection.close()

Database = Annotated[sqlite3.Connection, Depends(get_db)]

def create_table():
    """Create the items table if it does not exist yet."""
    connection = sqlite3.connect(DB_PATH)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            price REAL NOT NULL,
            quantity INTEGER NOT NULL
        )
    """)
    connection.commit()
    connection.close()

# Create the table once when the server starts
create_table()

@app.get("/", include_in_schema=False)
def frontend():
    """Serve the web frontend (index.html)."""
    return FileResponse(FRONTEND_PATH)

@app.post("/items", status_code=201)
def create_item(item: Item, db: Database) -> StoredItem:
    """Create a new item and store it in the database."""
    cursor = db.execute(
        "INSERT INTO items (name, description, price, quantity) VALUES (?, ?, ?, ?)",
        (item.name, item.description, item.price, item.quantity),
    )
    db.commit()
    return StoredItem(id=cursor.lastrowid, **item.model_dump())

@app.get("/items")
def list_items(db: Database, limit: int | None = None) -> list[StoredItem]:
    """List all items in the database. Optionally limit the number of items returned."""
    if limit is not None:
        rows = db.execute("SELECT * FROM items ORDER BY id LIMIT ?", (limit,))
    else:
        rows = db.execute("SELECT * FROM items ORDER BY id")
    return [StoredItem(**row) for row in rows]

@app.get("/items/{item_id}")
def get_item(item_id: int, db: Database) -> StoredItem:
    """Get a specific item by its ID."""
    row = db.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
    return StoredItem(**row)

@app.delete("/items/{item_id}", status_code=204)
def delete_item(item_id: int, db: Database) -> None:
    """Delete a specific item by its ID."""
    cursor = db.execute("DELETE FROM items WHERE id = ?", (item_id,))
    db.commit()
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail=f"Item {item_id} not found")
