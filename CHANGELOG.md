# Changelog

All notable changes to the Financial Sentiment Pipeline project.

---

## [2.0.0] — 2026-04-01

### Summary

Upgraded the project from a partially-containerized local application to a **fully production-ready system** with complete Docker orchestration, CI/CD automation, comprehensive observability, and updated documentation.

---

### 🆕 Files Created

| File | Purpose |
|------|---------|
| `Dockerfile` | Multi-layer Docker image — Python 3.11 + OpenJDK 17 + PySpark + TextBlob corpora. Entrypoint runs Streamlit on port 8501. Includes healthcheck via `/_stcore/health`. |
| `.github/workflows/main.yml` | GitHub Actions CI/CD pipeline — triggers on push to `main`. Steps: Java 17 setup, Python 3.11 setup, dep install, NLP self-test, pytest, Docker image build. |
| `tests/test_nlp_utils.py` | Pytest unit test suite for `nlp_utils.py`. Tests `get_sentiment()` and `get_sentiment_score()` with positive, negative, neutral, empty, and None inputs. |
| `CHANGELOG.md` | This file — documents all changes made during the production upgrade. |

---

### ✏️ Files Modified

#### `docker-compose.yml`
- **Added `app` service**: Builds from the local `Dockerfile`, maps port `8501:8501`, sets `MONGO_URI` and `CSV_PATH` environment variables, depends on MongoDB with `service_healthy` condition.
- **Added healthcheck to `mongodb`**: Uses `mongosh --eval "db.adminCommand('ping')"` with 10s interval and 5 retries.
- **Updated `mongo-express`**: Changed `depends_on` from simple list to `condition: service_healthy` for proper startup ordering.

#### `app.py` (Streamlit Application)
- **Added** `import logging` and `logging.basicConfig(level=logging.INFO)` at the top.
- **Added** `log = logging.getLogger("streamlit_app")` with startup message.
- **`get_mongo_client()`**: Added `log.info` for connection attempts/success and `log.error` for failures (was previously a bare `except`).
- **`fetch_timeline()`**: Added `log.info` for query start, record counts, and `log.warning` when MongoDB client is None.
- **Live Analyser section**: Added `log.info` when a headline analysis is requested and when results are returned.

#### `nlp_utils.py` (NLP Utilities)
- **Added** `import logging` and `logging.basicConfig(level=logging.INFO)`.
- **Added** `log = logging.getLogger("nlp_utils")`.
- **`get_sentiment()`**: Added `log.warning` for invalid/empty inputs; added `log.debug` for each classification result. Refactored to use a `label` variable before returning.
- **`get_sentiment_score()`**: Added `log.warning` for invalid inputs.

#### `README.md`
- Complete rewrite with Docker Compose quickstart, pipeline execution instructions, test/curl examples, CI/CD overview, log viewing commands, and troubleshooting table.

#### `.gitignore`
- Added entries for `.pytest_cache/` and `tests/__pycache__/`.

#### `spark_sentiment_pipeline.py`
- **No changes.** Already had comprehensive logging at all pipeline stages (start/end, record counts, MongoDB upsert results, error handling). Verified as complete.

---

### 🔄 Interaction Guide — How This Changes Your Workflow

#### Before (Local Development)
```
1. docker-compose up -d          ← Only starts MongoDB
2. pip install -r requirements.txt
3. python spark_sentiment_pipeline.py
4. streamlit run app.py
```

#### After (Containerized Workflow)
```
1. docker-compose up --build -d   ← Starts MongoDB + Mongo Express + Streamlit App
2. docker-compose exec app python spark_sentiment_pipeline.py  ← Run pipeline inside container
3. Open http://localhost:8501     ← App is already running
```

#### CI/CD Integration
- **Push to `main`** → GitHub Actions automatically:
  1. Sets up Java 17 + Python 3.11
  2. Installs all dependencies
  3. Runs all tests (`nlp_utils.py` self-test + pytest suite)
  4. Builds the Docker image
- No manual testing or building needed before merge.

#### Logging & Observability
- All services output structured logs to stdout (Docker captures them)
- View with: `docker-compose logs -f app`
- Log format: `YYYY-MM-DD HH:MM:SS [LEVEL] module — message`
