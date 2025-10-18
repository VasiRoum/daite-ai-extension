-- D-AI-TE Database Schema
-- SQLite 3.x
-- Created: 2025-10-18

-- Enable foreign keys
PRAGMA foreign_keys = ON;

-- Enable WAL mode for better concurrency
PRAGMA journal_mode = WAL;

-- =============================================================================
-- Core Entities
-- =============================================================================

-- 1. Users table
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    location_lat REAL CHECK(location_lat >= -90 AND location_lat <= 90),
    location_lon REAL CHECK(location_lon >= -180 AND location_lon <= 180),
    location_permissions_granted INTEGER DEFAULT 0 CHECK(location_permissions_granted IN (0, 1)),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT username_length CHECK(length(username) >= 3 AND length(username) <= 50)
);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_created_at ON users(created_at);

-- 2. Profiles table
CREATE TABLE IF NOT EXISTS profiles (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    photo_url TEXT NOT NULL,
    photo_hash TEXT,
    bio TEXT CHECK(length(bio) <= 500),
    interests TEXT, -- JSON array
    age INTEGER CHECK(age >= 18 AND age <= 100),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX idx_profiles_user_id ON profiles(user_id);
CREATE INDEX idx_profiles_photo_hash ON profiles(photo_hash);
CREATE INDEX idx_profiles_created_at ON profiles(created_at);

-- 3. Conversations table
CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    user1_id TEXT NOT NULL,
    user2_id TEXT NOT NULL,
    started_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_message_at TIMESTAMP,
    is_active INTEGER DEFAULT 1 CHECK(is_active IN (0, 1)),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user1_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (user2_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT different_users CHECK(user1_id != user2_id)
);

CREATE INDEX idx_conversations_user1_id ON conversations(user1_id);
CREATE INDEX idx_conversations_user2_id ON conversations(user2_id);
CREATE INDEX idx_conversations_last_message_at ON conversations(last_message_at);
CREATE UNIQUE INDEX idx_conversations_users ON conversations(
    CASE WHEN user1_id < user2_id THEN user1_id ELSE user2_id END,
    CASE WHEN user1_id < user2_id THEN user2_id ELSE user1_id END
);

-- 4. Messages table
CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL,
    sender_id TEXT NOT NULL,
    content TEXT NOT NULL CHECK(length(content) >= 1 AND length(content) <= 2000),
    sent_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE,
    FOREIGN KEY (sender_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX idx_messages_conversation_id ON messages(conversation_id);
CREATE INDEX idx_messages_sender_id ON messages(sender_id);
CREATE INDEX idx_messages_sent_at ON messages(sent_at);
CREATE INDEX idx_messages_conversation_sent_at ON messages(conversation_id, sent_at);

-- =============================================================================
-- AI Request Entities
-- =============================================================================

-- 5. AI Requests table
CREATE TABLE IF NOT EXISTS ai_requests (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    conversation_id TEXT,
    feature_type TEXT NOT NULL CHECK(feature_type IN ('authenticity', 'location', 'conversation')),
    request_data TEXT, -- JSON
    processing_time_ms INTEGER CHECK(processing_time_ms >= 0 AND processing_time_ms <= 30000),
    result_status TEXT NOT NULL CHECK(result_status IN ('pending', 'success', 'error', 'rate_limited')),
    error_message TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
);

CREATE INDEX idx_ai_requests_user_id ON ai_requests(user_id);
CREATE INDEX idx_ai_requests_conversation_id ON ai_requests(conversation_id);
CREATE INDEX idx_ai_requests_created_at ON ai_requests(created_at);
CREATE INDEX idx_ai_requests_feature_type_created_at ON ai_requests(user_id, feature_type, created_at);
CREATE INDEX idx_ai_requests_deleted_at ON ai_requests(deleted_at);

-- 6. Authenticity Assessments table
CREATE TABLE IF NOT EXISTS authenticity_assessments (
    id TEXT PRIMARY KEY,
    ai_request_id TEXT NOT NULL UNIQUE,
    profile_id TEXT NOT NULL,
    confidence_score REAL NOT NULL CHECK(confidence_score >= 0 AND confidence_score <= 100),
    tier_classification TEXT NOT NULL CHECK(tier_classification IN ('insufficient_data', 'some_concerns', 'high_confidence_concerns')),
    photo_verification_result TEXT, -- JSON
    conversation_pattern_flags TEXT, -- JSON array
    profile_consistency_score REAL CHECK(profile_consistency_score >= 0 AND profile_consistency_score <= 100),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (ai_request_id) REFERENCES ai_requests(id) ON DELETE CASCADE,
    FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE SET NULL
);

CREATE UNIQUE INDEX idx_authenticity_assessments_ai_request_id ON authenticity_assessments(ai_request_id);
CREATE INDEX idx_authenticity_assessments_profile_id ON authenticity_assessments(profile_id);
CREATE INDEX idx_authenticity_assessments_created_at ON authenticity_assessments(created_at);
CREATE INDEX idx_authenticity_assessments_profile_created_at ON authenticity_assessments(profile_id, created_at);

-- 7. Activity Suggestions table
CREATE TABLE IF NOT EXISTS activity_suggestions (
    id TEXT PRIMARY KEY,
    ai_request_id TEXT NOT NULL,
    place_id TEXT NOT NULL,
    name TEXT NOT NULL,
    address TEXT NOT NULL,
    distance_meters INTEGER NOT NULL CHECK(distance_meters >= 0 AND distance_meters <= 50000),
    price_level INTEGER CHECK(price_level >= 0 AND price_level <= 4),
    rating REAL CHECK(rating >= 1.0 AND rating <= 5.0),
    is_open_now INTEGER DEFAULT 0 CHECK(is_open_now IN (0, 1)),
    relevance_score REAL NOT NULL CHECK(relevance_score >= 0 AND relevance_score <= 100),
    relevance_explanation TEXT,
    place_data TEXT, -- JSON
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (ai_request_id) REFERENCES ai_requests(id) ON DELETE CASCADE
);

CREATE INDEX idx_activity_suggestions_ai_request_id ON activity_suggestions(ai_request_id);
CREATE INDEX idx_activity_suggestions_created_at ON activity_suggestions(created_at);
CREATE INDEX idx_activity_suggestions_relevance_score ON activity_suggestions(ai_request_id, relevance_score DESC);

-- 8. Conversation Prompts table
CREATE TABLE IF NOT EXISTS conversation_prompts (
    id TEXT PRIMARY KEY,
    ai_request_id TEXT NOT NULL,
    prompt_text TEXT NOT NULL CHECK(length(prompt_text) >= 10 AND length(prompt_text) <= 500),
    conversation_stage TEXT NOT NULL CHECK(conversation_stage IN ('initial', 'mid', 'stalled', 'transition')),
    relevance_score REAL NOT NULL CHECK(relevance_score >= 0 AND relevance_score <= 100),
    context_explanation TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (ai_request_id) REFERENCES ai_requests(id) ON DELETE CASCADE
);

CREATE INDEX idx_conversation_prompts_ai_request_id ON conversation_prompts(ai_request_id);
CREATE INDEX idx_conversation_prompts_created_at ON conversation_prompts(created_at);
CREATE INDEX idx_conversation_prompts_relevance_score ON conversation_prompts(ai_request_id, relevance_score DESC);

-- =============================================================================
-- Triggers for updated_at timestamps
-- =============================================================================

CREATE TRIGGER update_users_updated_at
AFTER UPDATE ON users
FOR EACH ROW
BEGIN
    UPDATE users SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER update_profiles_updated_at
AFTER UPDATE ON profiles
FOR EACH ROW
BEGIN
    UPDATE profiles SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

CREATE TRIGGER update_conversations_updated_at
AFTER UPDATE ON conversations
FOR EACH ROW
BEGIN
    UPDATE conversations SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

-- =============================================================================
-- End of schema
-- =============================================================================
