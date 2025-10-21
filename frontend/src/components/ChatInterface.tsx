/**
 * Main chat interface component for D-AI-TE demo.
 * ChatGPT-style sidebar layout with dark sidebar and light main area.
 */

/* eslint-disable max-lines */
import { useEffect, useRef, useState, useCallback } from 'react';
import { agentClient } from '../services/agentClient';
import type { MessageResponse, ConversationMetadata } from '../types';
import AIPromptButton from './AIPromptButton';

// Theme type definitions
type ThemeMode = 'light' | 'dark' | 'system';
type EffectiveTheme = 'light' | 'dark';

// Helper: Detect system theme preference
const getSystemTheme = (): EffectiveTheme => {
  if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
    return 'dark';
  }
  return 'light';
};

/**
 * Theme color palettes
 */
const lightTheme = {
  pageBackground: '#ececf1',
  sidebarBackground: '#202123',
  aiMessageBackground: '#ffffff',
  userMessageBackground: '#f7f7f8',
  messageText: '#343541',
  inputBackground: '#ffffff',
  inputText: '#343541',
  inputBorder: '#d9d9e3',
  inputPlaceholder: '#8e8ea0',
  sendButton: '#343541',
  sendButtonHover: '#1f1f1f',
  sendButtonText: '#ffffff',
  border: '#d9d9e3',
  chatTitleBg: '#ffffff',
  chatTitleText: '#343541',
  aiAvatarBg: '#19c37d',
  userAvatarBg: '#5436da',
  errorBg: '#fee',
  errorText: '#c00',
  loadingText: '#6e6e80',
  welcomeTitle: '#343541',
  welcomeSubtitle: '#6e6e80',
  hamburgerBg: '#ffffff',
  hamburgerBorder: '#d9d9e3',
  hamburgerColor: '#343541',
};

