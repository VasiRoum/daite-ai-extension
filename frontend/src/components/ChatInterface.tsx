/**
 * Main chat interface component for D-AI-TE demo.
 * Styled to match early ChatGPT aesthetic with full-width messages and avatars.
 */

import { useEffect, useRef, useState, useCallback } from 'react';
import { agentClient } from '../services/agentClient';
import type { MessageResponse, ConversationMetadata } from '../types';
import AIPromptButton from './AIPromptButton';

export default function ChatInterface() {
  const [conversations, setConversations] = useState<ConversationMetadata[]>([]);
  const [selectedConversation, setSelectedConversation] = useState<ConversationMetadata | null>(null);
  const [messages, setMessages] = useState<MessageResponse[]>([]);
  const [inputText, setInputText] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isCreatingConversation, setIsCreatingConversation] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const [shouldFocusInput, setShouldFocusInput] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Responsive breakpoints state
  const [isMobile, setIsMobile] = useState(window.innerWidth < 768);
  const [isTablet, setIsTablet] = useState(window.innerWidth >= 768 && window.innerWidth < 1024);

  // Handle responsive breakpoints
  useEffect(() => {
    const handleResize = () => {
      const width = window.innerWidth;
      setIsMobile(width < 768);
      setIsTablet(width >= 768 && width < 1024);
    };

    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  // Auto-scroll to bottom when messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Load conversations on mount
  useEffect(() => {
    loadConversations();
  }, []);

  // Load messages when conversation changes (separate from focus management)
  useEffect(() => {
    if (selectedConversation) {
      loadMessages(selectedConversation.id);
      setShouldFocusInput(true);
    } else {
      setMessages([]);
      setShouldFocusInput(false);
    }
  }, [selectedConversation?.id]); // Use .id to prevent unnecessary re-renders

  // Separate effect for focus management using requestAnimationFrame
  useEffect(() => {
    if (shouldFocusInput && selectedConversation) {
      const frameId = requestAnimationFrame(() => {
        if (inputRef.current && document.activeElement !== inputRef.current) {
          inputRef.current.focus();
        }
      });

      return () => cancelAnimationFrame(frameId);
    }
  }, [shouldFocusInput, selectedConversation]);

  const loadConversations = async () => {
    try {
      const response = await agentClient.listConversations();
      setConversations(response.conversations);

      // Auto-select first conversation if available
      if (response.conversations.length > 0) {
        setSelectedConversation(response.conversations[0]);
      }
    } catch (err) {
      console.error('Failed to load conversations:', err);
      setError('Failed to load conversations');
    }
  };

  const loadMessages = async (conversationId: string) => {
    try {
      const msgs = await agentClient.getMessages(conversationId);
      setMessages(msgs);
    } catch (err) {
      console.error('Failed to load messages:', err);
      setError('Failed to load conversation');
    }
  };

  const handleSendMessage = async () => {
    if (!inputText.trim() || isLoading || !selectedConversation) return;

    const messageContent = inputText.trim();
    setInputText('');
    setIsLoading(true);
    setError(null);

    // Use user1 as the sender (you can make this configurable later)
    const senderId = selectedConversation.user1_id;

    try {
      const response = await agentClient.sendMessage({
        conversation_id: selectedConversation.id,
        sender_id: senderId,
        content: messageContent,
      });

      // Add both user message and AI response to the chat
      setMessages((prev) => [...prev, response.user_message]);
      if (response.ai_response) {
        // Add AI response after a brief delay for natural feel
        setTimeout(() => {
          setMessages((prev) => [...prev, response.ai_response!]);
        }, 500);
      }
    } catch (err) {
      console.error('Failed to send message:', err);
      setError('Failed to send message. Please try again.');
      setInputText(messageContent); // Restore the message
    } finally {
      setIsLoading(false);
    }
  };

  const handleCreateConversation = async () => {
    setIsCreatingConversation(true);
    setError(null);

    // Generate random usernames for demo
    const timestamp = Date.now();
    const user1Name = `user_${timestamp}`;
    const user2Name = `gpt_${timestamp}`;

    try {
      const response = await agentClient.createConversation({
        user1_username: user1Name,
        user2_username: user2Name,
        user1_bio: 'Demo user exploring the app',
        user2_bio: 'AI assistant powered by GPT-5',
      });

      // Reload conversations
      await loadConversations();

      // Select the new conversation
      const newConv = conversations.find((c) => c.id === response.conversation_id);
      if (newConv) {
        setSelectedConversation(newConv);
      } else {
        // If not found, reload and select first
        const updatedResponse = await agentClient.listConversations();
        const created = updatedResponse.conversations.find(
          (c) => c.id === response.conversation_id
        );
        if (created) {
          setSelectedConversation(created);
          setConversations(updatedResponse.conversations);
        }
      }
    } catch (err) {
      console.error('Failed to create conversation:', err);
      setError('Failed to create new conversation');
    } finally {
      setIsCreatingConversation(false);
    }
  };

  const handleConversationChange = (conversationId: string) => {
    const conv = conversations.find((c) => c.id === conversationId);
    if (conv) {
      setSelectedConversation(conv);
    }
  };

  const handleInputChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    setInputText(e.target.value);
    // Maintain focus on input after state update
    if (inputRef.current) {
      inputRef.current.focus();
    }
  }, []);

  const handlePaste = useCallback((e: React.ClipboardEvent<HTMLInputElement>) => {
    // Maintain focus during paste operation
    e.currentTarget.focus();
  }, []);

  const isUserMessage = (msg: MessageResponse) => {
    return msg.sender_id === selectedConversation?.user1_id;
  };

  // Get responsive styles based on current breakpoint
  const styles = getResponsiveStyles(isMobile, isTablet);

  return (
    <div style={styles.container}>
      {/* Header */}
      <div style={styles.header}>
        <h1 style={styles.title}>D-AI-TE Demo Chat</h1>

        <div style={styles.conversationSelector}>
          <select
            value={selectedConversation?.id || ''}
            onChange={(e) => handleConversationChange(e.target.value)}
            style={styles.select}
            disabled={conversations.length === 0}
          >
            {conversations.length === 0 && (
              <option value="">No conversations</option>
            )}
            {conversations.map((conv) => (
              <option key={conv.id} value={conv.id}>
                {conv.user1_username || 'User 1'} ↔ {conv.user2_username || 'User 2'}
              </option>
            ))}
          </select>

          <button
            onClick={handleCreateConversation}
            style={styles.newConvButton}
            disabled={isCreatingConversation}
          >
            {isCreatingConversation ? 'Creating...' : '+ New Conversation'}
          </button>
        </div>

        {selectedConversation && (
          <p style={styles.subtitle}>
            Chatting as {selectedConversation.user1_username} (powered by GPT-5)
          </p>
        )}
      </div>

      {/* Chat area */}
      <div style={styles.chatArea}>
        {error && (
          <div style={styles.errorBanner}>
            {error}
          </div>
        )}

        <div style={styles.messagesContainer}>
          {messages.map((msg) => {
            const isUser = isUserMessage(msg);
            return (
              <div
                key={msg.id}
                style={{
                  ...styles.messageRow,
                  backgroundColor: isUser ? '#f7f7f8' : '#ffffff',
                  animation: 'fadeInMessage 0.3s ease-in',
                }}
              >
                <div style={styles.messageContent}>
                  {/* Avatar */}
                  <div style={styles.avatarContainer}>
                    <div
                      style={{
                        ...styles.avatar,
                        backgroundColor: isUser ? '#5436da' : '#19c37d',
                      }}
                    >
                      {isUser ? '🧑' : '🤖'}
                    </div>
                  </div>

                  {/* Message text */}
                  <div style={styles.messageText}>
                    {msg.content}
                  </div>
                </div>
              </div>
            );
          })}

          {isLoading && (
            <div style={{ ...styles.messageRow, backgroundColor: '#ffffff' }}>
              <div style={styles.messageContent}>
                <div style={styles.avatarContainer}>
                  <div style={{ ...styles.avatar, backgroundColor: '#19c37d' }}>
                    🤖
                  </div>
                </div>
                <div style={styles.loadingText}>
                  <span style={styles.typingDot}>•</span>
                  <span style={styles.typingDot}>•</span>
                  <span style={styles.typingDot}>•</span>
                </div>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Input area */}
        <div style={styles.inputArea}>
          <div style={styles.inputContainer}>
            <div style={styles.inputWrapper}>
              {selectedConversation && (
                <div style={styles.aiPromptButtonContainer}>
                  <AIPromptButton
                    conversationId={selectedConversation.id}
                    profileId={`profile-${selectedConversation.user2_id.split('-')[1]}`}
                  />
                </div>
              )}
              <input
                ref={inputRef}
                type="text"
                value={inputText}
                onChange={handleInputChange}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !isLoading && !isCreatingConversation) {
                    e.preventDefault();
                    handleSendMessage();
                  }
                }}
                onPaste={handlePaste}
                placeholder={selectedConversation ? "Send a message..." : "Select or create a conversation"}
                style={styles.input}
                disabled={isLoading || !selectedConversation}
                autoFocus={!!selectedConversation}
              />
              <button
                onClick={handleSendMessage}
                style={{
                  ...styles.sendButton,
                  opacity: (!inputText.trim() || isLoading || !selectedConversation) ? 0.4 : 1,
                  cursor: (!inputText.trim() || isLoading || !selectedConversation) ? 'not-allowed' : 'pointer',
                }}
                disabled={!inputText.trim() || isLoading || !selectedConversation}
              >
                ↑
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Inline animation styles */}
      <style>{`
        @keyframes fadeInMessage {
          from {
            opacity: 0;
            transform: translateY(10px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }

        @keyframes typingBounce {
          0%, 60%, 100% {
            transform: translateY(0);
          }
          30% {
            transform: translateY(-4px);
          }
        }
      `}</style>
    </div>
  );
}

