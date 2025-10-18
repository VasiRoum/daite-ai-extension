# Data Model: D-AI-TE AI Extension

**Created**: 2025-10-18
**Purpose**: Define entity schemas, relationships, validation rules, and state transitions for D-AI-TE

## Overview

This document specifies the data model for D-AI-TE's demo implementation using SQLite. All entities map to database tables with appropriate indexes, foreign keys, and constraints to ensure data integrity and query performance.

---

## Entity Diagrams

```
┌─────────────┐         ┌──────────────────┐         ┌─────────────┐
│    User     │────────<│  Conversation    │>────────│    User     │
└─────────────┘         └──────────────────┘         └─────────────┘
      │                          │
      │                          │
      │                   ┌──────┴──────┐
      │                   │             │
      ▼                   ▼             ▼
┌─────────────┐     ┌──────────┐  ┌────────────────┐
│   Profile   │     │ Message  │  │  AI Request    │
└─────────────┘     └──────────┘  └────────────────┘
                                        │
                    ┌───────────────────┼───────────────────┐
                    ▼                   ▼                   ▼
        ┌─────────────────────┐ ┌──────────────┐ ┌───────────────────┐
        │ Authenticity        │ │  Activity    │ │  Conversation     │
        │  Assessment         │ │  Suggestion  │ │     Prompt        │
        └─────────────────────┘ └──────────────┘ └───────────────────┘
```

---

## Core Entities

### 1. User

Dating app user who initiates AI features.

**Attributes**:
- `id` (UUID, PK): Unique user identifier
- `username` (VARCHAR(50), UNIQUE, NOT NULL): Display name
- `email` (VARCHAR(255), UNIQUE, NOT NULL): Email address (for demo purposes)
- `location_lat` (DECIMAL(10,8), NULLABLE): Latitude coordinate
- `location_lon` (DECIMAL(11,8), NULLABLE): Longitude coordinate
- `location_permissions_granted` (BOOLEAN, DEFAULT FALSE): Whether user granted location access
- `created_at` (TIMESTAMP, NOT NULL): Account creation time
- `updated_at` (TIMESTAMP, NOT NULL): Last update time

**Validation Rules**:
- `username`: 3-50 characters, alphanumeric + underscores only
- `email`: Valid email format (regex validation)
- `location_lat`: -90 to 90 degrees
- `location_lon`: -180 to 180 degrees

**Indexes**:
- Primary key on `id`
- Unique index on `email`
- Index on `created_at` for recent users queries

**Sample Data** (for demo):
```sql
INSERT INTO users (id, username, email, location_lat, location_lon, location_permissions_granted) VALUES
('user-001', 'sarah_smith', 'sarah@example.com', 40.7128, -74.0060, true),  -- NYC
('user-002', 'marcus_jones', 'marcus@example.com', 40.7580, -73.9855, true), -- NYC
('user-003', 'jessica_williams', 'jessica@example.com', 40.7489, -73.9680, true); -- NYC
```

---

### 2. Profile

User profile data including photos, bio, and interests (subject to authenticity verification).

**Attributes**:
- `id` (UUID, PK): Unique profile identifier
- `user_id` (UUID, FK → users.id, NOT NULL): Owner of this profile
- `photo_url` (VARCHAR(500), NOT NULL): URL to profile photo
- `photo_hash` (VARCHAR(64), NULLABLE): SHA-256 hash of photo for caching PimEyes results
- `bio` (TEXT, NULLABLE): Profile biography
- `interests` (JSON, NULLABLE): Array of interest tags (e.g., ["coffee", "music", "hiking"])
- `age` (INTEGER, NULLABLE): User age
- `created_at` (TIMESTAMP, NOT NULL): Profile creation time
- `updated_at` (TIMESTAMP, NOT NULL): Last update time

**Validation Rules**:
- `photo_url`: Valid HTTP/HTTPS URL
- `interests`: JSON array with max 10 items, each string 1-50 chars
- `age`: 18-100 (dating app age restrictions)
- `bio`: Max 500 characters

