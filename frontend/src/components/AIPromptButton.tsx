/**
 * AI Prompt Button component - triggers AI tool selection modal.
 */

import { useState } from 'react';
import { useAgentTool } from '../hooks/useAgentTool';
import { useFocusTrap } from '../hooks/useFocusTrap';
import AuthenticityResults from './AuthenticityResults';
import ConversationPrompts from './ConversationPrompts';
import LocationSuggestions from './LocationSuggestions';
import LoadingPopover from './LoadingPopover';
import { requestUserLocation, LocationPermissionDeniedError } from '../services/location';
import type {
  AuthenticityCheckResponse,
  ConversationSuggestionResponse,
  LocationSuggestionResponse,
} from '../types';

interface AIPromptButtonProps {
  conversationId: string;
  profileId: string;
}

export default function AIPromptButton({ conversationId, profileId }: AIPromptButtonProps) {
  const [showModal, setShowModal] = useState(false);
  const [showAuthResults, setShowAuthResults] = useState(false);
  const [showLocationResults, setShowLocationResults] = useState(false);
  const [showConversationResults, setShowConversationResults] = useState(false);
  const [locationError, setLocationError] = useState<string | null>(null);
  const [loadingAgent, setLoadingAgent] = useState<'authenticity' | 'location' | 'conversation' | null>(null);

  const authenticityTool = useAgentTool('authenticity');
  const locationTool = useAgentTool('location');
  const conversationTool = useAgentTool('conversation');

  // Focus trap for modal accessibility (don't steal focus from input)
  const modalRef = useFocusTrap({
    onEscape: () => setShowModal(false),
    restoreFocus: true,
    shouldAutoFocus: false,
  });

  const handleToolSelect = async (tool: 'authenticity' | 'location' | 'conversation') => {
    setShowModal(false);
    setLocationError(null);
    setLoadingAgent(tool);

    if (tool === 'authenticity') {
      try {
        // TODO (T104): Replace hardcoded user ID with authenticated user context
        await authenticityTool.execute({
          profile_id: profileId,
          conversation_id: conversationId,
          requested_by_user_id: 'user-001', // FIXME: Hardcoded test data
        });
        setShowAuthResults(true);
      } catch (error) {
        console.error('Authenticity check failed:', error);
      } finally {
        setLoadingAgent(null);
      }
    } else if (tool === 'location') {
      try {
        // Request user location (just-in-time permission request)
        const coords = await requestUserLocation();

        // Call location suggestion API
        // TODO (T104): Replace hardcoded user ID with authenticated user context
        await locationTool.execute({
          conversation_id: conversationId,
          user_lat: coords.latitude,
          user_lon: coords.longitude,
          radius_meters: 5000,
          requested_by_user_id: 'user-001', // FIXME: Hardcoded test data
        });

        setShowLocationResults(true);
      } catch (error) {
        if (error instanceof LocationPermissionDeniedError) {
          setLocationError(
            'Location permission denied. Please enable location access in your browser settings to use this feature.'
          );
        } else {
          console.error('Location suggestions failed:', error);
          setLocationError('Failed to get location suggestions. Please try again.');
        }
      } finally {
        setLoadingAgent(null);
      }
    } else if (tool === 'conversation') {
      try {
        // TODO (T104): Replace hardcoded user ID with authenticated user context
        await conversationTool.execute({
          conversation_id: conversationId,
          requested_by_user_id: 'user-001', // FIXME: Hardcoded test data
          max_suggestions: 5,
        });
        setShowConversationResults(true);
      } catch (error) {
        console.error('Conversation suggestions failed:', error);
      } finally {
        setLoadingAgent(null);
      }
    }
  };

  return (
    <>
      <button
        onClick={() => setShowModal(true)}
        style={styles.aiButton}
        title="AI Assistant"
        aria-label="Open AI Assistant tools"
        aria-haspopup="dialog"
        aria-expanded={showModal}
        disabled={authenticityTool.isLoading || locationTool.isLoading || conversationTool.isLoading}
      >
        <span aria-hidden="true">✨</span> AI
      </button>

      {showModal && (
        <div
          style={styles.modalOverlay}
          onClick={() => setShowModal(false)}
          role="dialog"
          aria-modal="true"
          aria-labelledby="ai-tools-modal-title"
        >
          <div
            ref={modalRef}
            style={styles.modalContent}
            onClick={(e) => e.stopPropagation()}
            tabIndex={-1}
          >
            <h3 id="ai-tools-modal-title" style={styles.modalTitle}>
              Choose AI Tool
            </h3>
            <div style={styles.toolsContainer} role="group" aria-label="AI Tools">
              <button
                onClick={() => handleToolSelect('authenticity')}
                style={styles.toolButton}
                aria-label="Tick - Verify profile authenticity"
              >
                <span style={styles.toolIcon} aria-hidden="true">
                  ✓
                </span>
                <div>
                  <strong>Tick - Verify Authenticity</strong>
                  <p style={styles.toolDescription}>Check if this profile is genuine</p>
                </div>
              </button>

              <button
                onClick={() => handleToolSelect('location')}
                style={styles.toolButton}
                aria-label="Location - Find nearby date spots"
              >
                <span style={styles.toolIcon} aria-hidden="true">
                  📍
                </span>
                <div>
                  <strong>Location - Find Date Spots</strong>
                  <p style={styles.toolDescription}>Get nearby venue suggestions</p>
                </div>
              </button>

              <button
                onClick={() => handleToolSelect('conversation')}
                style={styles.toolButton}
                aria-label="Chat - Get conversation ideas and prompts"
              >
                <span style={styles.toolIcon} aria-hidden="true">
                  💬
                </span>
                <div>
                  <strong>Chat - Get Conversation Ideas</strong>
                  <p style={styles.toolDescription}>Suggest what to say next</p>
                </div>
              </button>
            </div>
            <button
              onClick={() => setShowModal(false)}
              style={styles.closeButton}
              aria-label="Close AI tools modal"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      {showAuthResults && authenticityTool.data && (
        <AuthenticityResults
          result={authenticityTool.data as AuthenticityCheckResponse}
          onClose={() => {
            setShowAuthResults(false);
            authenticityTool.reset();
          }}
        />
      )}

      {showLocationResults && locationTool.data && (
        <LocationSuggestions
          suggestions={(locationTool.data as LocationSuggestionResponse).suggestions}
          onClose={() => {
            setShowLocationResults(false);
            locationTool.reset();
          }}
        />
      )}

      {showConversationResults && conversationTool.data && (
        <ConversationPrompts
          prompts={(conversationTool.data as ConversationSuggestionResponse).prompts}
          conversationStage={(conversationTool.data as ConversationSuggestionResponse).conversation_stage}
          onClose={() => {
            setShowConversationResults(false);
            conversationTool.reset();
          }}
        />
      )}

      {authenticityTool.error && !showAuthResults && (
        <div style={styles.errorToast} role="alert" aria-live="assertive">
          <span aria-hidden="true">❌</span> {authenticityTool.error.message}
        </div>
      )}

      {locationTool.error && !showLocationResults && (
        <div style={styles.errorToast} role="alert" aria-live="assertive">
          <span aria-hidden="true">❌</span> {locationTool.error.message}
        </div>
      )}

      {conversationTool.error && !showConversationResults && (
        <div style={styles.errorToast} role="alert" aria-live="assertive">
          <span aria-hidden="true">❌</span> {conversationTool.error.message}
        </div>
      )}

      {locationError && (
        <div style={styles.errorToast} role="alert" aria-live="assertive">
          <span aria-hidden="true">❌</span> {locationError}
        </div>
      )}

      {loadingAgent && <LoadingPopover agentType={loadingAgent} />}
    </>
  );
}

const styles: Record<string, React.CSSProperties> = {
  aiButton: {
    padding: '10px 15px',
    backgroundColor: '#6f42c1',
    color: 'white',
    border: 'none',
    borderRadius: '20px',
    cursor: 'pointer',
    fontSize: '14px',
    fontWeight: '500',
  },
  modalOverlay: {
    position: 'fixed',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    backgroundColor: 'rgba(0, 0, 0, 0.5)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    zIndex: 1000,
  },
  modalContent: {
    backgroundColor: 'white',
    borderRadius: '12px',
    padding: '30px',
    maxWidth: '500px',
    width: '90%',
    boxShadow: '0 4px 20px rgba(0, 0, 0, 0.15)',
  },
  modalTitle: {
    fontSize: '24px',
    marginBottom: '20px',
    textAlign: 'center',
  },
  toolsContainer: {
    display: 'flex',
    flexDirection: 'column',
    gap: '15px',
    marginBottom: '20px',
  },
  toolButton: {
    display: 'flex',
    alignItems: 'center',
    gap: '15px',
    padding: '15px',
    border: '2px solid #e9ecef',
    borderRadius: '8px',
    backgroundColor: 'white',
    cursor: 'pointer',
    textAlign: 'left',
    transition: 'all 0.2s',
  },
  toolIcon: {
    fontSize: '32px',
  },
  toolDescription: {
    fontSize: '12px',
    color: '#6c757d',
    marginTop: '4px',
  },
  closeButton: {
    width: '100%',
    padding: '10px',
    backgroundColor: '#6c757d',
    color: 'white',
    border: 'none',
    borderRadius: '6px',
    cursor: 'pointer',
    fontSize: '14px',
  },
  errorToast: {
    position: 'fixed',
    bottom: '20px',
    right: '20px',
    backgroundColor: '#dc3545',
    color: 'white',
    padding: '15px 20px',
    borderRadius: '8px',
    boxShadow: '0 4px 12px rgba(0,0,0,0.15)',
    zIndex: 1001,
  },
};
