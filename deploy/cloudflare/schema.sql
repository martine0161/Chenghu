CREATE TABLE IF NOT EXISTS matches (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  player_alias TEXT NOT NULL,
  outcome TEXT NOT NULL,
  belief_voices INTEGER NOT NULL,
  debunked_count INTEGER NOT NULL,
  elapsed_sec REAL NOT NULL,
  created_at TEXT NOT NULL
);
