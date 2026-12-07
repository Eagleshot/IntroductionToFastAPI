FROM python:3.14-slim

WORKDIR /app

# Install the dependencies first: Docker caches this step as long as requirements.txt doesn't change
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# "fastapi run" is the production mode (no auto-reload) and listens on all network interfaces (0.0.0.0)
EXPOSE 8000
CMD ["fastapi", "run", "main.py", "--port", "8000"]
