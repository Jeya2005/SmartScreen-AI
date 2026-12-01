# Dockerfile for AI Resume Screening System
# Multi-stage build for smaller production image

# Build stage
FROM python:3.10-slim as builder

# Install system dependencies for building
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir torch torchvision --index-url https://download.pytorch.org/whl/cpu && \
    pip install --no-cache-dir -r requirements.txt

# Production stage
FROM python:3.10-slim

# Install runtime dependencies including Tesseract OCR
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    libtesseract-dev \
    poppler-utils \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgl1-mesa-glx \
    libmagic1 \
    && rm -rf /var/lib/apt/lists/*

# Download spaCy model
RUN python -m spacy download en_core_web_sm

# Set working directory
WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /usr/local/lib/python3.10/site-packages /usr/local/lib/python3.10/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy application code
COPY . .

# Create necessary directories
RUN mkdir -p data/external data/raw data/processed data/labeled data/embeddings \
    models/artifacts models/reports logs uploads .streamlit

# Copy sample training data if not present
RUN if [ ! -f data/external/combined_resumes.csv ]; then \
    echo "text,category" > data/external/combined_resumes.csv && \
    echo '"Python developer with Django Flask experience","Data Science"' >> data/external/combined_resumes.csv && \
    echo '"Java Spring Boot microservices developer","Backend Developer"' >> data/external/combined_resumes.csv; \
    fi

# Expose FastAPI port (stitch_frontend served at /ui)
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Run FastAPI app (serves API + stitch_frontend at /ui)
CMD ["python", "-m", "uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]