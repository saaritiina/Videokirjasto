import db

def create(username, password_hash):
    db.execute(
        "INSERT INTO users (username, password_hash) VALUES (?, ?)",
        [username, password_hash]
    )

def get_by_username(username):
    sql = "SELECT id, password_hash FROM users WHERE username = ?"
    return db.query(sql, [username])

def get_by_id(user_id):
    return db.query(
        "SELECT id, username FROM users WHERE id = ?",
        [user_id]
    )

