/**
 * Authenticity Results component - displays Tick verification results.
 */

import type { AuthenticityCheckResponse } from '../types';

interface AuthenticityResultsProps {
  result: AuthenticityCheckResponse;
  onClose: () => void;
}

export default function AuthenticityResults({ result, onClose }: AuthenticityResultsProps) {
  const { assessment } = result;

  const getTierColor = (tier: string) => {
    switch (tier) {
      case 'insufficient_data':
        return '#6c757d';
      case 'some_concerns':
        return '#ffc107';
      case 'high_confidence_concerns':
        return '#dc3545';
      default:
        return '#6c757d';
    }
  };

  const getTierLabel = (tier: string) => {
    switch (tier) {
      case 'insufficient_data':
        return 'Insufficient Data';
      case 'some_concerns':
        return 'Some Concerns';
      case 'high_confidence_concerns':
        return 'High Concerns';
      default:
        return tier;
    }
  };

  return (
    <div style={styles.overlay} onClick={onClose}>
      <div style={styles.modal} onClick={(e) => e.stopPropagation()}>
        <div style={styles.header}>
          <h2 style={styles.title}>Authenticity Check Results</h2>
          <button onClick={onClose} style={styles.closeButton}>
            ✕
          </button>
        </div>

        <div style={styles.content}>
          {/* Confidence Score */}
          <div style={styles.scoreSection}>
            <div style={styles.scoreCircle}>
              <span style={styles.scoreValue}>{assessment.confidence_score.toFixed(0)}</span>
              <span style={styles.scoreLabel}>Confidence</span>
            </div>
            <div
              style={{
                ...styles.tierBadge,
                backgroundColor: getTierColor(assessment.tier_classification),
              }}
            >
              {getTierLabel(assessment.tier_classification)}
            </div>
          </div>

          {/* Explanation */}
          {assessment.explanation && (
            <div style={styles.explanation}>{assessment.explanation}</div>
          )}

          {/* Indicators */}
          <div style={styles.indicators}>
            <h3 style={styles.sectionTitle}>Analysis Details</h3>

            {/* Photo Analysis */}
            {assessment.indicators.photo_analysis && (
              <div style={styles.indicator}>
                <strong>📸 Photo Analysis</strong>
                <ul style={styles.indicatorList}>
                  <li>
                    Matches found: {assessment.indicators.photo_analysis.matches_found}
                  </li>
                  <li>
                    Stock photo:{' '}
                    {assessment.indicators.photo_analysis.stock_photo_detected ? 'Yes' : 'No'}
                  </li>
                  <li>
                    Confidence:{' '}
                    {assessment.indicators.photo_analysis.pimeyes_confidence.toFixed(1)}%
                  </li>
                </ul>
              </div>
            )}

            {/* Conversation Patterns */}
            {assessment.indicators.conversation_patterns && (
              <div style={styles.indicator}>
                <strong>💬 Conversation Patterns</strong>
                <ul style={styles.indicatorList}>
                  <li>Messages analyzed: {assessment.indicators.conversation_patterns.message_count}</li>
                  <li>
                    Automated responses:{' '}
                    {assessment.indicators.conversation_patterns.automated_responses_detected
                      ? 'Detected'
                      : 'Not detected'}
                  </li>
                  {assessment.indicators.conversation_patterns.flags.length > 0 && (
                    <li>
                      Flags: {assessment.indicators.conversation_patterns.flags.join(', ')}
                    </li>
                  )}
                </ul>
              </div>
            )}

            {/* Profile Consistency */}
            {assessment.indicators.profile_consistency && (
              <div style={styles.indicator}>
                <strong>📋 Profile Consistency</strong>
                <ul style={styles.indicatorList}>
                  <li>
                    Consistency score:{' '}
                    {assessment.indicators.profile_consistency.consistency_score.toFixed(1)}%
                  </li>
                  {assessment.indicators.profile_consistency.inconsistencies_found.length > 0 && (
                    <li>
                      Issues:{' '}
                      {assessment.indicators.profile_consistency.inconsistencies_found.join(', ')}
                    </li>
                  )}
                </ul>
              </div>
            )}
          </div>

          {/* Processing Time */}
          <div style={styles.footer}>
            Analysis completed in {result.processing_time_ms}ms
          </div>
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
  },
  modal: {
    backgroundColor: 'white',
    borderRadius: '12px',
    maxWidth: '600px',
    width: '90%',
    maxHeight: '80vh',
    overflow: 'auto',
    boxShadow: '0 4px 20px rgba(0, 0, 0, 0.15)',
  },
  header: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: '20px 30px',
    borderBottom: '1px solid #e9ecef',
  },
  title: {
    fontSize: '24px',
    margin: 0,
  },
  closeButton: {
    background: 'none',
    border: 'none',
    fontSize: '24px',
    cursor: 'pointer',
    color: '#6c757d',
  },
  content: {
    padding: '30px',
  },
  scoreSection: {
    display: 'flex',
    alignItems: 'center',
    gap: '20px',
    marginBottom: '20px',
  },
  scoreCircle: {
    width: '100px',
    height: '100px',
    borderRadius: '50%',
    border: '4px solid #007bff',
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    justifyContent: 'center',
  },
  scoreValue: {
    fontSize: '32px',
    fontWeight: 'bold',
    color: '#007bff',
  },
  scoreLabel: {
    fontSize: '12px',
    color: '#6c757d',
  },
  tierBadge: {
    padding: '10px 20px',
    borderRadius: '20px',
    color: 'white',
    fontWeight: 'bold',
    fontSize: '14px',
  },
  explanation: {
    padding: '15px',
    backgroundColor: '#f8f9fa',
    borderRadius: '8px',
    marginBottom: '20px',
    lineHeight: '1.5',
  },
  indicators: {
    marginTop: '20px',
  },
  sectionTitle: {
    fontSize: '18px',
    marginBottom: '15px',
  },
  indicator: {
    marginBottom: '15px',
    padding: '10px',
    backgroundColor: '#f8f9fa',
    borderRadius: '6px',
  },
  indicatorList: {
    marginTop: '8px',
    marginBottom: 0,
    paddingLeft: '20px',
    fontSize: '14px',
  },
  footer: {
    marginTop: '20px',
    textAlign: 'center',
    fontSize: '12px',
    color: '#6c757d',
  },
};
