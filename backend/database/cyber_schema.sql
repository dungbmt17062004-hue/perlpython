-- SQLite schema cho chatbot an ninh mạng (tấn công & phòng thủ)
-- DB này tách riêng với db chính để dễ quản lý.

-- Bảng chủ đề an ninh mạng (attack / defense)
CREATE TABLE IF NOT EXISTS cyber_topics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    -- 'attack', 'defense', 'both', 'other'
    topic_type TEXT NOT NULL DEFAULT 'other',
    -- ví dụ: Web, Network, Malware, Blue Team...
    domain TEXT,
    level TEXT, -- beginner / intermediate / advanced
    description TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_cyber_topics_slug ON cyber_topics(slug);
CREATE INDEX IF NOT EXISTS idx_cyber_topics_type ON cyber_topics(topic_type);

-- Bảng tài liệu / resource (sách, bài viết, lab, tool...)
CREATE TABLE IF NOT EXISTS cyber_resources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    topic_id INTEGER,
    title TEXT NOT NULL,
    resource_type TEXT NOT NULL, -- book / article / lab / tool / note
    source TEXT,                 -- url, file_path, repo...
    is_offensive BOOLEAN DEFAULT 0,
    is_defensive BOOLEAN DEFAULT 0,
    difficulty TEXT,             -- beginner / intermediate / advanced
    tags TEXT,                   -- chuỗi tag dạng "web,sql-injection,owasp"
    summary TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (topic_id) REFERENCES cyber_topics(id)
);

CREATE INDEX IF NOT EXISTS idx_cyber_resources_topic ON cyber_resources(topic_id);
CREATE INDEX IF NOT EXISTS idx_cyber_resources_off_def ON cyber_resources(is_offensive, is_defensive);

-- Phiên chat của người dùng với chatbot
CREATE TABLE IF NOT EXISTS chat_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,                 -- có thể null nếu ẩn danh
    title TEXT,
    topic_id INTEGER,                -- gắn với cyber_topics nếu có
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_activity_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (topic_id) REFERENCES cyber_topics(id)
);

CREATE INDEX IF NOT EXISTS idx_chat_sessions_user ON chat_sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_chat_sessions_topic ON chat_sessions(topic_id);

-- Tin nhắn trong phiên chat
CREATE TABLE IF NOT EXISTS chat_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    role TEXT NOT NULL,              -- user / assistant / system
    content TEXT NOT NULL,
    -- metadata JSON (như: used_docs, model, latency, score...)
    metadata TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES chat_sessions(id)
);

CREATE INDEX IF NOT EXISTS idx_chat_messages_session ON chat_messages(session_id);
CREATE INDEX IF NOT EXISTS idx_chat_messages_created ON chat_messages(created_at);


