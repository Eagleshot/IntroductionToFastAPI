import requests

API_URL = "http://127.0.0.1:8000/image"

resp = requests.get(API_URL)
resp.raise_for_status()  # Raise an error if the status code is not 2xx
print(resp.status_code, resp.headers["content-type"])

with open("downloaded_sheep.jpg", "wb") as f:
    f.write(resp.content)

print("Image saved as downloaded_sheep.jpg")
