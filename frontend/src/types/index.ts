/**
 * Type definitions for D-AI-TE frontend.
 * Generated from OpenAPI contracts.
 */

// Authenticity Types
export interface AuthenticityCheckRequest {
  profile_id: string;
  conversation_id: string;
  requested_by_user_id?: string;
}

export interface AuthenticityCheckResponse {
  request_id: string;
  confidence_score: number;
  tier_classification: 'insufficient_data' | 'some_concerns' | 'high_confidence_concerns';
  assessment: AuthenticityAssessment;
  processing_time_ms: number;
  created_at: string;
}

export interface AuthenticityAssessment {
  confidence_score: number;
  tier_classification: 'insufficient_data' | 'some_concerns' | 'high_confidence_concerns';
  conversation_patterns: ConversationPatternsResult;
  profile_consistency: ProfileConsistencyResult;
  red_flags: RedFlag[];
  explanation: string;
  recommendation: string;
  evidence_summary: string;
}

export interface ConversationPatternsResult {
  automated_responses_detected: boolean;
  message_count: number;
  flags: string[];
}

export interface ProfileConsistencyResult {
  consistency_score: number;
  inconsistencies_found: string[];
}

export interface RedFlag {
  type: string;
  severity: string;
  evidence: string;
}

// Location Types
export interface LocationSuggestionRequest {
  conversation_id: string;
  user_lat: number;
  user_lon: number;
  radius_meters?: number;
  requested_by_user_id?: string;
}

export interface LocationSuggestionResponse {
  request_id: string;
  suggestions: ActivitySuggestion[];
  processing_time_ms: number;
  created_at: string;
}

export interface ActivitySuggestion {
  place_id: string;
  name: string;
  address: string;
  distance_meters: number;
  price_level?: number;
  rating?: number;
  is_open_now: boolean;
  relevance_score: number;
  relevance_explanation: string;
  photo_url?: string;
}

// Conversation Types
export interface ConversationSuggestionRequest {
  conversation_id: string;
  requested_by_user_id?: string;
  max_suggestions?: number;
}

export interface ConversationSuggestionResponse {
  request_id: string;
  prompts: ConversationPrompt[];
  conversation_stage: 'initial' | 'mid' | 'stalled' | 'transition';
  processing_time_ms: number;
  created_at: string;
}

export interface ConversationPrompt {
  prompt_text: string;
  relevance_score: number;
  prompt_type: 'question' | 'observation' | 'transition' | 'icebreaker';
  context_explanation?: string;
  suggested_for_stage: 'initial' | 'mid' | 'stalled' | 'transition';
}

export type ConversationPromptResult = ConversationPrompt;

// Error Types
export interface ErrorResponse {
  error: string;
  message: string;
  retry_after?: number;
}

export interface RateLimitResponse {
  error: string;
  message: string;
  rate_limit: {
    limit: number;
    remaining: number;
    reset_at: string;
  };
}

export interface PermissionDeniedResponse {
  error: string;
  message: string;
  permission_required: string;
  prompt_user: boolean;
}

export interface HarmfulContentResponse {
  error: string;
  message: string;
  action_required: 'report' | 'end_conversation' | 'review';
  content_flags: string[];
}

// Message Types
export interface SendMessageRequest {
  conversation_id: string;
  sender_id: string;
  content: string;
}

export interface MessageResponse {
  id: string;
  conversation_id: string;
  sender_id: string;
  content: string;
  sent_at: string;
}

export interface SendMessageResponse {
  user_message: MessageResponse;
  ai_response: MessageResponse | null;
}

// Conversations Management Types
export interface ConversationMetadata {
  id: string;
  user1_id: string;
  user1_username: string | null;
  user1_profile_id: string | null;
  user2_id: string;
  user2_username: string | null;
  user2_profile_id: string | null;
  started_at: string;
  last_message_at: string | null;
  is_active: boolean;
  message_count: number;
}

export interface ListConversationsResponse {
  conversations: ConversationMetadata[];
  total_count: number;
}

export interface CreateConversationRequest {
  user1_username: string;
  user2_username: string;
  user1_bio?: string;
  user2_bio?: string;
}

export interface CreateConversationResponse {
  conversation_id: string;
  user1_id: string;
  user2_id: string;
  created_at: string;
}

// UI State Types
export type AIToolType = 'authenticity' | 'location' | 'conversation';

export interface AIToolState {
  isLoading: boolean;
  error: ErrorResponse | RateLimitResponse | PermissionDeniedResponse | HarmfulContentResponse | null;
  data: AuthenticityCheckResponse | LocationSuggestionResponse | ConversationSuggestionResponse | null;
}
