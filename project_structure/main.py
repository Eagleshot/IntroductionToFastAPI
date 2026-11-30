from fastapi import FastAPI

from routers import items

app = FastAPI()

# Add all routes from routers/items.py to the app
app.include_router(items.router)


@app.get("/")
def root():
    return {"message": "Hello, World! :)"}