const darkTheme = {
  pageBackground: '#343541',
  sidebarBackground: '#202123',
  aiMessageBackground: '#444654',
  userMessageBackground: '#343541',
  messageText: '#ececf1',
  inputBackground: '#40414f',
  inputText: '#ececf1',
  inputBorder: '#565869',
  inputPlaceholder: '#8e8ea0',
  sendButton: '#19c37d',
  sendButtonHover: '#1a9c6d',
  sendButtonText: '#ffffff',
  border: '#565869',
  chatTitleBg: '#343541',
  chatTitleText: '#ececf1',
  aiAvatarBg: '#19c37d',
  userAvatarBg: '#5436da',
  errorBg: '#8b5050',
  errorText: '#ffcccc',
  loadingText: '#8e8ea0',
  welcomeTitle: '#ececf1',
  welcomeSubtitle: '#8e8ea0',
  hamburgerBg: '#40414f',
  hamburgerBorder: '#565869',
  hamburgerColor: '#ececf1',
};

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

  // Sidebar state
  const [isSidebarOpen, setIsSidebarOpen] = useState(window.innerWidth >= 768);

  // Theme state - initialize from localStorage or default to system
  const [theme, setTheme] = useState<ThemeMode>(() => {
    const stored = localStorage.getItem('theme') as ThemeMode | null;
    return stored || 'system';
  });

  // Get effective theme (resolve 'system' to actual light/dark)
  const getEffectiveTheme = useCallback((): EffectiveTheme => {
    if (theme === 'system') {
      return getSystemTheme();
    }
    return theme;
  }, [theme]);

  const [effectiveTheme, setEffectiveTheme] = useState<EffectiveTheme>(getEffectiveTheme());

  // Function definitions (before useEffects that use them)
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

  const loadMessages = useCallback(async (conversationId: string) => {
    try {
      const msgs = await agentClient.getMessages(conversationId);
      setMessages(msgs);
    } catch (err) {
      console.error('Failed to load messages:', err);
      setError('Failed to load conversation');
    }
  }, []);

  // Handle responsive breakpoints
  useEffect(() => {
    const handleResize = () => {
      const width = window.innerWidth;
      const newIsMobile = width < 768;
      setIsMobile(newIsMobile);
      setIsTablet(width >= 768 && width < 1024);

      // Auto-open sidebar on desktop, close on mobile
      if (!newIsMobile && !isSidebarOpen) {
        setIsSidebarOpen(true);
      }
    };

    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, [isSidebarOpen]);

  // Update effective theme when theme changes
  useEffect(() => {
    setEffectiveTheme(getEffectiveTheme());
  }, [theme, getEffectiveTheme]);

  // Persist theme changes to localStorage
  useEffect(() => {
    localStorage.setItem('theme', theme);
  }, [theme]);

  // Listen for system theme changes
  useEffect(() => {
    const mediaQuery = window.matchMedia('(prefers-color-scheme: dark)');

    const handleChange = () => {
      // Only update if theme is set to 'system'
      if (theme === 'system') {
        setEffectiveTheme(getSystemTheme());
      }
    };

    mediaQuery.addEventListener('change', handleChange);
    return () => mediaQuery.removeEventListener('change', handleChange);
  }, [theme]);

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
  }, [selectedConversation, loadMessages]); // Include selectedConversation and loadMessages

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

  const handleSendMessage = async () => {
    if (!inputText.trim() || isLoading || !selectedConversation) return;

    const messageContent = inputText.trim();
    setInputText('');
    setIsLoading(true);
    setError(null);

    // Use user1 as the sender (you can make this configurable later)
    const senderId = selectedConversation.user1_id;

    // Optimistically add user message to UI immediately
    // Use a stable temp ID that won't change when we get the real ID from backend
    const tempId = `temp-${Date.now()}`;
    const optimisticUserMessage: MessageResponse & { tempId?: string } = {
      id: tempId,
      tempId: tempId, // Stable key for React rendering
      conversation_id: selectedConversation.id,
      sender_id: senderId,
      content: messageContent,
      sent_at: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, optimisticUserMessage]);

    try {
      const response = await agentClient.sendMessage({
        conversation_id: selectedConversation.id,
        sender_id: senderId,
        content: messageContent,
      });

      // Silently update the optimistic message's ID with the real one from backend
      // Keep tempId stable so React doesn't remount the component
      setMessages((prev) =>
        prev.map((msg) => {
          const msgWithTemp = msg as MessageResponse & { tempId?: string };
          return msgWithTemp.tempId === optimisticUserMessage.tempId
            ? { ...msg, id: response.user_message.id }
            : msg;
        })
      );

      if (response.ai_response) {
        // Add AI response after a brief delay for natural feel
        setTimeout(() => {
          setMessages((prev) => [...prev, response.ai_response!]);
        }, 500);
      }
    } catch (err) {
      console.error('Failed to send message:', err);
      setError('Failed to send message. Please try again.');
      // Remove the optimistic message on error
      setMessages((prev) =>
        prev.filter((msg) => {
          const msgWithTemp = msg as MessageResponse & { tempId?: string };
          return msgWithTemp.tempId !== optimisticUserMessage.tempId;
        })
      );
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

      // Close sidebar on mobile after creating
      if (isMobile) {
        setIsSidebarOpen(false);
      }
    } catch (err) {
      console.error('Failed to create conversation:', err);
      setError('Failed to create new conversation');
    } finally {
      setIsCreatingConversation(false);
    }
  };

  const handleConversationSelect = (conversationId: string) => {
    const conv = conversations.find((c) => c.id === conversationId);
    if (conv) {
      setSelectedConversation(conv);
      // Close sidebar on mobile after selection
      if (isMobile) {
        setIsSidebarOpen(false);
      }
    }
  };

  const toggleSidebar = () => {
    setIsSidebarOpen(!isSidebarOpen);
  };

  const toggleTheme = () => {
    const nextTheme: ThemeMode = theme === 'light' ? 'dark' : theme === 'dark' ? 'system' : 'light';
    setTheme(nextTheme);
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

  // macOS-style Moon icon (for light mode - click to go dark)
  const MoonIcon = () => (
    <svg
      width="16"
      height="16"
      viewBox="0 0 16 16"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      style={{ flexShrink: 0 }}
    >
      <path
        d="M14.5 9.5c-1.4 2.3-4.1 3.8-7.1 3.4-3.6-.5-6.4-3.4-6.8-7C.2 2.7 2.5.1 5.6 0c.3 0 .5.3.4.6-.5 1.1-.5 2.4 0 3.6.8 1.8 2.5 3.1 4.4 3.4 1.2.2 2.3 0 3.3-.5.3-.2.7 0 .7.4.1.3.1.7.1 1z"
        fill="currentColor"
      />
    </svg>
  );

  // macOS-style Sun icon (for dark mode - click to go light/system)
  const SunIcon = () => (
    <svg
      width="16"
      height="16"
      viewBox="0 0 16 16"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      style={{ flexShrink: 0 }}
    >
      <circle cx="8" cy="8" r="3" fill="currentColor" />
      <path
        d="M8 0v2M8 14v2M16 8h-2M2 8H0M13.657 2.343l-1.414 1.414M3.757 12.243l-1.414 1.414M13.657 13.657l-1.414-1.414M3.757 3.757L2.343 2.343"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
      />
    </svg>
  );

  // macOS-style Monitor/Display icon (for system mode)
  const SystemIcon = () => (
    <svg
      width="16"
      height="16"
      viewBox="0 0 16 16"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      style={{ flexShrink: 0 }}
    >
      <rect
        x="1"
        y="2"
        width="14"
        height="9"
        rx="1.5"
        stroke="currentColor"
        strokeWidth="1.5"
        fill="none"
      />
      <path
        d="M6 14h4M8 11v3"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
      />
    </svg>
  );

  // Get responsive styles based on current breakpoint and theme
  const styles = getResponsiveStyles(isMobile, isTablet, isSidebarOpen, effectiveTheme);

  return (
    <div style={styles.container}>
      {/* Backdrop overlay for mobile */}
      {isMobile && isSidebarOpen && (
        <div style={styles.backdrop} onClick={toggleSidebar} />
      )}

      {/* Sidebar */}
      <div style={styles.sidebar}>
        {/* New Chat Button */}
        <button
          onClick={handleCreateConversation}
          style={styles.newChatButton}
          disabled={isCreatingConversation}
        >
          <span style={styles.newChatIcon}>+</span>
          <span>{isCreatingConversation ? 'Creating...' : 'New chat'}</span>
        </button>

        {/* Conversations List */}
        <div style={styles.conversationsList}>
          {conversations.length === 0 && (
            <div style={styles.emptyState}>
              No conversations yet
            </div>
          )}
          {conversations.map((conv) => (
            <button
              key={conv.id}
              onClick={() => handleConversationSelect(conv.id)}
              style={{
                ...styles.conversationItem,
                backgroundColor: selectedConversation?.id === conv.id
                  ? '#343541'
                  : 'transparent',
              }}
            >
              {conv.user1_username || 'User 1'} ↔ {conv.user2_username || 'User 2'}
            </button>
          ))}
        </div>

        {/* Theme Toggle Button */}
        <div style={styles.sidebarFooter}>
          <button onClick={toggleTheme} style={styles.themeToggle}>
            {/* Icon based on current theme */}
            {theme === 'system' ? (
              <SystemIcon />
            ) : effectiveTheme === 'dark' ? (
              <SunIcon />
            ) : (
              <MoonIcon />
            )}

            {/* Text label */}
            <span style={{ marginLeft: '10px' }}>
              {theme === 'system' ? 'System' : theme === 'dark' ? 'Dark' : 'Light'}
            </span>
          </button>
        </div>
      </div>

      {/* Main Chat Area */}
      <div style={styles.mainArea}>
        {/* Hamburger menu button for mobile */}
        {isMobile && (
          <button style={styles.hamburgerButton} onClick={toggleSidebar}>
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <line x1="3" y1="12" x2="21" y2="12"></line>
              <line x1="3" y1="6" x2="21" y2="6"></line>
              <line x1="3" y1="18" x2="21" y2="18"></line>
            </svg>
          </button>
        )}

        {/* Optional Chat Title */}
        {selectedConversation && (
          <div style={styles.chatTitle}>
            <div style={{
              width: '40px',
              height: '40px',
              borderRadius: '50%',
              backgroundColor: '#5cb85c',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              margin: '0 auto',
            }}>
              <svg width="24" height="24" viewBox="0 0 24 24" fill="white">
                <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 3c1.66 0 3 1.34 3 3s-1.34 3-3 3-3-1.34-3-3 1.34-3 3-3zm0 14.2c-2.5 0-4.71-1.28-6-3.22.03-1.99 4-3.08 6-3.08 1.99 0 5.97 1.09 6 3.08-1.29 1.94-3.5 3.22-6 3.22z"/>
              </svg>
            </div>
          </div>
        )}

        {/* Error Banner */}
        {error && (
          <div style={styles.errorBanner}>
            {error}
          </div>
        )}

        {/* Messages Container */}
        <div style={styles.messagesContainer}>
          {!selectedConversation ? (
            <div style={styles.welcomeState}>
              <h2 style={styles.welcomeTitle}>D-AI-TE Demo Chat</h2>
              <p style={styles.welcomeSubtitle}>Select a conversation or create a new one to get started</p>
            </div>
          ) : messages.length === 0 ? (
            <div style={styles.welcomeState}>
              <h2 style={styles.welcomeTitle}>Start a conversation</h2>
              <p style={styles.welcomeSubtitle}>Send a message to begin chatting</p>
            </div>
          ) : (
            messages.map((msg) => {
              const isUser = isUserMessage(msg);
              const msgWithTemp = msg as MessageResponse & { tempId?: string };
              // Use tempId as key if available (for optimistic messages), otherwise use id
              // This prevents React from remounting when ID changes from temp to real
              const stableKey = msgWithTemp.tempId || msg.id;
              return (
                <div
                  key={stableKey}
                  style={{
                    ...styles.messageRow,
                    justifyContent: isUser ? 'flex-end' : 'flex-start',
                    animation: 'fadeInMessage 0.3s ease-in',
                  }}
                >
                  <div style={{
                    ...styles.messageContent,
                    flexDirection: isUser ? 'row-reverse' : 'row',
                  }}>
                    {/* Avatars commented out as requested */}
                    {/* {!isUser && (
                      <div style={styles.avatarContainer}>
                        <div
                          style={{
                            ...styles.avatar,
                            backgroundColor: '#5cb85c',
                          }}
                        >
                          <svg width="20" height="20" viewBox="0 0 24 24" fill="white">
                            <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 3c1.66 0 3 1.34 3 3s-1.34 3-3 3-3-1.34-3-3 1.34-3 3-3zm0 14.2c-2.5 0-4.71-1.28-6-3.22.03-1.99 4-3.08 6-3.08 1.99 0 5.97 1.09 6 3.08-1.29 1.94-3.5 3.22-6 3.22z"/>
                          </svg>
                        </div>
                      </div>
                    )} */}
                    {/* User avatar commented out as requested */}
                    {/* {isUser && (
                      <div style={styles.avatarContainer}>
                        <div style={{...styles.avatar, backgroundColor: '#5436da'}}>
                          User Icon
                        </div>
                      </div>
                    )} */}

                    {/* Message bubble */}
                    <div style={{
                      position: 'relative',
                      maxWidth: isMobile ? '85%' : '70%',
                    }}>
                      <div style={{
                        ...styles.messageBubble,
                        backgroundColor: isUser ? '#007AFF' : (effectiveTheme === 'dark' ? '#3a3a3c' : '#e5e5ea'),
                        color: isUser ? '#ffffff' : (effectiveTheme === 'dark' ? '#ffffff' : '#000000'),
                        borderRadius: '20px',
                      }}>
                        {msg.content}
                      </div>
                      {/* Tail - colored part (::before equivalent) */}
                      <div style={{
                        position: 'absolute',
                        bottom: '0',
                        [isUser ? 'right' : 'left']: '-7px',
                        width: '20px',
                        height: '25px',
                        backgroundColor: isUser ? '#007AFF' : (effectiveTheme === 'dark' ? '#3a3a3c' : '#e5e5ea'),
                        borderBottomLeftRadius: isUser ? '16px 14px' : undefined,
                        borderBottomRightRadius: !isUser ? '16px 14px' : undefined,
                      }} />
                      {/* Tail mask - background colored cutout (::after equivalent) */}
                      <div style={{
                        position: 'absolute',
                        bottom: '0',
                        [isUser ? 'right' : 'left']: '-26px',
                        width: '26px',
                        height: '25px',
                        backgroundColor: effectiveTheme === 'dark' ? darkTheme.pageBackground : lightTheme.pageBackground,
                        borderBottomLeftRadius: isUser ? '10px' : undefined,
                        borderBottomRightRadius: !isUser ? '10px' : undefined,
                      }} />
                    </div>
                  </div>
                </div>
              );
            })
          )}

          {isLoading && (
            <div style={{ ...styles.messageRow, justifyContent: 'flex-start' }}>
              <div style={styles.messageContent}>
                {/* Avatar commented out as requested */}
                {/* <div style={styles.avatarContainer}>
                  <div style={{ ...styles.avatar, backgroundColor: '#5cb85c' }}>
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="white">
                      <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 3c1.66 0 3 1.34 3 3s-1.34 3-3 3-3-1.34-3-3 1.34-3 3-3zm0 14.2c-2.5 0-4.71-1.28-6-3.22.03-1.99 4-3.08 6-3.08 1.99 0 5.97 1.09 6 3.08-1.29 1.94-3.5 3.22-6 3.22z"/>
                    </svg>
                  </div>
                </div> */}
                <div style={{
                  position: 'relative',
                  maxWidth: isMobile ? '85%' : '70%',
                }}>
                  <div style={{
                    ...styles.messageBubble,
                    backgroundColor: effectiveTheme === 'dark' ? '#3a3a3c' : '#e5e5ea',
                    color: effectiveTheme === 'dark' ? '#ffffff' : '#000000',
                    borderRadius: '20px',
                    display: 'flex',
                    gap: '4px',
                    minWidth: '60px',
                  }}>
                    <span style={{ ...styles.typingDot, animationDelay: '0s' }}>•</span>
                    <span style={{ ...styles.typingDot, animationDelay: '0.2s' }}>•</span>
                    <span style={{ ...styles.typingDot, animationDelay: '0.4s' }}>•</span>
                  </div>
                  {/* Tail - colored part */}
                  <div style={{
                    position: 'absolute',
                    bottom: '0',
                    left: '-7px',
                    width: '20px',
                    height: '25px',
                    backgroundColor: effectiveTheme === 'dark' ? '#3a3a3c' : '#e5e5ea',
                    borderBottomRightRadius: '16px 14px',
                  }} />
                  {/* Tail mask */}
                  <div style={{
                    position: 'absolute',
                    bottom: '0',
                    left: '-26px',
                    width: '26px',
                    height: '25px',
                    backgroundColor: effectiveTheme === 'dark' ? darkTheme.pageBackground : lightTheme.pageBackground,
                    borderBottomRightRadius: '10px',
                  }} />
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
              {selectedConversation && selectedConversation.user2_profile_id && (
                <div style={styles.aiPromptButtonContainer}>
                  <AIPromptButton
                    conversationId={selectedConversation.id}
                    profileId={selectedConversation.user2_profile_id}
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
          0%, 80%, 100% {
            transform: translateY(0);
            opacity: 0.4;
          }
          40% {
            transform: translateY(-8px);
            opacity: 1;
          }
        }
      `}</style>
    </div>
  );
}

/**
 * Get responsive styles based on screen size and theme
 * @param isMobile - Whether the screen is mobile sized (< 768px)
 * @param _isTablet - Reserved for future tablet-specific styling
 * @param isSidebarOpen - Whether the sidebar is currently open
 * @param theme - Current theme ('light' or 'dark')
 */
function getResponsiveStyles(
  isMobile: boolean,
  _isTablet: boolean,
  isSidebarOpen: boolean,
  theme: EffectiveTheme
): Record<string, React.CSSProperties> {
  const colors = theme === 'dark' ? darkTheme : lightTheme;

  return {
    container: {
      display: 'flex',
      flexDirection: 'row',
      height: '100vh',
      backgroundColor: colors.pageBackground,
      overflow: 'hidden',
      transition: 'background-color 0.3s ease, color 0.3s ease',
    },

    // Backdrop for mobile overlay
    backdrop: {
      position: 'fixed',
      top: 0,
      left: 0,
      right: 0,
      bottom: 0,
      backgroundColor: 'rgba(0,0,0,0.5)',
      zIndex: 999,
      display: isMobile && isSidebarOpen ? 'block' : 'none',
    },

    // Sidebar styles (always dark)
    sidebar: {
      width: '260px',
      backgroundColor: colors.sidebarBackground,
      padding: '16px',
      display: 'flex',
      flexDirection: 'column',
      borderRight: '1px solid #4e4f60',
      position: isMobile ? 'fixed' : 'relative',
      top: 0,
      left: 0,
      height: '100vh',
      transform: isMobile && !isSidebarOpen ? 'translateX(-100%)' : 'translateX(0)',
      transition: 'transform 0.3s ease-in-out',
      zIndex: 1000,
      overflowY: 'auto',
    } as React.CSSProperties,

    newChatButton: {
      width: '100%',
      padding: '12px 16px',
      backgroundColor: 'transparent',
      border: '1px solid rgba(255,255,255,0.2)',
      borderRadius: '8px',
      color: 'white',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      gap: '12px',
      cursor: 'pointer',
      marginBottom: '16px',
      fontSize: '14px',
      fontWeight: '500',
      transition: 'background-color 0.2s',
      flexShrink: 0,
      WebkitTapHighlightColor: 'transparent',
    } as React.CSSProperties,

    newChatIcon: {
      fontSize: '20px',
      fontWeight: '300',
    },

    conversationsList: {
      flex: 1,
      overflowY: 'auto',
      display: 'flex',
      flexDirection: 'column',
      gap: '4px',
    },

    emptyState: {
      color: '#8e8ea0',
      fontSize: '14px',
      padding: '20px 16px',
      textAlign: 'center',
    },

    conversationItem: {
      width: '100%',
      padding: '12px 16px',
      borderRadius: '8px',
      cursor: 'pointer',
      color: '#ececf1',
      fontSize: '14px',
      whiteSpace: 'nowrap',
      overflow: 'hidden',
      textOverflow: 'ellipsis',
      border: 'none',
      textAlign: 'left',
      transition: 'background-color 0.2s',
      WebkitTapHighlightColor: 'transparent',
    } as React.CSSProperties,

    // Sidebar footer with theme toggle
    sidebarFooter: {
      marginTop: 'auto',
      paddingTop: '16px',
      borderTop: '1px solid #4e4f60',
      flexShrink: 0,
    } as React.CSSProperties,

    themeToggle: {
      width: '100%',
      padding: '12px 16px',
      backgroundColor: 'transparent',
      border: '1px solid rgba(255,255,255,0.2)',
      borderRadius: '8px',
      color: '#ececf1',
      fontSize: '14px',
      cursor: 'pointer',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'flex-start',
      transition: 'background-color 0.2s ease',
      WebkitTapHighlightColor: 'transparent',
    } as React.CSSProperties,

    // Main area styles
    mainArea: {
      flex: 1,
      display: 'flex',
      flexDirection: 'column',
      overflow: 'hidden',
      position: 'relative',
      backgroundColor: colors.pageBackground,
      transition: 'background-color 0.3s ease',
    },

    hamburgerButton: {
      position: 'absolute',
      top: '16px',
      left: '16px',
      width: '40px',
      height: '40px',
      backgroundColor: colors.hamburgerBg,
      border: `1px solid ${colors.hamburgerBorder}`,
      borderRadius: '8px',
      display: isMobile ? 'flex' : 'none',
      alignItems: 'center',
      justifyContent: 'center',
      cursor: 'pointer',
      zIndex: 100,
      color: colors.hamburgerColor,
      WebkitTapHighlightColor: 'transparent',
      transition: 'background-color 0.3s ease, border-color 0.3s ease',
    } as React.CSSProperties,

    chatTitle: {
      padding: '16px 24px',
      borderBottom: `1px solid ${colors.border}`,
      backgroundColor: colors.chatTitleBg,
      fontSize: '16px',
      fontWeight: '600',
      color: colors.chatTitleText,
      flexShrink: 0,
      paddingLeft: isMobile ? '64px' : '24px',
      transition: 'background-color 0.3s ease, color 0.3s ease, border-color 0.3s ease',
    },

    errorBanner: {
      backgroundColor: colors.errorBg,
      color: colors.errorText,
      padding: isMobile ? '10px 12px' : '12px 20px',
      fontSize: isMobile ? '13px' : '14px',
      textAlign: 'center',
      borderBottom: `1px solid ${colors.errorBg}`,
      flexShrink: 0,
      transition: 'background-color 0.3s ease, color 0.3s ease',
    },

    welcomeState: {
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
      height: '100%',
      padding: '40px 20px',
      textAlign: 'center',
    },

    welcomeTitle: {
      fontSize: isMobile ? '24px' : '28px',
      fontWeight: '600',
      color: colors.welcomeTitle,
      marginBottom: '12px',
      transition: 'color 0.3s ease',
    },

    welcomeSubtitle: {
      fontSize: isMobile ? '14px' : '16px',
      color: colors.welcomeSubtitle,
      transition: 'color 0.3s ease',
    },

    messagesContainer: {
      flex: 1,
      overflowY: 'auto',
      display: 'flex',
      flexDirection: 'column',
      WebkitOverflowScrolling: 'touch',
    },

    messageRow: {
      width: '100%',
      padding: isMobile ? '2px 0' : '3px 0',
      display: 'flex',
      transition: 'border-color 0.3s ease',
    },

    messageContent: {
      display: 'flex',
      gap: isMobile ? '6px' : '8px',
      alignItems: 'flex-end',
      padding: isMobile ? '0 12px' : '0 20px',
    },

    avatarContainer: {
      flexShrink: 0,
    },

    avatar: {
      width: isMobile ? '28px' : '32px',
      height: isMobile ? '28px' : '32px',
      borderRadius: '50%',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      fontSize: isMobile ? '14px' : '16px',
      flexShrink: 0,
    },

    messageBubble: {
      padding: isMobile ? '8px 12px' : '10px 15px',
      fontSize: isMobile ? '16px' : '17px',
      lineHeight: '1.35',
      wordWrap: 'break-word',
      wordBreak: 'break-word',
      overflowWrap: 'break-word',
      maxWidth: '100%',
      transition: 'background-color 0.3s ease, color 0.3s ease',
    },

    loadingText: {
      flex: 1,
      fontSize: isMobile ? '15px' : '16px',
      lineHeight: '1.6',
      color: colors.loadingText,
      paddingTop: isMobile ? '4px' : '8px',
      display: 'flex',
      gap: '4px',
      transition: 'color 0.3s ease',
    },

    typingDot: {
      display: 'inline-block',
      animation: 'typingBounce 1.4s infinite ease-in-out',
      opacity: 0.4,
    },

    inputArea: {
      borderTop: `1px solid ${colors.border}`,
      backgroundColor: colors.inputBackground,
      padding: isMobile ? '12px 0' : '16px 0',
      display: 'flex',
      justifyContent: 'center',
      flexShrink: 0,
      transition: 'background-color 0.3s ease, border-color 0.3s ease',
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
      border: `1px solid ${colors.inputBorder}`,
      borderRadius: isMobile ? '6px' : '8px',
      fontSize: '16px',
      outline: 'none',
      backgroundColor: colors.inputBackground,
      color: colors.inputText,
      transition: 'border-color 0.3s ease, box-shadow 0.2s, background-color 0.3s ease, color 0.3s ease',
      minHeight: isMobile ? '44px' : 'auto',
      WebkitTapHighlightColor: 'transparent',
    } as React.CSSProperties,

    sendButton: {
      position: 'absolute',
      right: isMobile ? '6px' : '8px',
      width: isMobile ? '36px' : '32px',
      height: isMobile ? '36px' : '32px',
      backgroundColor: colors.sendButton,
      color: colors.sendButtonText,
      border: 'none',
      borderRadius: '6px',
      cursor: 'pointer',
      fontSize: '18px',
      fontWeight: '600',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      transition: 'background-color 0.3s ease, opacity 0.2s',
      padding: 0,
      WebkitTapHighlightColor: 'transparent',
      touchAction: 'manipulation',
    },
  };
}
