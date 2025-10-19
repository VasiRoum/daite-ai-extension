/**
 * LoadingPopover component - displays rotating funny messages while waiting for AI agents
 */

import { useEffect, useState } from 'react';

interface LoadingPopoverProps {
  agentType: 'authenticity' | 'location' | 'conversation';
}

const LOADING_MESSAGES = {
  authenticity: [
    "🕵️ Putting on my detective hat...",
    "🔍 Analyzing pixels like a pro...",
    "🤔 Hmm, have I seen this face before?",
    "👀 Checking if this is catfish or catch...",
    "🧐 Running through my mental Rolodex...",
    "💭 Consulting with my AI friends...",
    "📸 Cross-referencing selfie archives...",
    "🎭 Making sure this isn't a Halloween costume...",
    "✨ Sprinkling some AI magic dust...",
    "🎯 Almost there! Trust is being verified...",
  ],
  location: [
    "🗺️ Pulling out my magic map...",
    "📍 Finding the perfect spot for romance...",
    "☕ Searching for places with good vibes...",
    "🍕 Locating date-worthy establishments...",
    "🌟 Scouting Instagram-worthy locations...",
    "🎪 Avoiding tourist traps like a local...",
    "🎨 Finding places with the right ambiance...",
    "🌮 Calculating optimal taco-to-romance ratio...",
    "🎭 Seeking venues that won't break the bank...",
    "✨ Your perfect date spot is almost ready!",
  ],
  conversation: [
    "💬 Channeling my inner Cyrano...",
    "🎭 Crafting the perfect ice breaker...",
    "📝 Writing poetry... just kidding, something better!",
    "🤓 Analyzing conversation chemistry...",
    "💡 Generating witty banter...",
    "🎪 Avoiding awkward silence strategies...",
    "🎨 Painting with words (metaphorically)...",
    "🎯 Finding common ground...",
    "✨ Brewing the perfect conversation starter...",
    "🎉 Almost ready to make you sound awesome!",
  ],
};

export default function LoadingPopover({ agentType }: LoadingPopoverProps) {
  const [messageIndex, setMessageIndex] = useState(0);
  const messages = LOADING_MESSAGES[agentType];

  useEffect(() => {
    // Rotate messages every 5 seconds
    const interval = setInterval(() => {
      setMessageIndex((prev) => (prev + 1) % messages.length);
    }, 5000);

    return () => clearInterval(interval);
  }, [messages.length]);

  return (
    <>
      <div style={styles.backdrop} aria-hidden="true" />
      <div style={styles.popover} role="status" aria-live="polite">
        <div style={styles.popoverContent}>
          <div style={styles.spinner}>⏳</div>
          <p style={styles.message}>{messages[messageIndex]}</p>
          <div style={styles.progressBar}>
            <div
              style={{
                ...styles.progressFill,
                width: `${((messageIndex + 1) / messages.length) * 100}%`,
              }}
            />
          </div>
        </div>
      </div>
    </>
  );
}

const styles: Record<string, React.CSSProperties> = {
  backdrop: {
    position: 'fixed',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    backgroundColor: 'rgba(0, 0, 0, 0.3)',
    backdropFilter: 'blur(8px)',
    WebkitBackdropFilter: 'blur(8px)',
    zIndex: 1001,
    animation: 'fadeInBackdrop 0.3s ease-out',
  },
  popover: {
    position: 'fixed',
    top: '50%',
    left: '50%',
    transform: 'translate(-50%, -50%)',
    backgroundColor: 'white',
    borderRadius: '12px',
    padding: '24px',
    boxShadow: '0 8px 32px rgba(0, 0, 0, 0.12)',
    zIndex: 1002,
    minWidth: '320px',
    maxWidth: '400px',
    animation: 'fadeInScale 0.3s ease-out',
  },
  popoverContent: {
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    gap: '16px',
  },
  spinner: {
    fontSize: '32px',
    animation: 'spin 2s linear infinite',
  },
  message: {
    fontSize: '16px',
    color: '#333',
    textAlign: 'center',
    margin: 0,
    minHeight: '48px',
    display: 'flex',
    alignItems: 'center',
  },
  progressBar: {
    width: '100%',
    height: '4px',
    backgroundColor: '#e9ecef',
    borderRadius: '2px',
    overflow: 'hidden',
  },
  progressFill: {
    height: '100%',
    backgroundColor: '#6f42c1',
    transition: 'width 5s linear',
    borderRadius: '2px',
  },
};
