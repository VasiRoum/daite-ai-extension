import { render, screen, act } from '@testing-library/react'
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import LoadingPopover from '@/components/LoadingPopover'

describe('LoadingPopover', () => {
  beforeEach(() => {
    vi.useFakeTimers()
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  describe('Rendering', () => {
    it('renders loading popover for authenticity agent', () => {
      render(<LoadingPopover agentType="authenticity" />)

      // Check for status role (accessibility)
      const status = screen.getByRole('status')
      expect(status).toBeInTheDocument()

      // Check for spinner emoji
      expect(screen.getByText('⏳')).toBeInTheDocument()

      // Should display first authenticity message
      expect(screen.getByText(/detective hat/i)).toBeInTheDocument()
    })

    it('renders loading popover for location agent', () => {
      render(<LoadingPopover agentType="location" />)

      // Should display first location message
      expect(screen.getByText(/magic map/i)).toBeInTheDocument()
    })

    it('renders loading popover for conversation agent', () => {
      render(<LoadingPopover agentType="conversation" />)

      // Should display first conversation message
      expect(screen.getByText(/Cyrano/i)).toBeInTheDocument()
    })
  })

  describe('Accessibility', () => {
    it('has proper ARIA attributes', () => {
      render(<LoadingPopover agentType="authenticity" />)

      const status = screen.getByRole('status')
      expect(status).toHaveAttribute('aria-live', 'polite')
    })

    it('has backdrop marked as aria-hidden', () => {
      const { container } = render(<LoadingPopover agentType="authenticity" />)

      // Find backdrop by its style characteristics
      const backdrop = container.querySelector('[aria-hidden="true"]')
      expect(backdrop).toBeInTheDocument()
    })
  })

  describe('Message Rotation', () => {
    it('rotates to next message after 5 seconds', () => {
      render(<LoadingPopover agentType="authenticity" />)

      // Initial message
      expect(screen.getByText(/detective hat/i)).toBeInTheDocument()

      // Fast-forward 5 seconds
      act(() => {
        vi.advanceTimersByTime(5000)
      })

      // Should show second message
      expect(screen.getByText(/Analyzing pixels/i)).toBeInTheDocument()
      expect(screen.queryByText(/detective hat/i)).not.toBeInTheDocument()
    })

    it('cycles back to first message after showing all messages', () => {
      render(<LoadingPopover agentType="authenticity" />)

      const messagesCount = 10 // There are 10 authenticity messages

      // Fast-forward through all messages
      act(() => {
        vi.advanceTimersByTime(5000 * messagesCount)
      })

      // Should cycle back to first message
      expect(screen.getByText(/detective hat/i)).toBeInTheDocument()
    })
  })

  describe('Progress Bar', () => {
    it('displays progress bar', () => {
      const { container } = render(<LoadingPopover agentType="authenticity" />)

      // Check that progress bar structure exists
      // The progress bar is a div with specific height of 4px
      const progressBar = container.querySelector('[style*="height: 4px"]')
      expect(progressBar).toBeInTheDocument()
    })
  })

  describe('Component Cleanup', () => {
    it('clears interval on unmount', () => {
      const { unmount } = render(<LoadingPopover agentType="authenticity" />)

      // Spy on clearInterval
      const clearIntervalSpy = vi.spyOn(global, 'clearInterval')

      unmount()

      expect(clearIntervalSpy).toHaveBeenCalled()
    })
  })
})
