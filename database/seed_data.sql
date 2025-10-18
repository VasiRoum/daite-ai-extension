-- D-AI-TE Sample Seed Data
-- For demo and testing purposes

-- Insert sample users
INSERT INTO users (id, username, email, location_lat, location_lon, location_permissions_granted, created_at) VALUES
('user-001', 'sarah_smith', 'sarah@example.com', 40.7128, -74.0060, 1, '2025-10-15 10:00:00'),
('user-002', 'marcus_jones', 'marcus@example.com', 40.7580, -73.9855, 1, '2025-10-15 10:15:00'),
('user-003', 'jessica_williams', 'jessica@example.com', 40.7489, -73.9680, 1, '2025-10-15 10:30:00'),
('user-004', 'david_brown', 'david@example.com', 40.7614, -73.9776, 1, '2025-10-15 11:00:00'),
('user-005', 'emily_davis', 'emily@example.com', 40.7282, -73.9942, 1, '2025-10-15 11:30:00'),
('user-006', 'fake_user_001', 'fake@example.com', 40.7128, -74.0060, 0, '2025-10-16 09:00:00'),
('user-007', 'new_user_003', 'newuser@example.com', 40.7128, -74.0060, 0, '2025-10-17 14:00:00'),
('user-008', 'alex_martin', 'alex@example.com', 40.7484, -73.9857, 1, '2025-10-15 12:00:00'),
('user-009', 'taylor_anderson', 'taylor@example.com', 40.7549, -73.9840, 1, '2025-10-15 13:00:00'),
('user-010', 'jordan_lee', 'jordan@example.com', 40.7614, -73.9776, 1, '2025-10-15 14:00:00');

-- Insert sample profiles
INSERT INTO profiles (id, user_id, photo_url, bio, interests, age, created_at) VALUES
('profile-001', 'user-001', 'https://demo.com/photos/sarah.jpg', 'Love coffee and live music! Always up for exploring new cafes.', '["coffee", "music", "reading"]', 28, '2025-10-15 10:05:00'),
('profile-002', 'user-002', 'https://demo.com/photos/marcus.jpg', 'Exploring the city one cafe at a time. Photography enthusiast.', '["coffee", "photography", "travel"]', 32, '2025-10-15 10:20:00'),
('profile-003', 'user-003', 'https://demo.com/photos/jessica.jpg', 'Foodie and yoga instructor. Lets grab brunch!', '["food", "yoga", "hiking"]', 26, '2025-10-15 10:35:00'),
('profile-004', 'user-004', 'https://demo.com/photos/david.jpg', 'Music producer and vinyl collector. Jazz lover.', '["music", "vinyl", "jazz"]', 30, '2025-10-15 11:05:00'),
('profile-005', 'user-005', 'https://demo.com/photos/emily.jpg', 'Artist and bookworm. Looking for museum dates!', '["art", "books", "museums"]', 27, '2025-10-15 11:35:00'),
('profile-006', 'user-006', 'https://stock-photos.com/generic-model-123.jpg', 'Just looking to meet new people!', '["travel", "food"]', 25, '2025-10-16 09:05:00'),
('profile-007', 'user-007', 'https://demo.com/photos/newuser.jpg', 'New to the city!', '["exploring"]', 24, '2025-10-17 14:05:00'),
('profile-008', 'user-008', 'https://demo.com/photos/alex.jpg', 'Tech enthusiast and coffee addict. Lets code over coffee!', '["tech", "coffee", "coding"]', 29, '2025-10-15 12:05:00'),
('profile-009', 'user-009', 'https://demo.com/photos/taylor.jpg', 'Runner and healthy living advocate. Early morning person!', '["running", "health", "outdoors"]', 31, '2025-10-15 13:05:00'),
('profile-010', 'user-010', 'https://demo.com/photos/jordan.jpg', 'Musician and night owl. Live music is life.', '["music", "concerts", "nightlife"]', 28, '2025-10-15 14:05:00');

