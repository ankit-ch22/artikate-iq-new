-- Initialize database for Iqore ML Service Chat
-- This script runs automatically when the PostgreSQL container starts

-- Create the user_chats table if it doesn't exist
CREATE TABLE IF NOT EXISTS user_chats (
    id SERIAL PRIMARY KEY,
    content TEXT NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create an index on timestamp for better query performance
CREATE INDEX IF NOT EXISTS idx_user_chats_timestamp ON user_chats(timestamp);

-- Insert a sample record to verify the table works
INSERT INTO user_chats (content) VALUES ('Database initialized successfully') ON CONFLICT DO NOTHING;