**Indexes**:
- Primary key on `id`
- Foreign key on `user_id` with CASCADE delete
- Index on `photo_hash` for PimEyes cache lookups

**Relationships**:
- One User has one Profile (1:1)
- Profile CASCADE deletes when User is deleted

**Sample Data**:
```sql
INSERT INTO profiles (id, user_id, photo_url, bio, interests, age) VALUES
('profile-001', 'user-001', 'https://demo.com/photos/sarah.jpg', 'Love coffee and live music!', '["coffee", "music", "reading"]', 28),
('profile-002', 'user-002', 'https://demo.com/photos/marcus.jpg', 'Exploring the city one cafe at a time', '["coffee", "photography", "travel"]', 32);
```

---

### 3. Conversation

Active chat thread between two users.

**Attributes**:
- `id` (UUID, PK): Unique conversation identifier
- `user1_id` (UUID, FK → users.id, NOT NULL): First participant
- `user2_id` (UUID, FK → users.id, NOT NULL): Second participant
- `started_at` (TIMESTAMP, NOT NULL): Conversation start time
- `last_message_at` (TIMESTAMP, NULLABLE): Timestamp of most recent message
- `is_active` (BOOLEAN, DEFAULT TRUE): Whether conversation is still active
- `created_at` (TIMESTAMP, NOT NULL)
- `updated_at` (TIMESTAMP, NOT NULL)

**Validation Rules**:
- `user1_id` ≠ `user2_id` (constraint: CHECK)
- Unique constraint on (user1_id, user2_id) with canonical ordering

**Indexes**:
- Primary key on `id`
- Foreign keys on `user1_id`, `user2_id` with CASCADE delete
- Unique index on `(LEAST(user1_id, user2_id), GREATEST(user1_id, user2_id))`
- Index on `last_message_at` for recent conversations

**Relationships**:
- Many Conversations per User (M:N through user1_id and user2_id)

**Sample Data**:
```sql
INSERT INTO conversations (id, user1_id, user2_id, started_at, last_message_at) VALUES
('conv-001', 'user-001', 'user-002', '2025-10-15 14:30:00', '2025-10-18 09:15:00');
```

---

### 4. Message

Individual message within a conversation.

**Attributes**:
- `id` (UUID, PK): Unique message identifier
- `conversation_id` (UUID, FK → conversations.id, NOT NULL): Parent conversation
- `sender_id` (UUID, FK → users.id, NOT NULL): Message sender
- `content` (TEXT, NOT NULL): Message text
- `sent_at` (TIMESTAMP, NOT NULL): When message was sent
- `created_at` (TIMESTAMP, NOT NULL)

**Validation Rules**:
- `content`: 1-2000 characters
- `sender_id` must be one of the conversation participants (check via trigger or application logic)

**Indexes**:
- Primary key on `id`
- Foreign key on `conversation_id` with CASCADE delete
- Foreign key on `sender_id` with CASCADE delete
- Index on `(conversation_id, sent_at)` for ordered message retrieval

**Relationships**:
- Many Messages per Conversation (M:1)
- Many Messages per User as sender (M:1)

**Sample Data**:
```sql
INSERT INTO messages (id, conversation_id, sender_id, content, sent_at) VALUES
('msg-001', 'conv-001', 'user-001', 'Hey! I saw you love coffee too!', '2025-10-15 14:30:00'),
('msg-002', 'conv-001', 'user-002', 'Yes! Do you have a favorite cafe?', '2025-10-15 14:32:00');
```

---

## AI Request Entities

### 5. AI Request

User-initiated request for AI feature (Tick, Location, or Chat).

**Attributes**:
- `id` (UUID, PK): Unique request identifier
- `user_id` (UUID, FK → users.id, NOT NULL): User who made the request
- `conversation_id` (UUID, FK → conversations.id, NULLABLE): Context conversation (if applicable)
- `feature_type` (ENUM: 'authenticity', 'location', 'conversation', NOT NULL): Which AI tool was requested
- `request_data` (JSON, NULLABLE): Input parameters for the tool
- `processing_time_ms` (INTEGER, NULLABLE): Time taken to process request
- `result_status` (ENUM: 'pending', 'success', 'error', 'rate_limited', NOT NULL): Request outcome
- `error_message` (TEXT, NULLABLE): Error details if failed
- `created_at` (TIMESTAMP, NOT NULL): Request timestamp
- `deleted_at` (TIMESTAMP, NULLABLE): Soft delete for 30-day retention

