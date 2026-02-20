import sqlite3
import os

os.makedirs("data", exist_ok=True)

conn = sqlite3.connect("data/db.sqlite", check_same_thread=False)
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS watched_users (
    roblox_user_id INTEGER PRIMARY KEY,
    username TEXT,
    added_at INTEGER,
    is_active INTEGER
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS friends (
    owner_id INTEGER,
    friend_id INTEGER,
    username TEXT,
    first_seen INTEGER,
    last_seen INTEGER,
    is_active INTEGER,
    PRIMARY KEY(owner_id, friend_id)
)
""")

conn.commit()