/**
 * E2E tests for authenticity check UI flow using Playwright.
 *
 * Tests the complete user journey from clicking the AI prompt button
 * through viewing authenticity assessment results.
 */

import { test, expect, Page } from '@playwright/test';

// Mock API responses
const MOCK_PROFILE_ID = 'profile-002';
const MOCK_CONVERSATION_ID = 'conv-001';

const MOCK_AUTHENTICITY_RESPONSE_SUCCESS = {
  request_id: 'req-test-001',
  assessment: {
    confidence_score: 45.5,
    tier_classification: 'insufficient_data',
    indicators: {
      photo_analysis: {
        matches_found: 0,
        stock_photo_detected: false,
        pimeyes_confidence: 12.5,
      },
      conversation_patterns: {
        automated_responses_detected: false,
        message_count: 4,
        flags: [],
      },
      profile_consistency: {
        consistency_score: 85.0,
        inconsistencies_found: [],
      },
    },
    explanation: 'Insufficient conversation history to perform full assessment. Continue chatting to gather more data.',
  },
  processing_time_ms: 2500,
  created_at: new Date().toISOString(),
};

const MOCK_AUTHENTICITY_RESPONSE_CONCERNS = {
  request_id: 'req-test-002',
  assessment: {
    confidence_score: 87.5,
    tier_classification: 'high_confidence_concerns',
    indicators: {
      photo_analysis: {
        matches_found: 10,
        stock_photo_detected: true,
        pimeyes_confidence: 85.0,
      },
      conversation_patterns: {
        automated_responses_detected: true,
        message_count: 6,
        flags: ['high_generic_response_rate', 'repetitive_messages'],
      },
      profile_consistency: {
        consistency_score: 35.0,
        inconsistencies_found: ['minimal_bio', 'bio_message_mismatch'],
      },
    },
    explanation: 'Some concerns detected: profile photo appears to be a stock image; photo found on 10 other websites; responses may be automated or scripted. Exercise caution and trust your instincts.',
  },
  processing_time_ms: 3200,
  created_at: new Date().toISOString(),
};

const MOCK_RATE_LIMIT_RESPONSE = {
  detail: {
    error: 'RATE_LIMIT_EXCEEDED',
    message: 'You have exceeded the limit of 10 authenticity checks per hour',
    rate_limit: {
      limit: 10,
      remaining: 0,
      reset_at: new Date(Date.now() + 3600000).toISOString(),
    },
  },
};