/**
 * Get responsive styles based on screen size
 * @param isMobile - Whether the screen is mobile sized (< 768px)
 * @param _isTablet - Reserved for future tablet-specific styling
 */
function getResponsiveStyles(isMobile: boolean, _isTablet: boolean): Record<string, React.CSSProperties> {
  return {
    container: {
      display: 'flex',
      flexDirection: 'column',
      height: '100vh',
      backgroundColor: '#ececf1',
    },
    header: {
      padding: isMobile ? '12px' : '16px 20px',
      borderBottom: '1px solid #d9d9e3',
      backgroundColor: '#ffffff',
    },
    title: {
      fontSize: isMobile ? '18px' : '20px',
      fontWeight: '600',
      color: '#343541',
      marginBottom: '5px',
    },
    subtitle: {
      fontSize: isMobile ? '12px' : '13px',
      color: '#6e6e80',
      marginTop: '8px',
    },
    conversationSelector: {
      display: 'flex',
      flexDirection: isMobile ? 'column' : 'row',
      gap: isMobile ? '8px' : '10px',
      marginTop: '12px',
      alignItems: isMobile ? 'stretch' : 'center',
    },
    select: {
      flex: 1,
      padding: isMobile ? '10px 12px' : '8px 12px',
      border: '1px solid #d9d9e3',
      borderRadius: '6px',
      fontSize: '14px',
      backgroundColor: 'white',
      cursor: 'pointer',
      color: '#343541',
      minHeight: isMobile ? '44px' : 'auto',
      WebkitTapHighlightColor: 'transparent',
    },
    newConvButton: {
      padding: isMobile ? '12px 16px' : '8px 16px',
      backgroundColor: '#10a37f',
      color: 'white',
      border: 'none',
      borderRadius: '6px',
      cursor: 'pointer',
      fontSize: '14px',
      fontWeight: '500',
      whiteSpace: 'nowrap',
      transition: 'background-color 0.2s',
      minHeight: isMobile ? '44px' : 'auto',
      WebkitTapHighlightColor: 'transparent',
    },
    chatArea: {
      flex: 1,
      display: 'flex',
      flexDirection: 'column',
      overflow: 'hidden',
    },
    errorBanner: {
      backgroundColor: '#fee',
      color: '#c00',
      padding: isMobile ? '10px 12px' : '12px 20px',
      fontSize: isMobile ? '13px' : '14px',
      textAlign: 'center',
      borderBottom: '1px solid #fcc',
    },
    messagesContainer: {
      flex: 1,
      overflowY: 'auto',
      display: 'flex',
      flexDirection: 'column',
      WebkitOverflowScrolling: 'touch', // Smooth scrolling on iOS
    },
    messageRow: {
      width: '100%',
      padding: isMobile ? '12px 0' : '20px 0',
      borderBottom: '1px solid #d9d9e3',
      display: 'flex',
      justifyContent: 'center',
      transition: 'background-color 0.15s',
    },
    messageContent: {
      display: 'flex',
      gap: isMobile ? '8px' : '16px',
      maxWidth: isMobile ? '100%' : '48rem',
      width: '100%',
      padding: isMobile ? '0 12px' : '0 20px',
    },
    avatarContainer: {
      flexShrink: 0,
    },
    avatar: {
      width: isMobile ? '32px' : '40px',
      height: isMobile ? '32px' : '40px',
      borderRadius: '50%',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      fontSize: isMobile ? '16px' : '20px',
      flexShrink: 0,
    },
    messageText: {
      flex: 1,
      fontSize: isMobile ? '15px' : '16px',
      lineHeight: '1.6',
      color: '#343541',
      wordWrap: 'break-word',
      wordBreak: 'break-word',
      overflowWrap: 'break-word',
      paddingTop: isMobile ? '4px' : '8px',
    },
    loadingText: {
      flex: 1,
      fontSize: isMobile ? '15px' : '16px',
      lineHeight: '1.6',
      color: '#6e6e80',
      paddingTop: isMobile ? '4px' : '8px',
      display: 'flex',
      gap: '4px',
    },
    typingDot: {
      display: 'inline-block',
      animation: 'typingBounce 1.4s infinite',
    },
    inputArea: {
      borderTop: '1px solid #d9d9e3',
      backgroundColor: '#ffffff',
      padding: isMobile ? '12px 0' : '16px 0',
      display: 'flex',
      justifyContent: 'center',
    },
    inputContainer: {
      maxWidth: isMobile ? '100%' : '48rem',
      width: '100%',
      padding: isMobile ? '0 12px' : '0 20px',
    },
    inputWrapper: {
      display: 'flex',
      gap: isMobile ? '6px' : '8px',
      alignItems: 'center',
      position: 'relative',
    },
    aiPromptButtonContainer: {
      flexShrink: 0,
    },
    input: {
      flex: 1,
      padding: isMobile ? '12px 44px 12px 14px' : '12px 48px 12px 16px',
      border: '1px solid #d9d9e3',
      borderRadius: isMobile ? '6px' : '8px',
      fontSize: '16px', // 16px prevents zoom on iOS
      outline: 'none',
      backgroundColor: '#ffffff',
      color: '#343541',
      transition: 'border-color 0.2s, box-shadow 0.2s',
      minHeight: isMobile ? '44px' : 'auto',
      WebkitTapHighlightColor: 'transparent',
    } as React.CSSProperties,
    sendButton: {
      position: 'absolute',
      right: isMobile ? '6px' : '8px',
      width: isMobile ? '36px' : '32px',
      height: isMobile ? '36px' : '32px',
      backgroundColor: '#343541',
      color: 'white',
      border: 'none',
      borderRadius: '6px',
      cursor: 'pointer',
      fontSize: '18px',
      fontWeight: '600',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      transition: 'background-color 0.2s, opacity 0.2s',
      padding: 0,
      WebkitTapHighlightColor: 'transparent',
      touchAction: 'manipulation', // Prevents double-tap zoom
    },
  };
}
