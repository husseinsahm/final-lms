FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Install python dependencies FIRST (layer caching)
COPY requirements.txt /app/

RUN pip install --no-cache-dir -r requirements.txt

# Copy project files
COPY . /app

# Expose port
EXPOSE 5000

# Production WSGI server instead of flask dev server
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "app:app"]
