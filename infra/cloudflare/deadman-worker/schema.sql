CREATE TABLE IF NOT EXISTS heartbeats (
  node TEXT PRIMARY KEY,
  last_seen INTEGER NOT NULL,
  alerted_at INTEGER
);
