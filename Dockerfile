# ── SpamShield AI — Docker Image ──────────────────────────────────────────────
FROM python:3.11-slim

LABEL maintainer="SpamShield AI"
LABEL description="Advanced AI-Powered Spam, Scam & Phishing Detection System"

WORKDIR /app

# System deps for tkinter (needed only for GUI build; omit for API-only)
RUN apt-get update && apt-get install -y --no-install-recommends \
        python3-tk \
        libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Download NLTK data
RUN python -c "import nltk; \
    [nltk.download(p, quiet=True) for p in \
     ('stopwords','wordnet','punkt','punkt_tab','omw-1.4')]"

# Copy source
COPY . .

# Create data / model / log directories
RUN mkdir -p data models logs

EXPOSE 5000

# Default: API-only mode (no GUI in container)
CMD ["python", "main.py", "--no-gui", "--api", "--port", "5000"]