test.describe('Authenticity Check UI Flow', () => {
  test.beforeEach(async ({ page }) => {
    // Navigate to chat interface
    await page.goto('http://localhost:42069');

    // Wait for chat interface to load
    await expect(page.locator('[data-testid="chat-interface"]')).toBeVisible();
  });

  test('should show AI prompt button in chat interface', async ({ page }) => {
    // Verify AI prompt button exists
    const aiButton = page.locator('[data-testid="ai-prompt-button"]');
    await expect(aiButton).toBeVisible();
  });

  test('should open tool selection modal when AI button clicked', async ({ page }) => {
    // Click AI prompt button
    await page.click('[data-testid="ai-prompt-button"]');

    // Verify tool selection modal appears
    await expect(page.locator('[data-testid="tool-selection-modal"]')).toBeVisible();

    // Verify all three tool options are present
    await expect(page.locator('text=Tick')).toBeVisible();
    await expect(page.locator('text=Location')).toBeVisible();
    await expect(page.locator('text=Chat')).toBeVisible();
  });

  test('should show loading state during authenticity check', async ({ page }) => {
    // Mock slow API response (3 seconds)
    await page.route('**/api/v1/tools/authenticity/check', async (route) => {
      await new Promise((resolve) => setTimeout(resolve, 3000));
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(MOCK_AUTHENTICITY_RESPONSE_SUCCESS),
      });
    });

    // Click AI button and select Tick
    await page.click('[data-testid="ai-prompt-button"]');
    await page.click('text=Tick');

    // Verify loading state appears
    await expect(page.locator('text=/Analyzing/i')).toBeVisible();

    // Verify loading spinner or animation is present
    const loadingIndicator = page.locator('[data-testid="loading-spinner"]');
    await expect(loadingIndicator).toBeVisible();
  });

  test('should display successful authenticity results', async ({ page }) => {
    // Mock successful API response
    await page.route('**/api/v1/tools/authenticity/check', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(MOCK_AUTHENTICITY_RESPONSE_SUCCESS),
      });
    });

    // Click AI button and select Tick
    await page.click('[data-testid="ai-prompt-button"]');
    await page.click('text=Tick');

    // Wait for results to appear
    await expect(page.locator('[data-testid="authenticity-results"]')).toBeVisible();

    // Verify confidence score is displayed
    await expect(page.locator('text=/45.5/i')).toBeVisible();

    // Verify tier classification is displayed
    await expect(page.locator('text=/insufficient data/i')).toBeVisible();

    // Verify explanation is shown
    await expect(page.locator('text=/Insufficient conversation history/i')).toBeVisible();

    // Verify photo analysis section
    await expect(page.locator('text=/Photo/i')).toBeVisible();
    await expect(page.locator('text=/0.*matches/i')).toBeVisible();

    // Verify conversation patterns section
    await expect(page.locator('text=/Conversation/i')).toBeVisible();
    await expect(page.locator('text=/4.*messages/i')).toBeVisible();

    // Verify profile consistency section
    await expect(page.locator('text=/Consistency/i')).toBeVisible();
    await expect(page.locator('text=/85/i')).toBeVisible();
  });

  test('should display high concern results with warnings', async ({ page }) => {
    // Mock API response with high concerns
    await page.route('**/api/v1/tools/authenticity/check', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(MOCK_AUTHENTICITY_RESPONSE_CONCERNS),
      });
    });

    // Click AI button and select Tick
    await page.click('[data-testid="ai-prompt-button"]');
    await page.click('text=Tick');

    // Wait for results
    await expect(page.locator('[data-testid="authenticity-results"]')).toBeVisible();

    // Verify high concern tier is visually distinct (red/warning color)
    const tierBadge = page.locator('[data-testid="tier-badge"]');
    await expect(tierBadge).toHaveCSS('background-color', /.*(rgb\(220, 53, 69\)|#dc3545).*/); // Bootstrap danger color

    // Verify confidence score shows high concern
    await expect(page.locator('text=/87.5/i')).toBeVisible();

    // Verify specific red flags are highlighted
    await expect(page.locator('text=/stock image/i')).toBeVisible();
    await expect(page.locator('text=/10.*websites/i')).toBeVisible();
    await expect(page.locator('text=/automated/i')).toBeVisible();

    // Verify warning message in explanation
    await expect(page.locator('text=/Exercise caution/i')).toBeVisible();
  });

  test('should handle rate limit error gracefully', async ({ page }) => {
    // Mock rate limit response
    await page.route('**/api/v1/tools/authenticity/check', async (route) => {
      await route.fulfill({
        status: 429,
        contentType: 'application/json',
        body: JSON.stringify(MOCK_RATE_LIMIT_RESPONSE),
      });
    });

    // Click AI button and select Tick
    await page.click('[data-testid="ai-prompt-button"]');
    await page.click('text=Tick');

    // Verify rate limit error message appears
    await expect(page.locator('text=/exceeded the limit/i')).toBeVisible();
    await expect(page.locator('text=/10.*checks per hour/i')).toBeVisible();

    // Verify retry time is shown
    await expect(page.locator('[data-testid="rate-limit-reset-time"]')).toBeVisible();

    // Verify close/dismiss button
    const closeButton = page.locator('[data-testid="error-close-button"]');
    await expect(closeButton).toBeVisible();
  });

  test('should handle network error with retry option', async ({ page }) => {
    // Mock network error
    await page.route('**/api/v1/tools/authenticity/check', async (route) => {
      await route.abort('failed');
    });

    // Click AI button and select Tick
    await page.click('[data-testid="ai-prompt-button"]');
    await page.click('text=Tick');

    // Verify network error message appears
    await expect(page.locator('text=/network error|failed to connect/i')).toBeVisible();

    // Verify retry button is present
    const retryButton = page.locator('[data-testid="retry-button"]');
    await expect(retryButton).toBeVisible();
  });

  test('should allow closing results modal', async ({ page }) => {
    // Mock successful API response
    await page.route('**/api/v1/tools/authenticity/check', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(MOCK_AUTHENTICITY_RESPONSE_SUCCESS),
      });
    });

    // Perform authenticity check
    await page.click('[data-testid="ai-prompt-button"]');
    await page.click('text=Tick');

    // Wait for results
    await expect(page.locator('[data-testid="authenticity-results"]')).toBeVisible();

    // Click close button
    await page.click('[data-testid="close-results-button"]');

    // Verify results modal is closed
    await expect(page.locator('[data-testid="authenticity-results"]')).not.toBeVisible();
  });

  test('should complete full user journey within 5 seconds', async ({ page }) => {
    // Mock API response
    await page.route('**/api/v1/tools/authenticity/check', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(MOCK_AUTHENTICITY_RESPONSE_SUCCESS),
      });
    });

    const startTime = Date.now();

    // Perform complete flow
    await page.click('[data-testid="ai-prompt-button"]');
    await page.click('text=Tick');
    await expect(page.locator('[data-testid="authenticity-results"]')).toBeVisible();

    const endTime = Date.now();
    const elapsedTime = endTime - startTime;

    // Verify total time is under 5 seconds (5000ms)
    expect(elapsedTime).toBeLessThan(5000);
  });

  test('should maintain chat context while showing results', async ({ page }) => {
    // Mock API response
    await page.route('**/api/v1/tools/authenticity/check', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(MOCK_AUTHENTICITY_RESPONSE_SUCCESS),
      });
    });

    // Verify chat messages are still visible in background
    await page.click('[data-testid="ai-prompt-button"]');
    await page.click('text=Tick');
    await expect(page.locator('[data-testid="authenticity-results"]')).toBeVisible();

    // Chat interface should still be visible (modal overlay)
    await expect(page.locator('[data-testid="chat-interface"]')).toBeVisible();
  });
});
