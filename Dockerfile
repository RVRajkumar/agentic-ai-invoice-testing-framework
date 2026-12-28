
FROM python:3.14-slim

WORKDIR /app

# Prevent Python from generating cache files
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

# Install project dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project files
COPY . .

# Run the complete pytest suite
CMD ["python", "-m", "pytest"]