**Validation Rules**:
- `feature_type` must be one of: 'authenticity', 'location', 'conversation'
- `result_status` transitions: pending → (success | error | rate_limited)
- `processing_time_ms`: 0-30000 (30 second max timeout)

**Indexes**:
- Primary key on `id`
- Foreign keys on `user_id`, `conversation_id` with CASCADE delete
- Index on `(user_id, feature_type, created_at)` for rate limiting queries
- Index on `deleted_at` for 30-day retention cleanup

**Relationships**:
- Many AI Requests per User (M:1)
- Many AI Requests per Conversation (M:1, optional)
- One AI Request has zero or one result entity (1:0..1)

**Rate Limiting Query**:
```sql
-- Check if user exceeded 10 requests per hour for a feature
SELECT COUNT(*) FROM ai_requests
WHERE user_id = ?
  AND feature_type = ?
  AND created_at > datetime('now', '-1 hour')
  AND deleted_at IS NULL;
```

---

### 6. Authenticity Assessment

Result of Tick (authenticity verification) check.

**Attributes**:
- `id` (UUID, PK): Unique assessment identifier
- `ai_request_id` (UUID, FK → ai_requests.id, UNIQUE, NOT NULL): Parent request
- `profile_id` (UUID, FK → profiles.id, NOT NULL): Profile being assessed
- `confidence_score` (DECIMAL(5,2), NOT NULL): 0.00-100.00 confidence percentage
- `tier_classification` (ENUM: 'insufficient_data', 'some_concerns', 'high_confidence_concerns', NOT NULL): Three-tier system
- `photo_verification_result` (JSON, NULLABLE): PimEyes API response (matches, locations, etc.)
- `conversation_pattern_flags` (JSON, NULLABLE): Detected patterns (e.g., ["automated_responses", "inconsistent_details"])
- `profile_consistency_score` (DECIMAL(5,2), NULLABLE): 0-100 profile internal consistency
- `created_at` (TIMESTAMP, NOT NULL)

**Validation Rules**:
- `confidence_score`: 0.00-100.00
- `tier_classification` maps to score:
  - < 70: 'insufficient_data'
  - 70-85: 'some_concerns'
  - > 85: 'high_confidence_concerns'

**Indexes**:
- Primary key on `id`
- Unique foreign key on `ai_request_id` with CASCADE delete
- Foreign key on `profile_id` with SET NULL on delete
- Index on `(profile_id, created_at)` for caching recent assessments

**Relationships**:
- One Authenticity Assessment per AI Request (1:1)
- Many Authenticity Assessments per Profile (M:1)

**Sample Data**:
```sql
INSERT INTO authenticity_assessments (id, ai_request_id, profile_id, confidence_score, tier_classification) VALUES
('assess-001', 'req-001', 'profile-002', 45.50, 'insufficient_data');
```

---

### 7. Activity Suggestion

Recommended local venue or activity from Location tool.

**Attributes**:
- `id` (UUID, PK): Unique suggestion identifier
- `ai_request_id` (UUID, FK → ai_requests.id, NOT NULL): Parent request
- `place_id` (VARCHAR(255), NOT NULL): Google Places API place identifier
- `name` (VARCHAR(255), NOT NULL): Venue name
- `address` (VARCHAR(500), NOT NULL): Full address
- `distance_meters` (INTEGER, NOT NULL): Distance from user location
- `price_level` (INTEGER, NULLABLE): 0-4 ($ to $$$$)
- `rating` (DECIMAL(2,1), NULLABLE): 1.0-5.0 rating
- `is_open_now` (BOOLEAN, DEFAULT FALSE): Current operational status
- `relevance_score` (DECIMAL(5,2), NOT NULL): 0-100 relevance to conversation context
- `relevance_explanation` (TEXT, NULLABLE): Why this venue matches conversation
- `place_data` (JSON, NULLABLE): Full Google Places API response for caching
- `created_at` (TIMESTAMP, NOT NULL)

