FROM python:3.12-slim

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy package files
COPY pyproject.toml ./
COPY src/ ./src/

# Install the package
RUN pip install --no-cache-dir .

# Expose port for SSE mode
EXPOSE 8086

# Default command - can be overridden
ENTRYPOINT ["llamagotchi-pet-mcp"]
CMD ["--help"]
