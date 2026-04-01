"""
spark_sentiment_pipeline.py
----------------------------
PySpark pipeline that:
  1. Reads financial_news.csv
  2. Applies the TextBlob sentiment UDF to each headline
  3. Aggregates by (date, ticker, sentiment) → count
  4. Upserts the aggregated documents into MongoDB

Usage:
    python spark_sentiment_pipeline.py
    -- or --
    spark-submit spark_sentiment_pipeline.py
"""

import os
import sys
import logging
from datetime import datetime

from pyspark.sql import SparkSession
from pyspark.sql.functions import udf, col, count
from pyspark.sql.types import StringType
from pymongo import MongoClient, UpdateOne
from pymongo.errors import BulkWriteError

# ── Import our NLP module ─────────────────────────────────────────────────────
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nlp_utils import get_sentiment

# Tell PySpark to use the current Python executable
os.environ['PYSPARK_PYTHON'] = sys.executable
os.environ['PYSPARK_DRIVER_PYTHON'] = sys.executable
# ── Logging setup ─────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

# ── Configuration ─────────────────────────────────────────────────────────────
CSV_PATH = os.getenv("CSV_PATH", "financial_news.csv")

MONGO_URI = os.getenv(
    "MONGO_URI", "mongodb://admin:password123@localhost:27017/"
)
MONGO_DB = os.getenv("MONGO_DB", "sentiment_db")
MONGO_COLLECTION = os.getenv("MONGO_COLLECTION", "sentiment_aggregates")


# ── Register UDF ──────────────────────────────────────────────────────────────
sentiment_udf = udf(get_sentiment, StringType())


def create_spark_session() -> SparkSession:
    """Create and return a local SparkSession."""
    log.info("🚀 Initializing Spark session...")
    spark = (
        SparkSession.builder
        .appName("FinancialSentimentPipeline")
        .master("local[*]")
        # Suppress verbose Spark logs
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.ui.showConsoleProgress", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")
    log.info("✅ Spark session ready")
    return spark


def load_csv(spark: SparkSession, path: str):
    """Load and validate the CSV file into a Spark DataFrame."""
    log.info(f"📂 Loading CSV from: {path}")
    df = (
        spark.read
        .option("header", "true")
        .option("inferSchema", "true")
        .csv(path)
    )
    row_count = df.count()
    log.info(f"   → Loaded {row_count} rows | Columns: {df.columns}")

    # Basic validation
    required_cols = {"date", "ticker", "headline"}
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"CSV is missing required columns: {missing}")

    return df


def apply_sentiment(df):
    """Apply the sentiment UDF to the headline column."""
    log.info("🧠 Applying TextBlob sentiment UDF to headlines...")
    df_with_sentiment = df.withColumn(
        "sentiment",
        sentiment_udf(col("headline"))
    )
    # Show a quick preview in logs
    log.info("   Sample predictions:")
    df_with_sentiment.select("date", "ticker", "sentiment", "headline").show(
        5, truncate=60
    )
    return df_with_sentiment


def aggregate(df):
    """
    Aggregate by (date, ticker, sentiment) to produce a count per group.

    Returns a list of plain Python dicts ready for MongoDB upsert.
    Schema: {date, ticker, sentiment, count, last_updated}
    """
    log.info("📊 Aggregating by (date, ticker, sentiment)...")
    agg_df = (
        df.groupBy("date", "ticker", "sentiment")
        .agg(count("*").alias("count"))
        .orderBy("date", "ticker", "sentiment")
    )

    total_groups = agg_df.count()
    log.info(f"   → {total_groups} aggregated groups produced")
    agg_df.show(20)

    # Convert to Python dicts and cast date to string
    records = []
    for row in agg_df.collect():
        records.append({
            "date": str(row["date"]),
            "ticker": row["ticker"],
            "sentiment": row["sentiment"],
            "count": int(row["count"]),
            "last_updated": datetime.utcnow().isoformat(),
        })
    return records


def upsert_to_mongodb(records: list) -> None:
    """
    Upsert aggregated records into MongoDB using bulk operations.
    Uses updateOne with upsert=True so re-running the pipeline is idempotent.
    """
    if not records:
        log.warning("⚠️  No records to write. Skipping MongoDB upsert.")
        return

    log.info(f"💾 Connecting to MongoDB at {MONGO_URI.split('@')[-1]}...")
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)

    # Ping to verify connection before proceeding
    client.admin.command("ping")
    log.info("   → MongoDB connection verified ✅")

    db = client[MONGO_DB]
    collection = db[MONGO_COLLECTION]

    # Build bulk upsert operations
    operations = [
        UpdateOne(
            filter={
                "date": rec["date"],
                "ticker": rec["ticker"],
                "sentiment": rec["sentiment"],
            },
            update={"$set": rec},
            upsert=True,
        )
        for rec in records
    ]

    try:
        result = collection.bulk_write(operations, ordered=False)
        log.info(
            f"✅ MongoDB upsert complete → "
            f"inserted={result.upserted_count}, "
            f"modified={result.modified_count}, "
            f"matched={result.matched_count}"
        )
    except BulkWriteError as bwe:
        log.error(f"❌ Bulk write error: {bwe.details}")
        raise
    finally:
        client.close()


def run_pipeline() -> None:
    """Orchestrate the full pipeline end-to-end."""
    start = datetime.utcnow()
    log.info("=" * 60)
    log.info("  Financial Sentiment Pipeline — Starting")
    log.info("=" * 60)

    spark = create_spark_session()

    try:
        # Step 1: Load
        df_raw = load_csv(spark, CSV_PATH)

        # Step 2: Sentiment
        df_enriched = apply_sentiment(df_raw)

        # Step 3: Aggregate
        records = aggregate(df_enriched)

        # Step 4: Write to MongoDB
        upsert_to_mongodb(records)

    finally:
        spark.stop()
        log.info("🔒 Spark session stopped")

    elapsed = (datetime.utcnow() - start).total_seconds()
    log.info("=" * 60)
    log.info(f"  Pipeline completed in {elapsed:.2f}s ✅")
    log.info("=" * 60)


if __name__ == "__main__":
    run_pipeline()
