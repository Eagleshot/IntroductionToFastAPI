# Introduction to FastAPI ⚡
# FastAPI
FastAPI is a modern, high-performance web framework for building APIs with Python.

*   **Easy to learn:** Designed to be intuitive and straightforward.
*   **Fast to code:** Increases development speed significantly.
*   **High performance:** One of the fastest Python frameworks available, thanks to its asynchronous capabilities.

# 1. Installation
Install the packages needed for this course with pip - it is *highly* recommended to use a virtual environment:

```bash
pip install "fastapi[standard]" requests pytest # or use pip install -r requirements.txt
```

> **Note:** `FastAPI[standard]` includes Uvicorn (a server to run your application) and other useful dependencies. `requests` is a library for making HTTP requests, and `pytest` (as its name implies) is a testing framework. 

# 2. Calling an Existing API
Before we build our own API, let's use an existing one to see what working with an API looks like from the client's side. [Open-Meteo](https://open-meteo.com/) is a free weather API that does not require an account/API-key.

Open the following URL in your browser:

```
https://api.open-meteo.com/v1/forecast?latitude=46.85&longitude=9.53&current=temperature_2m,wind_speed_10m
```

You just sent a `GET` request to the path `/v1/forecast` with three query parameters (`latitude`, `longitude` and `current`). The server answers with JSON:

```json
{
  "latitude": 46.850266,
  "longitude": 9.519635,
  "generationtime_ms": 0.046253204345703125,
  "utc_offset_seconds": 0,
  "timezone": "GMT",
  "timezone_abbreviation": "GMT",
  "elevation": 597.0,
  "current_units": {
    "time": "iso8601",
    "interval": "seconds",
    "temperature_2m": "°C",
    "wind_speed_10m": "km/h"
  },
  "current": {
    "time": "2026-11-29T23:00",
    "interval": 900,
    "temperature_2m": 1.5,
    "wind_speed_10m": 0.4
  }
}
```

A browser is fine for trying things out, but usually a program calls the API. In Python, this is done with the `requests` library. Create a file (e.g. `weather.py`) that does the same request and prints the temperature:

```python
import requests

URL = "https://api.open-meteo.com/v1/forecast"
params = {
    "latitude": 46.85,
    "longitude": 9.53,
    "current": "temperature_2m,wind_speed_10m",
}

response = requests.get(URL, params=params, timeout=10)
print("Status code:", response.status_code)

data = response.json()  # Convert the JSON response to a Python dictionary
print("Temperature:", data["current"]["temperature_2m"], data["current_units"]["temperature_2m"])
```

*   `params` is converted into the query string for you (`?latitude=46.85&longitude=9.53&...`).
*   `response.status_code` tells you if the request was successful (`200`) - we will look at these later.
*   `response.json()` converts the JSON body into Python dictionaries and lists.
*   `timeout=10` stops waiting after 10 seconds if the server does not answer.

Run the file - does it work? You could use this code to get the weather in Chur automatically in your python script.

**Exercise:**
1. Change the coordinates to your hometown.
2. Add another value, e.g. `relative_humidity_2m`. You can find all available values and example code in the [Open-Meteo API documentation](https://open-meteo.com/en/docs).
3. Misspell a value (e.g. `current=temperatur`). What status code do you get, and what does the response body say? Add `response.raise_for_status()` after the request: it raises an error for every status code that is not `2xx`.
4. Bonus: Nobody knows the coordinates of their city by heart. Use the [geocoding API](https://open-meteo.com/en/docs/geocoding-api) (`https://geocoding-api.open-meteo.com/v1/search?name=Bern&count=1`) to look up the coordinates of a city name entered by the user, and then get the weather for it.

Every API you use is built by someone, with a server that receives these requests and sends back JSON. In the rest of this course, we build such a server ourselves. Do you know any other APIs by chance? If you want to, you can see if any Apps you use have an API and try some of them out if you want. There are many available, from Spotify, ChatGPT, Google Maps, Discord, YouTube and many many more...

# 3. Create Your First App
Create a new Python file named `main.py` and add the following code:

```python
from fastapi import FastAPI

# Create an instance of the FastAPI class
app = FastAPI()

# Define a route for the root URL ("/")
@app.get("/")
def read_root():
    return {"message": "Hello, World! :)"}
```

This code creates a simple API with a single endpoint (`/`) that responds to `GET` requests with a JSON message.

*   An **endpoint** is a specific URL where an API can be accessed by a client application (in this case, the root URL `/`).
*   `@app.get("/")` tells FastAPI that the function below handles `GET` requests to `/`. A `GET` request is used to retrieve data from the server. If you want to send data to the server, you typically use a `POST` request.
*   **JSON** (JavaScript Object Notation) is a lightweight data-interchange format that is easy for humans to read and write, and easy for machines to parse and generate. FastAPI automatically converts the returned Python dictionary to JSON.

# 4. Run the Development Server
To run your app, use the Uvicorn server installed with FastAPI. In your terminal, navigate to the directory containing `main.py` and run:

```bash
uvicorn main:app --reload
```

*   `main`: The name of your Python file (`main.py`).
*   `app`: The `FastAPI` instance you created inside the file.
*   `--reload`: Automatically restarts the server whenever you save changes to the code.

You will see output similar to this, indicating the server is running:

```
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process [131532] using StatReload
INFO:     Started server process [133940]
INFO:     Application startup complete.
```

Since the server is running locally, it is only reachable from your own computer via the local address `127.0.0.1` (also called `localhost`). For others to access your API, you would need to deploy it to a public server and provide them with the appropriate URL (we will look at this in lesson 2).

**Exercise:** Open your web browser and navigate to `http://127.0.0.1:8000` (or the address shown in the terminal). You should see the message: `{"message":"Hello, World! :)"}`.

# 5. Interactive Documentation
FastAPI automatically generates interactive documentation for your API. There you can see all available endpoints, their methods and required parameters, and even test them directly from your browser. Check it out at:

*   **Swagger UI:** `http://127.0.0.1:8000/docs`
*   **ReDoc:** `http://127.0.0.1:8000/redoc`

In Swagger UI, click on an endpoint, then on **Try it out** and **Execute** to send a request. You will see the response, the status code and the equivalent `curl` command.

**Exercise:** Open `http://127.0.0.1:8000/docs` and call the `/` endpoint. Keep this page open: whenever you add a new endpoint in the next sections, reload the page and test it here.

# 6. Building a Shopping List API
Let's expand our application into a simple shopping list (feel free to implement a different idea that is more creative😉). We'll add endpoints to create, view, retrieve and delete items.

First, update `main.py` to include a list to store our items:

```python
# List to store our shopping items
items = []
```

> [!IMPORTANT]
> The list is only stored in memory. It is reset every time the server restarts, and because of `--reload` **this also happens every time you save `main.py`**. So if your items suddenly disappear, just add them again. For persistent data, you would use a database.

### Create Items (POST)
To add a new item, we use the `POST` method. This endpoint receives an item as a query parameter and adds it to our list:

```python
@app.post("/items")
def create_item(item: str) -> list[str]:
    """Create a new item and add it to the items list."""
    items.append(item)
    return items
```

You can test this endpoint in Swagger UI (`/docs`) or with `curl`. Curl is a command-line tool for making HTTP requests and is available on most operating systems. Type the following command in your terminal:

```bash
curl -X POST "http://127.0.0.1:8000/items?item=apple"
```

> [!NOTE]
> **Windows users:** In Windows PowerShell, `curl` is an alias for a different command. Use `curl.exe` instead (e.g. `curl.exe -X POST "http://127.0.0.1:8000/items?item=apple"`) or use the Command Prompt (`cmd`).

This command sends a `POST` request to the `/items` endpoint with the **query parameter** `item` set to `apple`. Query parameters are appended to the URL with a `?`. Multiple parameters can be chained using the `&` symbol (e.g. `?item=apple&amount=3`).

This adds "apple" to the shopping list. The server responds with the updated list of items as a JSON array: `["apple"]`.

The **type hints** in the function signature are not just for readability: FastAPI uses them to validate the data. `item: str` makes sure the request contains an `item` parameter that is a string, and `-> list[str]` makes sure the response is a list of strings.

**Exercise:**
1. Add more items to the shopping list.
2. What happens if you send a number (e.g. `?item=5`)? Why?
3. What happens if you leave out the `item` parameter? Look at the status code and the error message.
4. Change **both** type hints to `int` (`item: int` and `-> list[int]`) and send a string value. What status code do you get?
5. Bonus: Now change only `item: int` back to `str`, but keep `-> list[int]`, and send a string again (e.g. `?item=apple`). Why do you get a different error this time instead?

### List All Items (GET)
To view all items, we'll create a `GET` endpoint that returns the entire list:

```python
@app.get("/items")
def list_items() -> list[str]:
    """List all items in the items list."""
    return items
```

Then, test the endpoint:
```bash
curl "http://127.0.0.1:8000/items"
```

Since this is a `GET` request, you can also simply open the URL in your browser.

Now, let's add an optional query parameter `limit` that restricts the number of items returned. This works with the normal Python syntax for default values: a parameter with a default value is optional. Replace the `list_items` function with the following:

```python
@app.get("/items")
def list_items(limit: int | None = None) -> list[str]:
    """List all items in the items list. Optionally limit the number of items returned."""
    if limit is not None:
        return items[0:limit]
    return items
```

Test the endpoint with the `limit` parameter to get only a subset of items:
```bash
curl "http://127.0.0.1:8000/items?limit=2"

# It still works without the limit parameter
curl "http://127.0.0.1:8000/items"
```

### Get a Specific Item and Handle Errors
To retrieve a single item by its index, we can use a **path parameter**. Path parameters are part of the URL path itself and are written in curly braces:

```python
@app.get("/items/{item_id}")
def get_item(item_id: int) -> str:
    """Get a specific item by its index."""
    return items[item_id]
```

Test the endpoint by requesting an item by its index:

```bash
# This returns the item at index 0
curl "http://127.0.0.1:8000/items/0"

# This probably returns an error, because the index is out of bounds
curl "http://127.0.0.1:8000/items/99"

# What happens here?
curl "http://127.0.0.1:8000/items/-1"
```

If you request an index that is out of bounds, FastAPI returns an `Internal Server Error` (status code `500`). This is not very user-friendly and does not tell the client what went wrong. And a negative index does not even cause an error: because of Python's negative indexing, `/items/-1` returns the last item, which is probably not what the client expected.

There are standard HTTP status codes that indicate specific errors. Take a look at them [here](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status). To handle this better, we check if the index is valid before accessing the item and raise a `404 Not Found` error if the item does not exist. For this, we need to import `HTTPException`:

```python
from fastapi import FastAPI, HTTPException

...

@app.get("/items/{item_id}")
def get_item(item_id: int) -> str:
    """Get a specific item by its index."""
    if item_id < 0 or item_id >= len(items):
        raise HTTPException(status_code=404, detail="Item not found")
    return items[item_id]
```

Try the requests again, and you should see a more informative error message.

### Delete Items (DELETE)
Finally, let's allow removing items from the list with the `DELETE` method:

```python
@app.delete("/items/{item_id}")
def delete_item(item_id: int) -> list[str]:
    """Delete a specific item by its index."""
    if item_id < 0 or item_id >= len(items):
        raise HTTPException(status_code=404, detail="Item not found")
    items.pop(item_id)
    return items
```

```bash
curl -X DELETE "http://127.0.0.1:8000/items/0"
```

**Exercise:**
1. Add three items, delete the item at index `0` and then request `/items/0` again. What do you get?
2. Why could using the list index as an ID cause problems if two people use the shopping list at the same time? How could you give each item a unique ID that never changes? (Hint: a `dict` and a counter, or a database.)
3. Bonus: Add a `PUT /items/{item_id}` endpoint that replaces an existing item.

# 7. Using Data and Response Models (Pydantic)
So far, we've been using simple data types like strings and integers for our items. However, in real-world applications, items often have multiple attributes. FastAPI uses **Pydantic models** to define such data structures.

Let's define a model for a more detailed shopping item:

```python
from pydantic import BaseModel

class Item(BaseModel):
    """Data model for an item on a shopping list."""
    name: str
    description: str | None = None  # Optional field
    price: float
    quantity: int = 1               # Field with a default value
```

Now, let's update our `POST /items` endpoint to use this model by changing the function parameter to `item: Item`. At the same time, we follow a common convention: a `POST` endpoint returns the **newly created item** together with the status code `201 Created` (instead of the default `200 OK`):

```python
@app.post("/items", status_code=201)
def create_item(item: Item) -> Item:
    """Create a new item and add it to the items list."""
    items.append(item)
    return item
```

Because `Item` is a Pydantic model, FastAPI now expects the item as JSON in the **request body** instead of a query parameter. It automatically parses the JSON, validates it against the `Item` model and enforces the data types. Required fields (`name`, `price`) must be present, optional fields (`description`) can be omitted, and default values (`quantity`) are used if not provided.

To test this endpoint, send a JSON payload in the request body. The easiest way is Swagger UI (`/docs`), where you can edit the example body directly. With `curl`, it looks like this (works in bash and the Windows Command Prompt; in PowerShell, the quotes are hard to get right, so use Swagger UI there):

```bash
curl -X POST "http://127.0.0.1:8000/items" -H "Content-Type: application/json" -d "{\"name\": \"milk\", \"price\": 3.50}"
```

**Exercise:**
1. Create an item with all four fields and one with only the required fields. What does the response look like?
2. Send an item without a `price`, or with `"price": "cheap"`. Look at the status code (`422 Unprocessable Entity`) and the error message: Pydantic tells you exactly which field is wrong.
3. Send `"price": "3.50"` (as a string). What happens now and why?

The other endpoints must also be updated, since they now return `Item` objects instead of strings. Simply change the return type hints from `str` to `Item`:

```python
@app.get("/items")
def list_items(limit: int | None = None) -> list[Item]:
    """List all items, with an optional limit."""
    if limit is not None:
        return items[0:limit]
    return items
```

Do the same for for the other endpoints (`get_item` and `delete_item`).

### Response Models
The return type hint is also used as the **response model**: FastAPI makes sure the returned data has exactly the structure of the model and removes all fields that are not part of it. This is useful to filter out data that should not be sent to the client (e.g. a password in a user model).

Instead of the return type hint, you can also specify the response model in the decorator with `response_model`. This is useful when the function returns a different type than the one you want to send, e.g. an `Item` that should be sent as a smaller model:

```python
class ItemPreview(BaseModel):
    """Short version of an item, without price and description."""
    name: str
    quantity: int

@app.get("/items", response_model=list[ItemPreview])
def list_items(limit: int | None = None):
    ...
```

**Exercise:** Add the `ItemPreview` model and use it as the response model for `GET /items` and test if it works. Change it back to `list[Item]` again afterwards.

# 8. Validation
Type hints already make sure that the data has the right type. But a price of `-5` or an empty name are still accepted, although they make no sense. With Pydantic's `Field`, you can add **constraints** to the fields of a model:

```python
from pydantic import BaseModel, Field

class Item(BaseModel):
    """Data model for an item on a shopping list."""
    name: str = Field(min_length=1, max_length=50)
    description: str | None = Field(default=None, max_length=200)
    price: float = Field(gt=0)                     # greater than 0
    quantity: int = Field(default=1, ge=1, le=100) # between 1 and 100
```

Common constraints are `gt` (greater than), `ge` (greater or equal), `lt` (less than), `le` (less or equal) for numbers and `min_length` / `max_length` for strings. There are more advanced constraints (e.g. only allow multiple of a number, or a regex pattern for strings) - check the [Pydantic documentation](https://pydantic.dev/docs/validation/2.6/concepts/fields/#numeric-constraints) for details.

If a request violates a constraint, FastAPI automatically answers with a `422` error that explains what is wrong. Your endpoint code is not even executed.

The same works for query and path parameters with `Query` and `Path`. The constraints are added to the type hint with `Annotated`:

```python
from typing import Annotated
from fastapi import FastAPI, HTTPException, Path, Query

@app.get("/items")
def list_items(limit: Annotated[int | None, Query(ge=1)] = None) -> list[Item]:
    ...

@app.get("/items/{item_id}")
def get_item(item_id: Annotated[int, Path(ge=0)]) -> Item:
    """Get a specific item by its index."""
    if item_id >= len(items):  # Negative values are already rejected by Path(ge=0)
        raise HTTPException(status_code=404, detail="Item not found")
    return items[item_id]
```

The constraints also show up in the interactive documentation, so clients know exactly which values are allowed.

**Exercise:**
1. Add the constraints to your model and try to create an item with a negative price, an empty name and a quantity of `1000`. Read the error messages.
2. Request `/items/-1` again. What status code do you get now, and why is it different from `/items/99`?
3. Open `/docs` and look at the schema of `Item`. Where do you find the constraints?

# 9. Dependency Injection
Look at `get_item` and `delete_item` (and `update_item`, if you did the bonus exercise): they all start with the same check whether the item exists. Copying this code is error-prone: if you change the check, you have to remember to change it everywhere.

FastAPI solves this with **dependencies**. A dependency is a normal function that FastAPI requires runs *before* your endpoint. Its result is passed ("injected") into the endpoint. This way, you can reuse the same logic in multiple endpoints without duplicating code:

```python
from fastapi import Depends

def valid_item_id(item_id: Annotated[int, Path(ge=0)]) -> int:
    """Dependency: check that an item with this index exists and return the index."""
    if item_id >= len(items):
        raise HTTPException(status_code=404, detail="Item not found")
    return item_id

@app.get("/items/{item_id}")
def get_item(item_id: Annotated[int, Depends(valid_item_id)]) -> Item:
    """Get a specific item by its index."""
    return items[item_id]

@app.delete("/items/{item_id}")
def delete_item(item_id: Annotated[int, Depends(valid_item_id)]) -> list[Item]:
    """Delete a specific item by its index."""
    items.pop(item_id)
    return items
```

When a request for `/items/5` arrives, FastAPI:
1. Calls `valid_item_id` with the path parameter `item_id=5`.
2. If the dependency raises an `HTTPException`, the error is sent to the client and the endpoint is never called.
3. Otherwise, the return value is passed to the endpoint as `item_id`.

The endpoints are now shorter and only contain what they are actually about. Dependencies are one of FastAPI's most important features. They are typically used for things that many endpoints need, for example:
*   Shared logic, e.g. checking that an item exists (like above)
*   Sharing a database connection (see the optional exercise in section 11)
*   Checking that the user is logged in and has the required permissions (next week)
*   And many other things...

**Exercise:**
1. Refactor your endpoints to use the `valid_item_id` dependency. Test that the `404` errors still work.
2. Bonus: Write a dependency `get_existing_item` that returns the `Item` itself instead of the index, and use it in `get_item`.



# 10. Serving Files
An API does not only return JSON. It can also send files, such as images, PDFs or videos. Let's add an endpoint that returns an image. Place an image (e.g. [`sheep.jpg`](image_server/sheep.jpg) from this repository) in the same folder as your `main.py` and add:

```python
from pathlib import Path
from fastapi.responses import FileResponse

IMAGE_PATH = Path(__file__).parent / "sheep.jpg"

@app.get("/image")
def get_image():
    """Return an image file."""
    return FileResponse(IMAGE_PATH, media_type="image/jpeg")
```

`Path(__file__).parent` is the folder containing `main.py`, so the image is found no matter from which folder you start the server. The `media_type` tells the client which kind of file it receives (this is sent in the `Content-Type` header).

Open `http://127.0.0.1:8000/image` in your browser: since the browser knows from the media type that it receives an image, it displays it directly.

**Exercise:**
1. Open the image in Swagger UI (`/docs`) and look at the response headers.
2. Add a path parameter, so that `/images/{name}` returns different images from a folder. Return a `404` error if the file does not exist.
3. Bonus: Download the image with a Python script, as a client application would do (like in section 2):

# 11. Optional Exercise: Storing Items in a Database
You already learned how to work with databases at the beginning of the semester with Philipp. Now combine it with your API: Store the shopping list in a database instead of the `items` list, so that the data survives a server restart.

# 12. Outlook: Next Week
So far, our API only runs on our own computer and anyone who can reach it can do everything. In the next lesson, we will look at what it takes to finish this project:

*   **Frontend:** Building a web page that uses our API, and why the browser blocks requests from other websites by default (CORS).
*   **Deployment:** How to run the API on a public server so others can use it.
*   **Authentication:** How the API knows who is sending a request, and how to make sure users can only access their own data.
*   **HTTPS:** How the connection between client and server is encrypted, and why you should never send passwords over plain HTTP.

There are many more features to explore by yourself, for example asynchronous endpoints (`async def`), background tasks or WebSockets. The [official FastAPI tutorial](https://fastapi.tiangolo.com/tutorial/) is a great place to start.

# Exercise for Next Week
Now it's your turn! Create a small project using FastAPI with an idea of your choice. Here are some suggestions:

**Project Ideas:**
*   **Book Library API:** Endpoints to add books, list books, borrow and return books, etc.
*   **Bank API:** Endpoints to create accounts, transfer money and check balances. What should happen if an account does not have enough money?
*   **Weather API:** Endpoints to get the current weather or a forecast for a city. Your API could call the Open-Meteo API from section 2 and return only the data your clients need.
*   ...

Try to use what you have learned: different HTTP methods, path and query parameters, Pydantic models with validation, dependencies, meaningful status codes for errors.

**Helpful Resources:**
*   [FastAPI Official Tutorial](https://fastapi.tiangolo.com/tutorial/)
*   [FastAPI Course for Beginners](https://www.youtube.com/watch?v=iWS9ogMPOI0)
*   [Building A Python CRUD API With FastAPI](https://www.youtube.com/watch?v=34cqrIp5ANg)

# Part 2
Continue with [part 2](part2/readme.md): users and login, a frontend built with AI, and deployment. 🚀
