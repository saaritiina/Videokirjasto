"""Database operations for video links and their classes."""

from flask import request
import db

def get_classes():
    """Return all available classes ordered by name."""
    return db.query("SELECT id, name FROM classes ORDER BY name")

def create_link(title, youtube_url, user_id):
    """Create a video link and return its ID."""
    db.execute(
            """
            INSERT INTO video_links (title, youtube_url, user_id)
            VALUES (?, ?, ?)
            """,
            [title, youtube_url, user_id]
        )
    return db.last_insert_id()

def get_owned_link(link_id, user_id):
    """Find a video link if it belongs to the specified user."""
    return db.query(
        """
        SELECT id, title, youtube_url
        FROM video_links
        WHERE id = ? AND user_id = ?
        """,
        [link_id, user_id]
    )

def update_link(link_id, user_id, title, youtube_url):
    """Update an owned video link."""
    db.execute(
        """
        UPDATE video_links
        SET title = ?, youtube_url = ?
        WHERE id = ? AND user_id = ?
        """,
        [title, youtube_url, link_id, user_id]
    )

def get_selected_classes(link_id):
    """Return the class IDs assigned to a video link."""
    return db.query(
        """
        SELECT class_id
        FROM video_link_classes
        WHERE video_link_id = ?
        """,
        [link_id]
    )

def get_link_details(link_id):
    """Return a video link with its owner's username."""
    return db.query(
        """
        SELECT
            v.id,
            v.user_id,
            v.title,
            v.youtube_url,
            u.username
        FROM video_links v
        JOIN users u ON v.user_id = u.id
        WHERE v.id = ?
        """,
        [link_id]
    )

def get_link_classes(link_id):
    """Return the classes assigned to a video link."""
    return db.query(
        """
        SELECT c.name
        FROM classes c
        JOIN video_link_classes vlc ON vlc.class_id = c.id
        WHERE vlc.video_link_id = ?
        ORDER BY c.name
        """,
        [link_id]
    )

def delete_link(link_id, user_id):
    """Delete a video link owned by the specified user."""
    db.execute(
        """
        DELETE FROM video_links
        WHERE id = ? AND user_id = ?
        """,
        [link_id, user_id]
    )

def get_by_user(user_id):
    """Return video links created by the specified user."""
    return db.query(
        """
        SELECT id, title, created_at
        FROM video_links
        WHERE user_id = ?
        ORDER BY created_at DESC
        """,
        [user_id]
    )

def _search_filter(search_query):
    """Return the SQL filter and parameters for a link search."""
    if not search_query:
        return "", []

    pattern = "%" + search_query + "%"
    return (
        """
        WHERE v.title LIKE ?
           OR v.youtube_url LIKE ?
           OR EXISTS (
                SELECT 1
                FROM video_link_classes vlc
                JOIN classes c ON c.id = vlc.class_id
                WHERE vlc.video_link_id = v.id
                  AND c.name LIKE ?
           )
        """,
        [pattern, pattern, pattern]
    )

def search_links(search_query, limit, offset):
    """Return one page of matching video links."""
    search_filter, params = _search_filter(search_query)

    sql = """
    SELECT
        v.id,
        v.user_id,
        v.title,
        v.youtube_url,
        u.username
    FROM video_links v
    JOIN users u ON v.user_id = u.id
    """ + search_filter + """
    ORDER BY v.id DESC
    LIMIT ? OFFSET ?
    """

    return db.query(sql, params + [limit, offset])

def count_search_links(search_query):
    """Return the number of links matching a search."""
    search_filter, params = _search_filter(search_query)

    sql = """
    SELECT COUNT(*) AS total
    FROM video_links v
    JOIN users u ON v.user_id = u.id
    """ + search_filter

    result = db.query(sql, params)
    return result[0]["total"]

def link_exists(link_id):
    """Check whether a video link exists."""
    result = db.query(
        "SELECT id FROM video_links WHERE id = ?",
        [link_id]
    )
    return bool(result)

def save_link_classes(link_id):
    """Replace a link's class assignments using submitted form data."""
    db.execute(
        "DELETE FROM video_link_classes WHERE video_link_id = ?",
        [link_id]
    )
    existing_classes = get_classes()
    valid_ids = {int(item["id"]) for item in existing_classes}

    for class_id in request.form.getlist("class_ids"):
        try:
            class_id = int(class_id)
        except ValueError:
            continue

        if class_id in valid_ids:
            db.execute(
                """
                INSERT OR IGNORE INTO video_link_classes
                    (video_link_id, class_id)
                VALUES (?, ?)
                """,
                [link_id, class_id]
            )
    new_names = request.form.get("new_classes", "")
    names = {name.strip().upper()
            for name in new_names.split(",")
            if name.strip()
    }
    class_ids_by_name = {
        item["name"].casefold().upper(): int(item["id"])
        for item in get_classes()
    }
    for name in names:
        class_id = class_ids_by_name.get(name)
        if class_id is None:
            # New class names are inserted into the database as uppercase
            db.execute(
                "INSERT OR IGNORE INTO classes (name) VALUES (?)",
                [name]
            )

            result = db.query(
                "SELECT id FROM classes WHERE name = ?",
                [name]
            )

            if not result:
                continue

            class_id = int(result[0]["id"])
            class_ids_by_name[name] = class_id

        db.execute(
            """
            INSERT OR IGNORE INTO video_link_classes
                (video_link_id, class_id)
            VALUES (?, ?)
            """,
            [link_id, class_id]
        )
