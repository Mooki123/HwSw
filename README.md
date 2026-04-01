# 📈 Financial Sentiment Pipeline

A production-ready, fully containerized financial news sentiment analysis system built with **PySpark**, **TextBlob**, **MongoDB**, and **Streamlit**.

```
financial_news.csv
       │
       ▼
[PySpark Pipeline]  ──── TextBlob NLP UDF ────►  sentiment per headline
       │
       ▼
  [MongoDB]  ──── aggregated (date, ticker, sentiment, count)
       │
       ▼
[Streamlit App]
  ├── Live Headline Analyser  (instant TextBlob)
  └── Historical Timeline     (query MongoDB → chart)
```

---

## 📁 Project Structure

```
hwsw/
├── Dockerfile                    # App container (Python 3.11 + Java 17 + PySpark)
├── docker-compose.yml            # Full stack: MongoDB + Mongo Express + App
├── .github/
│   └── workflows/
│       └── main.yml              # CI/CD pipeline (GitHub Actions)
├── mongo-init/
│   └── init.js                   # DB init: creates collection + indexes
├── tests/
│   └── test_nlp_utils.py         # Pytest unit tests for NLP functions
├── financial_news.csv            # 30-row dummy dataset (5 tickers, 10 days)
├── nlp_utils.py                  # TextBlob sentiment module
├── spark_sentiment_pipeline.py   # PySpark + MongoDB writer pipeline
├── app.py                        # Streamlit web app
├── requirements.txt              # Python dependencies
├── CHANGELOG.md                  # Detailed change log
└── README.md                     # ← You are here
```

---

## ✅ Prerequisites

| Tool               | Version  | Notes                          |
|--------------------|----------|--------------------------------|
| Docker             | 20.10+   | Required for containerization  |
| Docker Compose     | v2+      | Orchestrates all services      |
| Git                | 2.x+     | For cloning and CI/CD          |

> **Note:** Python, Java, and all dependencies are bundled inside the Docker image. No local installation is needed.

---

## 🚀 Quick Start — Docker Compose

### 1. Clone the Repository

```bash
git clone <your-repo-url>
cd hwsw
```

### 2. Build and Start All Services

```bash
docker-compose up --build -d
```

This starts three containers:

| Container           | Port    | Description                          |
|---------------------|---------|--------------------------------------|
| `sentiment_mongo`   | `27017` | MongoDB database                     |
| `sentiment_mongo_ui`| `8081`  | Mongo Express (DB admin web UI)      |
| `sentiment_app`     | `8501`  | Streamlit web application            |

### 3. Verify Services Are Running

```bash
docker-compose ps
```

All three services should show `Up (healthy)`.

### 4. Open the Application

- **Streamlit App:** [http://localhost:8501](http://localhost:8501)
- **Mongo Express:** [http://localhost:8081](http://localhost:8081)

---

## 🔄 Running the Spark Pipeline

The Spark pipeline reads `financial_news.csv`, classifies headlines, and writes aggregated results to MongoDB. Run it **inside** the app container:

```bash
docker-compose exec app python spark_sentiment_pipeline.py
```

Expected log output:
```
2026-04-01 10:00:00 [INFO] 🚀 Initializing Spark session...
2026-04-01 10:00:02 [INFO] ✅ Spark session ready
2026-04-01 10:00:02 [INFO] 📂 Loading CSV from: /app/financial_news.csv
2026-04-01 10:00:03 [INFO] 🧠 Applying TextBlob sentiment UDF to headlines...
2026-04-01 10:00:04 [INFO] 📊 Aggregating by (date, ticker, sentiment)...
2026-04-01 10:00:05 [INFO] ✅ MongoDB upsert complete → inserted=X, modified=Y
2026-04-01 10:00:05 [INFO] Pipeline completed in 5.2s ✅
```

---

## 🧪 Testing the Application

### Via the Streamlit UI

1. Open [http://localhost:8501](http://localhost:8501)
2. **Tab 1 — Live Headline Analyser:**
   - Type a financial headline (e.g., *"Reliance reports record quarterly profit"*)
   - Click **Analyse Sentiment**
   - View: Sentiment label, Polarity score, Subjectivity score
3. **Tab 2 — Historical Timeline:**
   - Select a ticker (e.g., `RELIANCE.NS`)
   - Pick a date range
   - Click **Load Timeline** to view the sentiment trend chart

### Via curl (Health Check)

```bash
# Check if the Streamlit app is healthy
curl http://localhost:8501/_stcore/health
# Expected: "ok"
```

### Running Unit Tests

```bash
# Run inside the container
docker-compose exec app python -m pytest tests/ -v

# Or locally (if you have the venv set up)
python -m pytest tests/ -v
```

---

## 📋 Viewing Logs

All services have structured logging enabled:

```bash
# All services
docker-compose logs -f

# App only
docker-compose logs -f app

# MongoDB only
docker-compose logs -f mongodb
```

---

## 🔁 CI/CD Pipeline (GitHub Actions)

The pipeline at `.github/workflows/main.yml` triggers on every `push` to `main`:

| Step                  | Description                                |
|-----------------------|--------------------------------------------|
| **Checkout**          | Clones the repository                      |
| **Setup Java 17**     | Installs JDK for PySpark                   |
| **Setup Python 3.11** | Installs Python with pip caching           |
| **Install deps**      | `pip install -r requirements.txt` + pytest |
| **TextBlob corpora**  | Downloads NLTK data                        |
| **NLP self-test**     | Runs `python nlp_utils.py`                 |
| **Pytest**            | Runs `python -m pytest tests/ -v`          |
| **Docker build**      | Builds the production Docker image         |

---

## 🛑 Stopping the Application

```bash
# Stop all services
docker-compose down

# Stop and remove volumes (clears MongoDB data)
docker-compose down -v
```

---

## 🐛 Troubleshooting

| Problem                        | Solution                                                       |
|--------------------------------|----------------------------------------------------------------|
| **Containers won't start**     | Run `docker-compose down -v && docker-compose up --build -d`   |
| **MongoDB connection refused** | Wait 10s for healthcheck; check `docker-compose logs mongodb`  |
| **No timeline data**           | Run the pipeline first: `docker-compose exec app python spark_sentiment_pipeline.py` |
| **Port conflict on 8501**      | Change the port mapping in `docker-compose.yml` (e.g., `8502:8501`) |
| **Docker build fails**         | Ensure Docker has at least 4 GB RAM allocated                  |

---

## 📄 License

This project is for educational and demonstration purposes.
