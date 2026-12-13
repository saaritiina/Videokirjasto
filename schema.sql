-- Create a database with this file. 
-- You can do it in terminal after you have cloned the repository:
-- sqlite3 database.db < schema.sql

CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL
);

CREATE TABLE video_links (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    youtube_url TEXT NOT NULL,
    user_id INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE INDEX idx_video_links_user_created_at
ON video_links(user_id, created_at DESC);

CREATE TABLE classes (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE video_link_classes (
    video_link_id INTEGER NOT NULL,
    class_id INTEGER NOT NULL,
    PRIMARY KEY (video_link_id, class_id),
    FOREIGN KEY (video_link_id) REFERENCES video_links(id) ON DELETE CASCADE,
    FOREIGN KEY (class_id) REFERENCES classes(id) ON DELETE CASCADE
);

CREATE TABLE comments (
    id INTEGER PRIMARY KEY,
    content TEXT NOT NULL,
    sent_at TEXT NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id),
    video_link_id INTEGER NOT NULL REFERENCES video_links(id) ON DELETE CASCADE
);