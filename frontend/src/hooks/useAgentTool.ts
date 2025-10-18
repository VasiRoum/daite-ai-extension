/**
 * Custom hook for calling AI agent tools with state management.
 */

import { useState } from 'react';
import type {
  AIToolState,
  AIToolType,
  AuthenticityCheckRequest,
  AuthenticityCheckResponse,
  LocationSuggestionRequest,
  LocationSuggestionResponse,
  ConversationSuggestionRequest,
  ConversationSuggestionResponse,
} from '../types';
import { agentClient } from '../services/agentClient';

// Type mapping for tool parameters and responses
type ToolParamsMap = {
  authenticity: AuthenticityCheckRequest;
  location: LocationSuggestionRequest;
  conversation: ConversationSuggestionRequest;
};

type ToolResponseMap = {
  authenticity: AuthenticityCheckResponse;
  location: LocationSuggestionResponse;
  conversation: ConversationSuggestionResponse;
};

export function useAgentTool<T extends AIToolType>(toolType: T) {
  const [state, setState] = useState<AIToolState>({
    isLoading: false,
    error: null,
    data: null,
  });

  const execute = async (params: ToolParamsMap[T]): Promise<ToolResponseMap[T]> => {
    setState({ isLoading: true, error: null, data: null });

    try {
      let response: ToolResponseMap[T];

      switch (toolType) {
        case 'authenticity':
          response = (await agentClient.checkAuthenticity(
            params as AuthenticityCheckRequest
          )) as ToolResponseMap[T];
          break;
        case 'location':
          response = (await agentClient.suggestLocations(
            params as LocationSuggestionRequest
          )) as ToolResponseMap[T];
          break;
        case 'conversation':
          response = (await agentClient.suggestConversation(
            params as ConversationSuggestionRequest
          )) as ToolResponseMap[T];
          break;
        default:
          throw new Error(`Unknown tool type: ${toolType}`);
      }

      setState({ isLoading: false, error: null, data: response });
      return response;
    } catch (error: unknown) {
      const errorResponse = {
        error: error instanceof Error ? error.name : 'UNKNOWN_ERROR',
        message: error instanceof Error ? error.message : 'An unknown error occurred',
      };

      setState({ isLoading: false, error: errorResponse, data: null });
      throw error;
    }
  };

  const reset = () => {
    setState({ isLoading: false, error: null, data: null });
  };

  return {
    ...state,
    execute,
    reset,
  };
}
