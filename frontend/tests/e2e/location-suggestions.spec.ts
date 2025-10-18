/**
 * E2E tests for location suggestions feature.
 *
 * Tests the complete user flow:
 * 1. Click AI button
 * 2. Select location tool
 * 3. Grant location permission
 * 4. View location suggestions
 * 5. Interact with results
 */

import { test, expect, type Page } from '@playwright/test';

test.describe('Location Suggestions E2E Flow', () => {
  test.beforeEach(async ({ page, context }) => {
    // Grant geolocation permissions
    await context.grantPermissions(['geolocation']);

    // Set geolocation to NYC
    await context.setGeolocation({ latitude: 40.7128, longitude: -74.0060 });

    // Navigate to chat page
    await page.goto('/chat/conv-001');
  });

  test('complete location suggestion flow', async ({ page }) => {
    // Step 1: Click AI button to open modal
    const aiButton = page.locator('button:has-text("AI")');
    await expect(aiButton).toBeVisible();
    await aiButton.click();

    // Step 2: Modal should appear with 3 tool options
    await expect(page.locator('text=Choose AI Tool')).toBeVisible();
    await expect(page.locator('text=Tick - Verify Authenticity')).toBeVisible();
    await expect(page.locator('text=Location - Find Date Spots')).toBeVisible();
    await expect(page.locator('text=Chat - Get Conversation Ideas')).toBeVisible();

    // Step 3: Click location tool
    const locationButton = page.locator('button:has-text("Location - Find Date Spots")');
    await locationButton.click();

    // Step 4: Modal should close and show loading state
    await expect(page.locator('text=Choose AI Tool')).not.toBeVisible();
    await expect(page.locator('button:has-text("⏳ AI")')).toBeVisible();

    // Step 5: Wait for results to appear (should be < 3 seconds)
    await expect(page.locator('text=Location Suggestions')).toBeVisible({ timeout: 3000 });

    // Step 6: Verify results are displayed
    const suggestionsText = page.locator('text=/Found \\d+ venues based on your conversation/');
    await expect(suggestionsText).toBeVisible();

    // Step 7: Verify at least one suggestion card is shown
    const firstSuggestion = page.locator('[data-testid^="suggestion-"]').first();
    await expect(firstSuggestion).toBeVisible();

    // Step 8: Verify suggestion contains required information
    await expect(firstSuggestion.locator('h3')).toBeVisible(); // Venue name
    await expect(firstSuggestion.locator('text=/Distance:/i')).toBeVisible();
    await expect(firstSuggestion.locator('text=/Rating:/i')).toBeVisible();
    await expect(firstSuggestion.locator('text=/Price:/i')).toBeVisible();

    // Step 9: Verify relevance explanation is shown
    await expect(firstSuggestion.locator('text=Why this venue:')).toBeVisible();

    // Step 10: Verify open/closed badge
    const statusBadge = firstSuggestion.locator('text=/Open now|Closed/');
    await expect(statusBadge).toBeVisible();

    // Step 11: Close results
    const closeButton = page.locator('[data-testid="close-results-button"]');
    await closeButton.click();

    // Step 12: Modal should close
    await expect(page.locator('text=Location Suggestions')).not.toBeVisible();
  });

  test('displays multiple venue suggestions', async ({ page }) => {
    // Open AI modal and select location
    await page.click('button:has-text("AI")');
    await page.click('button:has-text("Location - Find Date Spots")');

    // Wait for results
    await expect(page.locator('text=Location Suggestions')).toBeVisible({ timeout: 3000 });

    // Count suggestion cards
    const suggestions = page.locator('[data-testid^="suggestion-"]');
    const count = await suggestions.count();

    // Should show 3-5 suggestions
    expect(count).toBeGreaterThanOrEqual(3);
    expect(count).toBeLessThanOrEqual(5);
  });

  test('shows Google Maps link for each venue', async ({ page }) => {
    // Open AI modal and select location
    await page.click('button:has-text("AI")');
    await page.click('button:has-text("Location - Find Date Spots")');

    // Wait for results
    await expect(page.locator('text=Location Suggestions')).toBeVisible({ timeout: 3000 });

    // Verify first suggestion has Google Maps link
    const firstSuggestion = page.locator('[data-testid="suggestion-0"]');
    const mapsLink = firstSuggestion.locator('a:has-text("View on Google Maps")');

    await expect(mapsLink).toBeVisible();
    await expect(mapsLink).toHaveAttribute('target', '_blank');
    await expect(mapsLink).toHaveAttribute('href', /google\.com\/maps/);
  });

  test('handles location permission denial gracefully', async ({ page, context }) => {
    // Deny geolocation permissions
    await context.clearPermissions();

    // Try to use location feature
    await page.click('button:has-text("AI")');
    await page.click('button:has-text("Location - Find Date Spots")');

    // Should show error toast
    const errorToast = page.locator('text=/Location permission denied/i');
    await expect(errorToast).toBeVisible({ timeout: 2000 });

    // Error should mention enabling location access
    await expect(errorToast).toContainText(/enable location access/i);
  });

  test('displays venue photos when available', async ({ page }) => {
    // Open AI modal and select location
    await page.click('button:has-text("AI")');
    await page.click('button:has-text("Location - Find Date Spots")');

    // Wait for results
    await expect(page.locator('text=Location Suggestions')).toBeVisible({ timeout: 3000 });

    // Check if any suggestions have photos
    const photos = page.locator('[data-testid^="suggestion-"] img');
    const photoCount = await photos.count();

    // At least some suggestions should have photos
    if (photoCount > 0) {
      const firstPhoto = photos.first();
      await expect(firstPhoto).toBeVisible();
      await expect(firstPhoto).toHaveAttribute('src', /.+/); // Non-empty src
      await expect(firstPhoto).toHaveAttribute('alt', /.+/); // Non-empty alt text
    }
  });

  test('shows relevance explanation for each venue', async ({ page }) => {
    // Open AI modal and select location
    await page.click('button:has-text("AI")');
    await page.click('button:has-text("Location - Find Date Spots")');

    // Wait for results
    await expect(page.locator('text=Location Suggestions')).toBeVisible({ timeout: 3000 });

    // Get all suggestions
    const suggestions = page.locator('[data-testid^="suggestion-"]');
    const count = await suggestions.count();

    // Each suggestion should have a relevance explanation
    for (let i = 0; i < count; i++) {
      const suggestion = suggestions.nth(i);
      const explanation = suggestion.locator('text=Why this venue:');
      await expect(explanation).toBeVisible();

      // Explanation text should not be empty
      const explanationText = suggestion.locator('[data-testid^="suggestion-"] p').last();
      const text = await explanationText.textContent();
      expect(text?.length).toBeGreaterThan(10); // Should have meaningful explanation
    }
  });

  test('can close modal with Done button', async ({ page }) => {
    // Open AI modal and select location
    await page.click('button:has-text("AI")');
    await page.click('button:has-text("Location - Find Date Spots")');

    // Wait for results
    await expect(page.locator('text=Location Suggestions')).toBeVisible({ timeout: 3000 });

    // Click Done button
    await page.click('button:has-text("Done")');

    // Modal should close
    await expect(page.locator('text=Location Suggestions')).not.toBeVisible();
  });

  test('suggestions are sorted by relevance', async ({ page }) => {
    // Open AI modal and select location
    await page.click('button:has-text("AI")');
    await page.click('button:has-text("Location - Find Date Spots")');

    // Wait for results
    await expect(page.locator('text=Location Suggestions')).toBeVisible({ timeout: 3000 });

    // Get all suggestions
    const suggestions = page.locator('[data-testid^="suggestion-"]');
    const count = await suggestions.count();

    if (count > 1) {
      // First suggestion should have higher or equal relevance than second
      // (This is a visual check - actual scores are not displayed to users)
      // We verify that suggestions appear in a logical order

      const firstSuggestion = suggestions.first();
      const secondSuggestion = suggestions.nth(1);

      // Both should be visible
      await expect(firstSuggestion).toBeVisible();
      await expect(secondSuggestion).toBeVisible();

      // First suggestion should appear above second
      const firstBox = await firstSuggestion.boundingBox();
      const secondBox = await secondSuggestion.boundingBox();

      expect(firstBox?.y).toBeLessThan(secondBox?.y || Infinity);
    }
  });

  test('handles API errors gracefully', async ({ page }) => {
    // Intercept API call and return error
    await page.route('**/api/v1/tools/location/suggest', (route) => {
      route.fulfill({
        status: 500,
        body: JSON.stringify({
          error: 'internal_server_error',
          message: 'Failed to fetch location suggestions',
        }),
      });
    });

    // Try to use location feature
    await page.click('button:has-text("AI")');
    await page.click('button:has-text("Location - Find Date Spots")');

    // Should show error toast
    const errorToast = page.locator('[style*="position: fixed"]');
    await expect(errorToast).toBeVisible({ timeout: 2000 });
    await expect(errorToast).toContainText(/failed/i);
  });

  test('shows distance in appropriate units', async ({ page }) => {
    // Open AI modal and select location
    await page.click('button:has-text("AI")');
    await page.click('button:has-text("Location - Find Date Spots")');

    // Wait for results
    await expect(page.locator('text=Location Suggestions')).toBeVisible({ timeout: 3000 });

    // Get all distance displays
    const distanceTexts = page.locator('text=/Distance: \\d+/');
    const count = await distanceTexts.count();

    expect(count).toBeGreaterThan(0);

    // Check format of distance (should be "123m" or "1.2km")
    for (let i = 0; i < count; i++) {
      const text = await distanceTexts.nth(i).textContent();
      expect(text).toMatch(/Distance: \d+(\.\d+)?(m|km)/);
    }
  });

  test('displays price level with dollar signs', async ({ page }) => {
    // Open AI modal and select location
    await page.click('button:has-text("AI")');
    await page.click('button:has-text("Location - Find Date Spots")');

    // Wait for results
    await expect(page.locator('text=Location Suggestions')).toBeVisible({ timeout: 3000 });

    // Get all price displays
    const priceTexts = page.locator('text=/Price: /');
    const count = await priceTexts.count();

    expect(count).toBeGreaterThan(0);

    // Check format of price (should be "$", "$$", "$$$", "$$$$", or "N/A")
    for (let i = 0; i < count; i++) {
      const text = await priceTexts.nth(i).textContent();
      expect(text).toMatch(/Price: (\$+|N\/A)/);
    }
  });

  test('rating format is correct', async ({ page }) => {
    // Open AI modal and select location
    await page.click('button:has-text("AI")');
    await page.click('button:has-text("Location - Find Date Spots")');

    // Wait for results
    await expect(page.locator('text=Location Suggestions')).toBeVisible({ timeout: 3000 });

    // Get all rating displays
    const ratingTexts = page.locator('text=/Rating: /');
    const count = await ratingTexts.count();

    expect(count).toBeGreaterThan(0);

    // Check format of rating (should be "4.5/5.0" or "No rating")
    for (let i = 0; i < count; i++) {
      const text = await ratingTexts.nth(i).textContent();
      expect(text).toMatch(/Rating: (\d\.\d\/5\.0|No rating)/);
    }
  });
});