-- Insert sample conversations
INSERT INTO conversations (id, user1_id, user2_id, started_at, last_message_at, is_active, created_at) VALUES
('conv-001', 'user-001', 'user-002', '2025-10-15 14:30:00', '2025-10-18 09:15:00', 1, '2025-10-15 14:30:00'),
('conv-002', 'user-003', 'user-004', '2025-10-16 10:00:00', '2025-10-18 08:45:00', 1, '2025-10-16 10:00:00'),
('conv-003', 'user-001', 'user-005', '2025-10-16 15:20:00', '2025-10-17 20:10:00', 1, '2025-10-16 15:20:00'),
('conv-004', 'user-002', 'user-008', '2025-10-17 11:00:00', '2025-10-18 10:30:00', 1, '2025-10-17 11:00:00'),
('conv-005', 'user-001', 'user-006', '2025-10-17 16:00:00', '2025-10-17 16:05:00', 1, '2025-10-17 16:00:00');

-- Insert sample messages for conv-001 (Sarah and Marcus - coffee lovers)
INSERT INTO messages (id, conversation_id, sender_id, content, sent_at, created_at) VALUES
('msg-001', 'conv-001', 'user-001', 'Hey! I saw you love coffee too!', '2025-10-15 14:30:00', '2025-10-15 14:30:00'),
('msg-002', 'conv-001', 'user-002', 'Yes! Do you have a favorite cafe?', '2025-10-15 14:32:00', '2025-10-15 14:32:00'),
('msg-003', 'conv-001', 'user-001', 'I love Blue Bottle in Brooklyn. Have you been?', '2025-10-15 14:35:00', '2025-10-15 14:35:00'),
('msg-004', 'conv-001', 'user-002', 'Not yet, but Ive heard great things! Maybe we could check it out together?', '2025-10-15 14:40:00', '2025-10-15 14:40:00'),
('msg-005', 'conv-001', 'user-001', 'That sounds perfect! What kind of music do you listen to?', '2025-10-18 09:15:00', '2025-10-18 09:15:00');

-- Insert sample messages for conv-002 (Jessica and David - food and music)
INSERT INTO messages (id, conversation_id, sender_id, content, sent_at, created_at) VALUES
('msg-006', 'conv-002', 'user-003', 'Your profile says you love jazz! Any recommendations?', '2025-10-16 10:00:00', '2025-10-16 10:00:00'),
('msg-007', 'conv-002', 'user-004', 'Definitely check out Smalls Jazz Club in the Village. The vibe is incredible.', '2025-10-16 10:15:00', '2025-10-16 10:15:00'),
('msg-008', 'conv-002', 'user-003', 'I love that place! Have you tried their brunch menu at the restaurant next door?', '2025-10-18 08:45:00', '2025-10-18 08:45:00');

-- Insert sample messages for conv-003 (Sarah and Emily - art and books)
INSERT INTO messages (id, conversation_id, sender_id, content, sent_at, created_at) VALUES
('msg-009', 'conv-003', 'user-005', 'Hi Sarah! I noticed we both love exploring the city. Have you been to the new art exhibit at MoMA?', '2025-10-16 15:20:00', '2025-10-16 15:20:00'),
('msg-010', 'conv-003', 'user-001', 'Not yet! Ive been meaning to go. Want to check it out together?', '2025-10-17 20:10:00', '2025-10-17 20:10:00');

-- Insert sample messages for conv-004 (Marcus and Alex - coffee and tech)
INSERT INTO messages (id, conversation_id, sender_id, content, sent_at, created_at) VALUES
('msg-011', 'conv-004', 'user-008', 'Fellow coffee addict here! Whats your go-to order?', '2025-10-17 11:00:00', '2025-10-17 11:00:00'),
('msg-012', 'conv-004', 'user-002', 'Pour over, single origin. You?', '2025-10-17 11:05:00', '2025-10-17 11:05:00'),
('msg-013', 'conv-004', 'user-008', 'Same! Have you tried the Ethiopian beans at Devoción?', '2025-10-18 10:30:00', '2025-10-18 10:30:00');

-- Insert sample messages for conv-005 (Sarah and suspected fake profile)
INSERT INTO messages (id, conversation_id, sender_id, content, sent_at, created_at) VALUES
('msg-014', 'conv-005', 'user-006', 'Hi beautiful!', '2025-10-17 16:00:00', '2025-10-17 16:00:00'),
('msg-015', 'conv-005', 'user-001', 'Hello! How are you?', '2025-10-17 16:05:00', '2025-10-17 16:05:00');
