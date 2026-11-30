from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse

app = FastAPI()

# Folder containing this file, so the image is found no matter where the server is started
IMAGE_PATH = Path(__file__).parent / "sheep.jpg"

@app.get("/")
def root():
    return {"message": "Meeeeh"}

@app.get("/image")
def get_image():
    """Return an image file."""
    return FileResponse(IMAGE_PATH, media_type="image/jpeg")
