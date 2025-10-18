/**
 * LocationSuggestions component for displaying venue recommendations.
 *
 * Shows 3-5 venue suggestions with:
 * - Name, address, distance
 * - Rating and price level
 * - Current open/closed status
 * - Relevance explanation
 * - Optional photo
 */

import React from 'react';

interface ActivitySuggestion {
  place_id: string;
  name: string;
  address: string;
  distance_meters: number;
  price_level?: number;
  rating?: number;
  is_open_now: boolean;
  relevance_score: number;
  relevance_explanation: string;
  photo_url?: string;
}

interface LocationSuggestionsProps {
  suggestions: ActivitySuggestion[];
  onClose: () => void;
}

export default function LocationSuggestions({
  suggestions,
  onClose,
}: LocationSuggestionsProps) {
  const formatDistance = (meters: number): string => {
    if (meters < 1000) {
      return `${meters}m`;
    }
    return `${(meters / 1000).toFixed(1)}km`;
  };

  const formatPrice = (level?: number): string => {
    if (!level) return 'N/A';
    return '$'.repeat(level);
  };

  const formatRating = (rating?: number): string => {
    if (!rating) return 'No rating';
    return `${rating.toFixed(1)}/5.0`;
  };

  return (
    <div style={styles.overlay}>
      <div style={styles.modal}>
        <div style={styles.header}>
          <h2 style={styles.title}>Location Suggestions</h2>
          <button
            onClick={onClose}
            style={styles.closeButton}
            data-testid="close-results-button"
          >
            ×
          </button>
        </div>

        <div style={styles.content}>
          <p style={styles.subtitle}>
            Found {suggestions.length} venues based on your conversation
          </p>

          <div style={styles.suggestions}>
            {suggestions.map((suggestion, index) => (
              <div
                key={suggestion.place_id}
                style={styles.suggestionCard}
                data-testid={`suggestion-${index}`}
              >
                {suggestion.photo_url && (
                  <img
                    src={suggestion.photo_url}
                    alt={suggestion.name}
                    style={styles.photo}
                  />
                )}

                <div style={styles.cardContent}>
                  <div style={styles.headerRow}>
                    <h3 style={styles.venueName}>{suggestion.name}</h3>
                    <span
                      style={{
                        ...styles.statusBadge,
                        ...(suggestion.is_open_now
                          ? styles.openBadge
                          : styles.closedBadge),
                      }}
                    >
                      {suggestion.is_open_now ? 'Open now' : 'Closed'}
                    </span>
                  </div>

                  <p style={styles.address}>{suggestion.address}</p>

                  <div style={styles.details}>
                    <span style={styles.detail}>
                      <strong>Distance:</strong> {formatDistance(suggestion.distance_meters)}
                    </span>
                    <span style={styles.detail}>
                      <strong>Rating:</strong> {formatRating(suggestion.rating)}
                    </span>
                    <span style={styles.detail}>
                      <strong>Price:</strong> {formatPrice(suggestion.price_level)}
                    </span>
                  </div>

                  <div style={styles.relevance}>
                    <strong style={styles.relevanceLabel}>Why this venue:</strong>
                    <p style={styles.relevanceText}>{suggestion.relevance_explanation}</p>
                  </div>

                  <div style={styles.actions}>
                    <a
                      href={`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(
                        suggestion.name + ' ' + suggestion.address
                      )}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      style={styles.mapLink}
                    >
                      View on Google Maps
                    </a>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div style={styles.footer}>
          <button onClick={onClose} style={styles.doneButton}>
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
    backgroundColor: 'rgba(0, 0, 0, 0.5)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    zIndex: 1000,
  },
  modal: {
    backgroundColor: 'white',
    borderRadius: '8px',
    width: '90%',
    maxWidth: '600px',
    maxHeight: '90vh',
    display: 'flex',
    flexDirection: 'column',
    boxShadow: '0 4px 6px rgba(0, 0, 0, 0.1)',
  },
  header: {
    padding: '20px',
    borderBottom: '1px solid #e0e0e0',
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  title: {
    margin: 0,
    fontSize: '24px',
    fontWeight: 'bold',
  },
  closeButton: {
    background: 'none',
    border: 'none',
    fontSize: '32px',
    cursor: 'pointer',
    color: '#666',
    padding: '0',
    width: '32px',
    height: '32px',
    lineHeight: '32px',
  },
  content: {
    flex: 1,
    overflowY: 'auto',
    padding: '20px',
  },
  subtitle: {
    color: '#666',
    marginBottom: '20px',
  },
  suggestions: {
    display: 'flex',
    flexDirection: 'column',
    gap: '20px',
  },
  suggestionCard: {
    border: '1px solid #e0e0e0',
    borderRadius: '8px',
    overflow: 'hidden',
  },
  photo: {
    width: '100%',
    height: '200px',
    objectFit: 'cover',
  },
  cardContent: {
    padding: '16px',
  },
  headerRow: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    marginBottom: '8px',
  },
  venueName: {
    margin: 0,
    fontSize: '18px',
    fontWeight: 'bold',
  },
  statusBadge: {
    padding: '4px 12px',
    borderRadius: '12px',
    fontSize: '12px',
    fontWeight: 'bold',
  },
  openBadge: {
    backgroundColor: '#d4edda',
    color: '#155724',
  },
  closedBadge: {
    backgroundColor: '#f8d7da',
    color: '#721c24',
  },
  address: {
    color: '#666',
    fontSize: '14px',
    marginBottom: '12px',
  },
  details: {
    display: 'flex',
    gap: '16px',
    marginBottom: '12px',
    flexWrap: 'wrap',
  },
  detail: {
    fontSize: '14px',
  },
  relevance: {
    backgroundColor: '#f8f9fa',
    padding: '12px',
    borderRadius: '4px',
    marginBottom: '12px',
  },
  relevanceLabel: {
    fontSize: '14px',
    display: 'block',
    marginBottom: '4px',
  },
  relevanceText: {
    fontSize: '14px',
    color: '#666',
    margin: 0,
  },
  actions: {
    display: 'flex',
    gap: '8px',
  },
  mapLink: {
    color: '#007bff',
    textDecoration: 'none',
    fontSize: '14px',
  },
  footer: {
    padding: '20px',
    borderTop: '1px solid #e0e0e0',
    display: 'flex',
    justifyContent: 'flex-end',
  },
  doneButton: {
    backgroundColor: '#007bff',
    color: 'white',
    border: 'none',
    borderRadius: '4px',
    padding: '10px 24px',
    fontSize: '16px',
    cursor: 'pointer',
  },
};