**Validation Rules**:
- `distance_meters`: 0-50000 (50km max radius)
- `price_level`: 0-4 or NULL
- `rating`: 1.0-5.0 or NULL
- `relevance_score`: 0.00-100.00

**Indexes**:
- Primary key on `id`
- Foreign key on `ai_request_id` with CASCADE delete
- Index on `(ai_request_id, relevance_score DESC)` for ranking

**Relationships**:
- Many Activity Suggestions per AI Request (M:1)

**Sample Data**:
```sql
INSERT INTO activity_suggestions (id, ai_request_id, place_id, name, address, distance_meters, price_level, rating, relevance_score, relevance_explanation) VALUES
('suggest-001', 'req-002', 'ChIJN1t_tDeuEmsRUsoyG83frY4', 'Blue Bottle Coffee', '123 Main St, New York, NY', 850, 2, 4.5, 95.00, 'Matches conversation interests: coffee, cozy atmosphere');
```

---

### 8. Conversation Prompt

AI-generated conversation suggestion from Chat tool.

**Attributes**:
- `id` (UUID, PK): Unique prompt identifier
- `ai_request_id` (UUID, FK → ai_requests.id, NOT NULL): Parent request
- `prompt_text` (TEXT, NOT NULL): Suggested message text
- `conversation_stage` (ENUM: 'initial', 'mid', 'stalled', 'transition', NOT NULL): When to use this prompt
- `relevance_score` (DECIMAL(5,2), NOT NULL): 0-100 relevance to current conversation
- `context_explanation` (TEXT, NULLABLE): Why this prompt is relevant
- `created_at` (TIMESTAMP, NOT NULL)

**Validation Rules**:
- `prompt_text`: 10-500 characters
- `conversation_stage`: One of ['initial', 'mid', 'stalled', 'transition']
- `relevance_score`: 0.00-100.00

**Indexes**:
- Primary key on `id`
- Foreign key on `ai_request_id` with CASCADE delete
- Index on `(ai_request_id, relevance_score DESC)` for ranking

**Relationships**:
- Many Conversation Prompts per AI Request (M:1)

**Sample Data**:
```sql
INSERT INTO conversation_prompts (id, ai_request_id, prompt_text, conversation_stage, relevance_score) VALUES
('prompt-001', 'req-003', 'What kind of music do you listen to?', 'mid', 88.50);
```

---

## State Transitions

### AI Request Status Flow

```
[User initiates tool] → pending
                          │
              ┌───────────┼───────────┐
              ▼           ▼           ▼
           success     error    rate_limited
```

**States**:
- `pending`: Request received, processing in progress
- `success`: Tool completed successfully, results available
- `error`: Tool failed (API error, timeout, invalid input)
- `rate_limited`: User exceeded 10 requests/hour limit

**Transitions**:
- pending → success: Normal completion within timeout
- pending → error: Exception, timeout, or validation failure
- pending → rate_limited: Pre-flight check detects exceeded limit

---

## Data Retention & Cleanup

### 30-Day Rolling Window

All tables with `deleted_at` column implement soft deletes:

```sql
-- Cleanup job (run daily via cron or scheduled task)
DELETE FROM ai_requests WHERE deleted_at < datetime('now', '-30 days');
DELETE FROM authenticity_assessments WHERE created_at < datetime('now', '-30 days');
DELETE FROM activity_suggestions WHERE created_at < datetime('now', '-30 days');
DELETE FROM conversation_prompts WHERE created_at < datetime('now', '-30 days');
```

Hard deletes after 30 days to comply with GDPR data minimization.

---

## Summary

**Total Entities**: 8 (3 core + 5 AI-related)
**Total Tables**: 8 (direct 1:1 mapping)
**Foreign Key Relationships**: 12
**Indexes**: 25+ for query performance
**Constraints**: Enums, unique constraints, check constraints per validation rules

**Next Steps**: Proceed to API contracts (OpenAPI specs for agent tools)
