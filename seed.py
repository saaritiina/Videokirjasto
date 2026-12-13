"""Create synthetic video links for local performance testing."""

import sqlite3
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash


DATABASE = "database.db"
TEST_USERNAME = "load_test_user"
TEST_PASSWORD = "LoadTestPassword123"
LINK_COUNT = 100_000
BATCH_SIZE = 5_000


def main():
    """Create the test user and synthetic video links."""
    connection = sqlite3.connect(DATABASE)
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        with connection:
            connection.execute(
                """
                INSERT OR IGNORE INTO users (username, password_hash)
                VALUES (?, ?)
                """,
                [
                    TEST_USERNAME,
                    generate_password_hash(TEST_PASSWORD)
                ]
            )

            # Reset the password so the test account credentials are known.
            connection.execute(
                "UPDATE users SET password_hash = ? WHERE username = ?",
                [
                    generate_password_hash(TEST_PASSWORD),
                    TEST_USERNAME
                ]
            )

            user_id = connection.execute(
                "SELECT id FROM users WHERE username = ?",
                [TEST_USERNAME]
            ).fetchone()[0]

            # Delete only rows created by this script for the test user.
            connection.execute(
                """
                DELETE FROM video_links
                WHERE user_id = ? AND title LIKE 'LOADTEST:%'
                """,
                [user_id]
            )

            now = datetime.now()
            rows = []

            for number in range(1, LINK_COUNT + 1):
                created_at = now - timedelta(seconds=number)
                rows.append(
                    (
                        f"LOADTEST: Video {number:06d}",
                        f"https://example.com/videos/{number}",
                        user_id,
                        created_at.isoformat(sep=" ", timespec="seconds")
                    )
                )

                if len(rows) == BATCH_SIZE:
                    connection.executemany(
                        """
                        INSERT INTO video_links
                            (title, youtube_url, user_id, created_at)
                        VALUES (?, ?, ?, ?)
                        """,
                        rows
                    )
                    rows.clear()

            if rows:
                connection.executemany(
                    """
                    INSERT INTO video_links
                        (title, youtube_url, user_id, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    rows
                )

        print(f"Created {LINK_COUNT:,} test links.")
        print(f"Test login: {TEST_USERNAME} / {TEST_PASSWORD}")

    finally:
        connection.close()


if __name__ == "__main__":
    main()
