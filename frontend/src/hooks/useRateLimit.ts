/**
 * Custom hook for tracking rate limits.
 */

import { useState, useCallback } from 'react';
import type { RateLimitResponse } from '../types';

interface RateLimitState {
  remaining: number;
  limit: number;
  resetAt: string | null;
  isLimited: boolean;
}

const RATE_LIMIT_PER_HOUR = 10;

export function useRateLimit() {
  const [rateLimitState, setRateLimitState] = useState<RateLimitState>({
    remaining: RATE_LIMIT_PER_HOUR,
    limit: RATE_LIMIT_PER_HOUR,
    resetAt: null,
    isLimited: false,
  });

  const updateFromResponse = useCallback((response: RateLimitResponse) => {
    setRateLimitState({
      remaining: response.rate_limit.remaining,
      limit: response.rate_limit.limit,
      resetAt: response.rate_limit.reset_at,
      isLimited: response.rate_limit.remaining === 0,
    });
  }, []);

  const decrementRemaining = useCallback(() => {
    setRateLimitState((prev) => ({
      ...prev,
      remaining: Math.max(0, prev.remaining - 1),
      isLimited: prev.remaining - 1 === 0,
    }));
  }, []);

  const reset = useCallback(() => {
    setRateLimitState({
      remaining: RATE_LIMIT_PER_HOUR,
      limit: RATE_LIMIT_PER_HOUR,
      resetAt: null,
      isLimited: false,
    });
  }, []);

  return {
    ...rateLimitState,
    updateFromResponse,
    decrementRemaining,
    reset,
  };
}
