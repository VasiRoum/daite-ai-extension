/**
 * Conversation Prompts component - displays AI-generated conversation suggestions.
 */

import { useState } from 'react';
import type { ConversationPromptResult } from '../types';

interface ConversationPromptsProps {
  prompts: ConversationPromptResult[];
  conversationStage: string;
  onClose: () => void;
}

export default function ConversationPrompts({
  prompts,
  conversationStage,
  onClose,
}: ConversationPromptsProps) {
  const [copiedIndex, setCopiedIndex] = useState<number | null>(null);

  const handleCopyPrompt = async (promptText: string, index: number) => {
    try {
      await navigator.clipboard.writeText(promptText);
      setCopiedIndex(index);
      setTimeout(() => setCopiedIndex(null), 2000);
    } catch (error) {
      console.error('Failed to copy text:', error);
    }
  };

  const getStageLabel = (stage: string): string => {
    const labels: Record<string, string> = {
      initial: 'Getting Started',
      mid: 'Building Connection',
      stalled: 'Re-engaging',
      transition: 'Planning Next Steps',
    };
    return labels[stage] || stage;
  };

  const getPromptTypeIcon = (type: string): string => {
    const icons: Record<string, string> = {
      question: '❓',
      observation: '💭',
      transition: '🗓️',
      icebreaker: '👋',
    };
    return icons[type] || '💬';
  };

  const getPromptTypeLabel = (type: string): string => {
    const labels: Record<string, string> = {
      question: 'Question',
      observation: 'Observation',
      transition: 'Next Step',
      icebreaker: 'Icebreaker',
    };
    return labels[type] || type;
  };

  return (
    <div
      style={styles.overlay}
      onClick={onClose}
      role="dialog"
      aria-modal="true"
      aria-labelledby="conversation-prompts-title"
    >
      <div style={styles.modal} onClick={(e) => e.stopPropagation()}>
        <div style={styles.header}>
          <div>
            <h2 id="conversation-prompts-title" style={styles.title}>
              Conversation Suggestions
            </h2>
            <p style={styles.subtitle}>
              Stage: <span style={styles.stageBadge}>{getStageLabel(conversationStage)}</span>
            </p>
            <p style={styles.description}>
              {prompts.length} AI-generated suggestions to keep the conversation flowing
            </p>
          </div>
          <button
            onClick={onClose}
            style={styles.closeButton}
            aria-label="Close conversation suggestions"
          >
            <span aria-hidden="true">✕</span>
          </button>
        </div>

        <div style={styles.promptsList} role="list" aria-label="Conversation prompts">
          {prompts.map((prompt, index) => (
            <div
              key={`prompt-${prompt.prompt_type}-${index}`}
              style={styles.promptCard}
              data-testid={`prompt-${index}`}
              role="listitem"
            >
              <div style={styles.promptHeader}>
                <span style={styles.promptIcon} aria-hidden="true">
                  {getPromptTypeIcon(prompt.prompt_type)}
                </span>
                <span style={styles.promptType}>
                  {getPromptTypeLabel(prompt.prompt_type)}
                </span>
                <span style={styles.relevanceScore} aria-label={`${Math.round(prompt.relevance_score)} percent match`}>
                  {Math.round(prompt.relevance_score)}% match
                </span>
              </div>

              <p style={styles.promptText}>{prompt.prompt_text}</p>

              {prompt.context_explanation && (
                <p style={styles.contextExplanation}>
                  <span aria-hidden="true">💡</span> {prompt.context_explanation}
                </p>
              )}

              <button
                onClick={() => handleCopyPrompt(prompt.prompt_text, index)}
                style={{
                  ...styles.copyButton,
                  ...(copiedIndex === index ? styles.copyButtonCopied : {}),
                }}
                data-testid={`copy-button-${index}`}
                aria-label={copiedIndex === index ? 'Copied to clipboard' : 'Copy prompt to clipboard'}
              >
                <span aria-hidden="true">{copiedIndex === index ? '✓ ' : '📋 '}</span>
                {copiedIndex === index ? 'Copied!' : 'Copy to Clipboard'}
              </button>
            </div>
          ))}
        </div>

        <div style={styles.footer}>
          <button
            onClick={onClose}
            style={styles.doneButton}
            data-testid="close-results-button"
          >
            Done
          </button>
        </div>
      </div>
    </div>
  );
}

