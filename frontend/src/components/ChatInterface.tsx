/**
 * Main chat interface component for D-AI-TE demo.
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

  return (
    <div style={styles.container}>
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

      <div style={styles.chatArea}>
        <div style={styles.messagesContainer}>
          {error && (
            <div style={styles.errorMessage}>
              {error}
            </div>
          )}
          {messages.map((msg) => (
            <div
              key={msg.id}
              style={{
                ...styles.message,
                alignSelf: msg.sender_id === selectedConversation?.user1_id ? 'flex-end' : 'flex-start',
                backgroundColor: msg.sender_id === selectedConversation?.user1_id ? '#007bff' : '#e9ecef',
                color: msg.sender_id === selectedConversation?.user1_id ? 'white' : 'black',
              }}
            >
              {msg.content}
            </div>
          ))}
          {isLoading && (
            <div style={{ ...styles.message, ...styles.loadingMessage }}>
              Alex is typing...
            </div>
          )}
        </div>

        <div style={styles.inputArea}>
          {selectedConversation && (
            <AIPromptButton
              conversationId={selectedConversation.id}
              profileId={`profile-${selectedConversation.user2_id.split('-')[1]}`}
            />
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
            placeholder={selectedConversation ? "Type a message..." : "Select or create a conversation"}
            style={styles.input}
            disabled={isLoading || !selectedConversation}
            autoFocus={!!selectedConversation}
          />
          <button
            onClick={handleSendMessage}
            style={{
              ...styles.sendButton,
              opacity: isLoading || !selectedConversation ? 0.5 : 1,
              cursor: isLoading || !selectedConversation ? 'not-allowed' : 'pointer',
            }}
            disabled={isLoading || !selectedConversation}
          >
            {isLoading ? 'Sending...' : 'Send'}
          </button>
        </div>
      </div>
    </div>
  );
}

const styles: Record<string, React.CSSProperties> = {
  container: {
    display: 'flex',
    flexDirection: 'column',
    height: '100vh',
    maxWidth: '800px',
    margin: '0 auto',
    backgroundColor: 'white',
    boxShadow: '0 0 10px rgba(0,0,0,0.1)',
  },
  header: {
    padding: '20px',
    borderBottom: '1px solid #dee2e6',
    backgroundColor: '#f8f9fa',
  },
  title: {
    fontSize: '24px',
    fontWeight: 'bold',
    marginBottom: '5px',
  },
  subtitle: {
    fontSize: '14px',
    color: '#6c757d',
    marginTop: '10px',
  },
  conversationSelector: {
    display: 'flex',
    gap: '10px',
    marginTop: '15px',
    alignItems: 'center',
  },
  select: {
    flex: 1,
    padding: '8px 12px',
    border: '1px solid #ced4da',
    borderRadius: '6px',
    fontSize: '14px',
    backgroundColor: 'white',
    cursor: 'pointer',
  },
  newConvButton: {
    padding: '8px 16px',
    backgroundColor: '#28a745',
    color: 'white',
    border: 'none',
    borderRadius: '6px',
    cursor: 'pointer',
    fontSize: '14px',
    fontWeight: '500',
    whiteSpace: 'nowrap',
  },
  chatArea: {
    flex: 1,
    display: 'flex',
    flexDirection: 'column',
    overflow: 'hidden',
  },
  messagesContainer: {
    flex: 1,
    padding: '20px',
    overflowY: 'auto',
    display: 'flex',
    flexDirection: 'column',
    gap: '10px',
  },
  message: {
    maxWidth: '70%',
    padding: '10px 15px',
    borderRadius: '18px',
    wordWrap: 'break-word',
  },
  inputArea: {
    display: 'flex',
    gap: '10px',
    padding: '15px',
    borderTop: '1px solid #dee2e6',
    backgroundColor: '#f8f9fa',
  },
  input: {
    flex: 1,
    padding: '10px 15px',
    border: '1px solid #ced4da',
    borderRadius: '20px',
    fontSize: '14px',
    outline: 'none',
  } as React.CSSProperties,
  sendButton: {
    padding: '10px 20px',
    backgroundColor: '#007bff',
    color: 'white',
    border: 'none',
    borderRadius: '20px',
    cursor: 'pointer',
    fontSize: '14px',
    fontWeight: '500',
  },
  errorMessage: {
    backgroundColor: '#f8d7da',
    color: '#721c24',
    padding: '12px',
    borderRadius: '8px',
    marginBottom: '10px',
    textAlign: 'center',
  },
  loadingMessage: {
    alignSelf: 'flex-start',
    backgroundColor: '#f0f0f0',
    color: '#888',
    fontStyle: 'italic',
  },
};
