# ================================
# Stage 1: Build dependencies
# ================================
FROM python:3.12-alpine AS builder

# Install build dependencies for psycopg and bcrypt
RUN apk add --no-cache \
    gcc \
    musl-dev \
    libffi-dev \
    postgresql-dev \
    python3-dev

WORKDIR /build

# Copy and install requirements
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ================================
# Stage 2: Runtime image (minimal)
# ================================
FROM python:3.12-alpine AS runtime

# Install only runtime dependencies
RUN apk add --no-cache \
    libpq \
    libffi

# Create non-root user for security
RUN adduser -D -u 1000 appuser

WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /install /usr/local

# Copy application code
COPY api/ ./api/
COPY db/ ./db/
COPY models/ ./models/
COPY frontend/ ./frontend/
COPY start.sh .

# Set ownership and permissions
RUN chown -R appuser:appuser /app && \
    chmod +x start.sh

USER appuser

EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

ENTRYPOINT ["./start.sh"]
