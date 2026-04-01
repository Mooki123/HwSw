// MongoDB Initialization Script
// Creates the sentiment_db database with proper indexes

db = db.getSiblingDB('sentiment_db');

db.createCollection('sentiment_aggregates');

// Index for fast queries by ticker + date range (most common query pattern)
db.sentiment_aggregates.createIndex({ ticker: 1, date: -1 });

// Index for date-based queries
db.sentiment_aggregates.createIndex({ date: -1 });

// Compound unique index to avoid duplicate entries from re-runs
db.sentiment_aggregates.createIndex(
  { date: 1, ticker: 1, sentiment: 1 },
  { unique: true }
);

print("✅ sentiment_db initialized with indexes on sentiment_aggregates collection");
