# Frontend Unit Tests

This directory contains unit tests for React components and utilities.

## Structure

- Place component tests alongside their component files or in this directory
- Name test files with `.test.tsx` or `.test.ts` extension
- Follow the pattern: `ComponentName.test.tsx`

## Running Tests

```bash
# Run all unit tests
npm test

# Run in watch mode
npm run test:watch

# Generate coverage report
npm run test:coverage
```

## Testing Stack

- **Vitest**: Fast unit test framework (Vite-native)
- **@testing-library/react**: Component testing utilities
- **@testing-library/jest-dom**: Custom matchers (toBeInTheDocument, etc.)
- **@testing-library/user-event**: User interaction simulation
- **jsdom**: DOM environment for tests

## Writing Tests

```tsx
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, it, expect } from 'vitest'
import { MyComponent } from '@/components/MyComponent'

describe('MyComponent', () => {
  it('renders correctly', () => {
    render(<MyComponent />)
    expect(screen.getByText('Hello')).toBeInTheDocument()
  })

  it('handles user interaction', async () => {
    const user = userEvent.setup()
    render(<MyComponent />)

    await user.click(screen.getByRole('button'))
    expect(screen.getByText('Clicked')).toBeInTheDocument()
  })
})
```

## Best Practices

1. Test user behavior, not implementation details
2. Use accessible queries (getByRole, getByLabelText) over getByTestId
3. Use userEvent for realistic user interactions
4. Keep tests focused and independent
5. Mock external dependencies (API calls, etc.)
