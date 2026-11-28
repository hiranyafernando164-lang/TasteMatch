CREATE TABLE IF NOT EXISTS foods (
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, cuisine TEXT NOT NULL,
  diet TEXT NOT NULL CHECK (diet IN ('vegan','vegetarian','non-veg')),
  calories INTEGER NOT NULL, protein REAL NOT NULL, carbs REAL NOT NULL, fat REAL NOT NULL,
  tags TEXT NOT NULL DEFAULT '',
  owner_id INTEGER REFERENCES users(id),   -- NULL = built-in catalogue, else a user's own food
  serving_g REAL                           -- weight the nutrition values refer to (NULL = per serving, weight unknown)
);
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY, name TEXT NOT NULL,
  diet TEXT NOT NULL DEFAULT 'any' CHECK (diet IN ('any','vegetarian','vegan')),
  calorie_goal INTEGER NOT NULL DEFAULT 2000
);
CREATE TABLE IF NOT EXISTS ratings (
  user_id INTEGER NOT NULL REFERENCES users(id), food_id INTEGER NOT NULL REFERENCES foods(id),
  rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5), PRIMARY KEY (user_id, food_id)
);
CREATE TABLE IF NOT EXISTS meal_log (
  id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
  food_id INTEGER NOT NULL REFERENCES foods(id), servings REAL NOT NULL DEFAULT 1,
  grams REAL,
  logged_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_log_user_time ON meal_log(user_id, logged_at);
CREATE UNIQUE INDEX IF NOT EXISTS uq_food_name_owner ON foods(name, COALESCE(owner_id, 0));
