import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Annotated

import jwt
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pwdlib import PasswordHash
from pydantic import BaseModel, Field

# Load the variables from the .env file next to this file into the environment (if it exists)
load_dotenv(Path(__file__).parent / ".env")

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY is not set. Copy .env.example to .env and set a random value.")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
FRONTEND_PATH = Path(__file__).parent / "index.html"

app = FastAPI()

# CORS: other websites (origins) that may call this API from the browser. Only needed for
# a frontend on another server, e.g. "python -m http.server 5500" during development.
# The frontend served by this app at "/" has the same origin and doesn't need this.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500", "http://127.0.0.1:5500"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/", include_in_schema=False)
def frontend():
    """Serve the web frontend (index.html)."""
    return FileResponse(FRONTEND_PATH)

# --- Models ------------------------------------------------------------------

class Item(BaseModel):
    """Data model for an item on a shopping list."""
    name: str = Field(min_length=1, max_length=50)
    description: str | None = Field(default=None, max_length=200)
    price: float = Field(gt=0)
    quantity: int = Field(default=1, ge=1, le=100)

class UserCreate(BaseModel):
    """Data sent by the client to register a new user."""
    username: str = Field(min_length=3, max_length=30)
    password: str = Field(min_length=8, max_length=128)

class User(BaseModel):
    """User as returned by the API. Never return the password hash!"""
    username: str

class Token(BaseModel):
    """Response of the login endpoint (the format is defined by the OAuth2 standard)."""
    access_token: str
    token_type: str = "bearer"

# --- Data (only in memory, like in part 1) -----------------------------------

users: dict[str, str] = {}         # username -> password hash
items: dict[str, list[Item]] = {}  # username -> shopping list of this user

# --- Passwords and tokens ----------------------------------------------------

# argon2 with a random salt. The salt and the settings are stored in the hash itself.
password_hash = PasswordHash.recommended()

# Tells FastAPI (and Swagger UI) that clients get a token from /token
# and send it in the header "Authorization: Bearer <token>".
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def create_access_token(username: str) -> str:
    """Create a signed token (JWT) that proves that the client is logged in as this user."""
    expires = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub": username, "exp": expires}  # "sub" = subject: who the token is about
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]) -> str:
    """Dependency: return the username of the logged in user, or respond with 401."""
    try:
        # Checks the signature and the expiry date. Always pass the allowed algorithms,
        # otherwise an attacker could send a token with the algorithm "none" (no signature).
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.InvalidTokenError:
        payload = {}

    username = payload.get("sub")
    if username not in users:  # Invalid token, or the user no longer exists
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return username

CurrentUser = Annotated[str, Depends(get_current_user)]

# --- Users -------------------------------------------------------------------

@app.post("/users", status_code=201)
def register(user: UserCreate) -> User:
    """Register a new user."""
    if user.username in users:
        raise HTTPException(status_code=409, detail="Username already taken")
    users[user.username] = password_hash.hash(user.password)
    items[user.username] = []
    return User(username=user.username)

@app.post("/token")
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()]) -> Token:
    """Log in with username and password (sent as form data) and get an access token."""
    stored_hash = users.get(form.username)
    # Same error for "unknown user" and "wrong password": otherwise an attacker
    # could find out which usernames exist.
    if stored_hash is None or not password_hash.verify(form.password, stored_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return Token(access_token=create_access_token(form.username))

@app.get("/users/me")
def read_current_user(username: CurrentUser) -> User:
    """Return the logged in user."""
    return User(username=username)

# --- Items (every user only sees their own list) -----------------------------

@app.post("/items", status_code=201)
def create_item(item: Item, username: CurrentUser) -> Item:
    """Add an item to the shopping list of the logged in user."""
    items[username].append(item)
    return item

@app.get("/items")
def list_items(username: CurrentUser) -> list[Item]:
    """List the items of the logged in user."""
    return items[username]

@app.get("/items/{item_id}")
def get_item(item_id: int, username: CurrentUser) -> Item:
    """Get a specific item (by its index) of the logged in user."""
    if item_id < 0 or item_id >= len(items[username]):
        raise HTTPException(status_code=404, detail="Item not found")
    return items[username][item_id]

@app.delete("/items/{item_id}", status_code=204)
def delete_item(item_id: int, username: CurrentUser) -> None:
    """Delete a specific item (by its index) of the logged in user."""
    if item_id < 0 or item_id >= len(items[username]):
        raise HTTPException(status_code=404, detail="Item not found")
    items[username].pop(item_id)
