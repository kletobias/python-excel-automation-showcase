-- SQLite Database Schema for Chat Export System
-- Demonstrates FTS5 full-text search capabilities and structured data storage

-- Main conversations table with metadata
CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    title TEXT,
    created_date TEXT,
    updated_date TEXT,
    message_count INTEGER DEFAULT 0,
    has_code_blocks BOOLEAN DEFAULT 0,
    total_characters INTEGER DEFAULT 0,
    conversation_tags TEXT,
    model_used TEXT,
    conversation_type TEXT
);

-- Individual messages within conversations  
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id TEXT,
    role TEXT CHECK(role IN ('user', 'assistant', 'system')),
    content TEXT,
    timestamp TEXT,
    message_index INTEGER,
    content_type TEXT DEFAULT 'text',
    has_attachments BOOLEAN DEFAULT 0,
    character_count INTEGER DEFAULT 0,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id)
);

-- Full-text search index for conversation content
CREATE VIRTUAL TABLE IF NOT EXISTS conversations_fts USING fts5(
    id UNINDEXED,
    title,
    content,
    tags,
    content=conversations,
    content_rowid=rowid
);

-- Full-text search index for message content
CREATE VIRTUAL TABLE IF NOT EXISTS messages_fts USING fts5(
    conversation_id UNINDEXED,
    role UNINDEXED, 
    content,
    timestamp UNINDEXED,
    content=messages,
    content_rowid=id
);

-- Indexes for performance optimization
CREATE INDEX IF NOT EXISTS idx_conversations_created_date ON conversations(created_date);
CREATE INDEX IF NOT EXISTS idx_conversations_message_count ON conversations(message_count);
CREATE INDEX IF NOT EXISTS idx_messages_conversation_id ON messages(conversation_id);
CREATE INDEX IF NOT EXISTS idx_messages_timestamp ON messages(timestamp);
CREATE INDEX IF NOT EXISTS idx_messages_role ON messages(role);

-- Triggers to maintain FTS indexes
CREATE TRIGGER IF NOT EXISTS conversations_fts_insert AFTER INSERT ON conversations BEGIN
  INSERT INTO conversations_fts(id, title, content, tags) 
  VALUES (new.id, new.title, '', new.conversation_tags);
END;

CREATE TRIGGER IF NOT EXISTS conversations_fts_delete AFTER DELETE ON conversations BEGIN
  DELETE FROM conversations_fts WHERE id = old.id;
END;

CREATE TRIGGER IF NOT EXISTS conversations_fts_update AFTER UPDATE ON conversations BEGIN
  DELETE FROM conversations_fts WHERE id = old.id;
  INSERT INTO conversations_fts(id, title, content, tags) 
  VALUES (new.id, new.title, '', new.conversation_tags);
END;

CREATE TRIGGER IF NOT EXISTS messages_fts_insert AFTER INSERT ON messages BEGIN
  INSERT INTO messages_fts(conversation_id, role, content, timestamp) 
  VALUES (new.conversation_id, new.role, new.content, new.timestamp);
END;

CREATE TRIGGER IF NOT EXISTS messages_fts_delete AFTER DELETE ON messages BEGIN
  DELETE FROM messages_fts WHERE rowid = old.id;
END;

CREATE TRIGGER IF NOT EXISTS messages_fts_update AFTER UPDATE ON messages BEGIN
  DELETE FROM messages_fts WHERE rowid = old.id;
  INSERT INTO messages_fts(conversation_id, role, content, timestamp) 
  VALUES (new.conversation_id, new.role, new.content, new.timestamp);
END;

-- Views for common queries
CREATE VIEW IF NOT EXISTS conversation_summary AS
SELECT 
    c.id,
    c.title,
    c.created_date,
    c.message_count,
    c.total_characters,
    c.model_used,
    COUNT(m.id) as actual_message_count,
    MIN(m.timestamp) as first_message_time,
    MAX(m.timestamp) as last_message_time
FROM conversations c
LEFT JOIN messages m ON c.id = m.conversation_id
GROUP BY c.id, c.title, c.created_date, c.message_count, c.total_characters, c.model_used;

-- Sample search queries for demonstration

/*
-- Search conversations by content
SELECT c.title, c.created_date, snippet(conversations_fts, 1, '<b>', '</b>', '...', 32) as snippet
FROM conversations_fts 
JOIN conversations c ON conversations_fts.id = c.id
WHERE conversations_fts MATCH 'python AND data'
ORDER BY rank;

-- Search messages across all conversations
SELECT c.title, m.role, snippet(messages_fts, 2, '<b>', '</b>', '...', 64) as snippet
FROM messages_fts
JOIN messages m ON messages_fts.rowid = m.id
JOIN conversations c ON m.conversation_id = c.id  
WHERE messages_fts MATCH 'machine learning'
ORDER BY m.timestamp DESC;

-- Analytics queries
SELECT 
    DATE(created_date) as date,
    COUNT(*) as conversations_created,
    SUM(message_count) as total_messages,
    AVG(message_count) as avg_messages_per_conversation
FROM conversations 
WHERE created_date >= date('now', '-30 days')
GROUP BY DATE(created_date)
ORDER BY date;
*/