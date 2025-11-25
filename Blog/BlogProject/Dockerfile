# Base stage for installing dependencies
FROM python:3.12 as base

WORKDIR /app

# Copy only the requirements file to cache the dependency installation step
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# Final stage used for running the application
FROM base as final

# Copy the entire project (necessary for running the application)
COPY . /app

EXPOSE 8000