const styles: Record<string, React.CSSProperties> = {
  overlay: {
    position: 'fixed',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    backgroundColor: 'rgba(0, 0, 0, 0.7)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    zIndex: 1000,
    padding: '20px',
  },
  modal: {
    backgroundColor: 'white',
    borderRadius: '16px',
    maxWidth: '700px',
    width: '100%',
    maxHeight: '90vh',
    display: 'flex',
    flexDirection: 'column',
    boxShadow: '0 20px 60px rgba(0, 0, 0, 0.3)',
  },
  header: {
    padding: '24px',
    borderBottom: '1px solid #e9ecef',
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
  },
  title: {
    fontSize: '24px',
    fontWeight: '600',
    margin: '0 0 8px 0',
    color: '#1a1a1a',
  },
  subtitle: {
    fontSize: '14px',
    color: '#6c757d',
    margin: '0 0 4px 0',
  },
  stageBadge: {
    backgroundColor: '#e7f3ff',
    color: '#0066cc',
    padding: '2px 8px',
    borderRadius: '12px',
    fontSize: '12px',
    fontWeight: '500',
  },
  description: {
    fontSize: '14px',
    color: '#6c757d',
    margin: 0,
  },
  closeButton: {
    background: 'none',
    border: 'none',
    fontSize: '24px',
    cursor: 'pointer',
    color: '#6c757d',
    padding: '4px 8px',
    lineHeight: 1,
  },
  promptsList: {
    flex: 1,
    overflowY: 'auto',
    padding: '16px 24px',
    display: 'flex',
    flexDirection: 'column',
    gap: '16px',
  },
  promptCard: {
    border: '2px solid #e9ecef',
    borderRadius: '12px',
    padding: '16px',
    backgroundColor: '#ffffff',
    transition: 'all 0.2s',
  },
  promptHeader: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    marginBottom: '12px',
  },
  promptIcon: {
    fontSize: '20px',
  },
  promptType: {
    fontSize: '12px',
    color: '#6c757d',
    fontWeight: '500',
    textTransform: 'uppercase',
    letterSpacing: '0.5px',
  },
  relevanceScore: {
    marginLeft: 'auto',
    fontSize: '12px',
    backgroundColor: '#28a745',
    color: 'white',
    padding: '2px 8px',
    borderRadius: '12px',
    fontWeight: '500',
  },
  promptText: {
    fontSize: '16px',
    lineHeight: '1.6',
    color: '#1a1a1a',
    margin: '0 0 12px 0',
    fontWeight: '500',
  },
  contextExplanation: {
    fontSize: '13px',
    color: '#6c757d',
    margin: '0 0 12px 0',
    fontStyle: 'italic',
  },
  copyButton: {
    width: '100%',
    padding: '10px',
    backgroundColor: '#6f42c1',
    color: 'white',
    border: 'none',
    borderRadius: '8px',
    cursor: 'pointer',
    fontSize: '14px',
    fontWeight: '500',
    transition: 'background-color 0.2s',
  },
  copyButtonCopied: {
    backgroundColor: '#28a745',
  },
  footer: {
    padding: '16px 24px',
    borderTop: '1px solid #e9ecef',
  },
  doneButton: {
    width: '100%',
    padding: '12px',
    backgroundColor: '#6c757d',
    color: 'white',
    border: 'none',
    borderRadius: '8px',
    cursor: 'pointer',
    fontSize: '16px',
    fontWeight: '500',
  },
};
