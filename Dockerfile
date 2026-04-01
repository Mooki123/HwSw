# ── Stage: Final Image ────────────────────────────────────────────────────────
FROM python:3.11-slim

LABEL maintainer="Financial Sentiment Pipeline"
LABEL description="Streamlit + PySpark + TextBlob sentiment analysis app"

# ── System dependencies (Java for PySpark) ────────────────────────────────────
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    openjdk-21-jre-headless \
    curl \
    procps && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

ENV JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
ENV PATH="$JAVA_HOME/bin:$PATH"

# ── Working directory ─────────────────────────────────────────────────────────
WORKDIR /app

# ── Install Python dependencies ───────────────────────────────────────────────
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# ── Download TextBlob NLTK corpora ────────────────────────────────────────────
RUN python -m textblob.download_corpora

# ── Copy application code ─────────────────────────────────────────────────────
COPY app.py .
COPY nlp_utils.py .
COPY spark_sentiment_pipeline.py .
COPY financial_news.csv .
COPY mongo-init/ ./mongo-init/

# ── Expose Streamlit port ─────────────────────────────────────────────────────
EXPOSE 8501

# ── Healthcheck ───────────────────────────────────────────────────────────────
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:8501/_stcore/health || exit 1

# ── Default entrypoint: run Streamlit ─────────────────────────────────────────
# Override with: docker run <image> python spark_sentiment_pipeline.py
ENTRYPOINT ["streamlit", "run", "app.py", \
    "--server.port=8501", \
    "--server.address=0.0.0.0", \
    "--server.headless=true", \
    "--browser.gatherUsageStats=false"]
