/**
 * Agent API client for D-AI-TE frontend.
 * Handles communication with the Claude Agent SDK backend.
 */

import type {
  AuthenticityCheckRequest,
  AuthenticityCheckResponse,
  ConversationSuggestionRequest,
  ConversationSuggestionResponse,
  LocationSuggestionRequest,
  LocationSuggestionResponse,
  SendMessageRequest,
  SendMessageResponse,
  MessageResponse,
  ListConversationsResponse,
  CreateConversationRequest,
  CreateConversationResponse,
} from '../types';

const API_BASE_URL = import.meta.env.VITE_AGENT_API_URL || 'http://localhost:8000/api/v1';

class AgentClient {
  private baseURL: string;

  constructor(baseURL: string = API_BASE_URL) {
    this.baseURL = baseURL;
  }

  /**
   * Request authenticity verification (Tick tool)
   */
  async checkAuthenticity(
    request: AuthenticityCheckRequest
  ): Promise<AuthenticityCheckResponse> {
    const response = await fetch(`${this.baseURL}/tools/authenticity/check`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(request),
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.message || 'Authenticity check failed');
    }

    return response.json();
  }

  /**
   * Request location suggestions (Location tool)
   */
  async suggestLocations(
    request: LocationSuggestionRequest
  ): Promise<LocationSuggestionResponse> {
    const response = await fetch(`${this.baseURL}/tools/location/suggest`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(request),
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.message || 'Location suggestions failed');
    }

    return response.json();
  }

  /**
   * Request conversation guidance (Chat tool)
   */
  async suggestConversation(
    request: ConversationSuggestionRequest
  ): Promise<ConversationSuggestionResponse> {
    const response = await fetch(`${this.baseURL}/tools/conversation/suggest`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(request),
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.message || 'Conversation suggestions failed');
    }

    return response.json();
  }

  /**
   * Send a message and get GPT-5 response
   */
  async sendMessage(request: SendMessageRequest): Promise<SendMessageResponse> {
    const response = await fetch(`${this.baseURL}/messages/send`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(request),
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.message || 'Failed to send message');
    }

    return response.json();
  }

  /**
   * Get messages for a conversation
   */
  async getMessages(conversationId: string): Promise<MessageResponse[]> {
    const response = await fetch(`${this.baseURL}/messages/${conversationId}`);

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.message || 'Failed to fetch messages');
    }

    return response.json();
  }

  /**
   * Chat with D-AI-TE agent
   *
   * The agent will automatically use the appropriate tools based on context.
   */
  async chatWithAgent(
    conversationId: string,
    userMessage: string,
    userId?: string,
    availableTools?: string[]
  ): Promise<{
    request_id: string;
    agent_message: string;
    tools_used: string[];
    processing_time_ms: number;
    created_at: string;
  }> {
    const response = await fetch(`${this.baseURL}/agent/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        conversation_id: conversationId,
        user_message: userMessage,
        user_id: userId,
        available_tools: availableTools,
      }),
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.message || 'Agent chat failed');
    }

    return response.json();
  }

  /**
   * Health check
   */
  async healthCheck(): Promise<{ status: string; version: string }> {
    const response = await fetch(`${this.baseURL.replace('/api/v1', '')}/health`);

    if (!response.ok) {
      throw new Error('Health check failed');
    }

    return response.json();
  }

  /**
   * List all conversations
   */
  async listConversations(): Promise<ListConversationsResponse> {
    const response = await fetch(`${this.baseURL}/conversations`);

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.message || 'Failed to list conversations');
    }

    return response.json();
  }

  /**
   * Create a new conversation
   */
  async createConversation(request: CreateConversationRequest): Promise<CreateConversationResponse> {
    const response = await fetch(`${this.baseURL}/conversations`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(request),
    });

    if (!response.ok) {
      const error = await response.json();
      throw new Error(error.message || 'Failed to create conversation');
    }

    return response.json();
  }
}

// Export singleton instance
export const agentClient = new AgentClient();
