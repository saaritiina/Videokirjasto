"""Database operations for user accounts."""

import db

def create(username, password_hash):
    """Create a user account using a hashed password."""
    db.execute(
        "INSERT INTO users (username, password_hash) VALUES (?, ?)",
        [username, password_hash]
    )

def get_by_username(username):
    """Find a user by username."""
    sql = "SELECT id, password_hash FROM users WHERE username = ?"
    return db.query(sql, [username])

def get_by_id(user_id):
    """Find a user by ID."""
    return db.query(
        "SELECT id, username FROM users WHERE id = ?",
        [user_id]
    )

