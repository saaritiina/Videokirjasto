"""Database operations for video-link comments."""

import db

def get_comments(video_link_id):
    """Return comments for a video link with their authors."""
    sql = """
    SELECT
        c.id,
        c.content,
        c.sent_at,
        c.user_id,
        u.username
    FROM comments c
    JOIN users u ON c.user_id = u.id
    WHERE c.video_link_id = ?
    ORDER BY c.id
    """
    return db.query(sql, [video_link_id])

def count_by_user(user_id):
    """Return the number of comments written by a user."""
    result = db.query(
        "SELECT COUNT(*) AS comment_count FROM comments WHERE user_id = ?",
        [user_id]
    )
    return result[0]["comment_count"]

def add_comment(content, user_id, video_link_id):
    """Add a comment to a video link."""
    sql = """
    INSERT INTO comments (content, sent_at, user_id, video_link_id)
    VALUES (?, datetime('now'), ?, ?)
    """
    db.execute(sql, [content, user_id, video_link_id])

def remove_comment(comment_id, user_id):
    """Delete a user's comment and return its video link ID."""
    result = db.query(
        """
        SELECT video_link_id
        FROM comments
        WHERE id = ? AND user_id = ?
        """,
        [comment_id, user_id]
    )

    if not result:
        return None

    video_link_id = result[0]["video_link_id"]

    db.execute(
        "DELETE FROM comments WHERE id = ? AND user_id = ?",
        [comment_id, user_id]
    )

    return video_link_id
