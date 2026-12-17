import sqlite3
import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS fixtures(
  id INTEGER PRIMARY KEY, league_id INT, season INT, round TEXT, date TEXT,
  home_id INT, home_name TEXT, away_id INT, away_name TEXT,
  home_goals INT, away_goals INT, status TEXT,
  players_fetched INT DEFAULT 0, home_elo REAL, away_elo REAL);
CREATE INDEX IF NOT EXISTS ix_fix_date ON fixtures(date);
CREATE TABLE IF NOT EXISTS player_matches(
  fixture_id INT, player_id INT, player_name TEXT, team_id INT, team_name TEXT,
  minutes INT, rating REAL, position TEXT,
  PRIMARY KEY(fixture_id, player_id));
CREATE INDEX IF NOT EXISTS ix_pm_player ON player_matches(player_id);
"""


def connect(path=None):
    conn = sqlite3.connect(path or config.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn
