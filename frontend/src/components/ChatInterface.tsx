/**
 * Main chat interface component for D-AI-TE demo.
 */

import { useEffect, useState } from 'react';
import { agentClient } from '../services/agentClient';
import type { MessageResponse } from '../types';
import AIPromptButton from './AIPromptButton';

const CONVERSATION_ID = 'conv-001';
const USER_ID = 'user-001';

export default function ChatInterface() {
  const [messages, setMessages] = useState<MessageResponse[]>([]);
  const [inputText, setInputText] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Load messages on mount
  useEffect(() => {
    loadMessages();
  }, []);

  const loadMessages = async () => {
    try {
      const msgs = await agentClient.getMessages(CONVERSATION_ID);
      setMessages(msgs);
    } catch (err) {
      console.error('Failed to load messages:', err);
      setError('Failed to load conversation');
    }
  };

  const handleSendMessage = async () => {
    if (!inputText.trim() || isLoading) return;

    const messageContent = inputText.trim();
    setInputText('');
    setIsLoading(true);
    setError(null);

    try {
      const response = await agentClient.sendMessage({
        conversation_id: CONVERSATION_ID,
        sender_id: USER_ID,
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

  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <h1 style={styles.title}>D-AI-TE Demo Chat</h1>
        <p style={styles.subtitle}>Chat with Alex (powered by GPT-5)</p>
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
                alignSelf: msg.sender_id === USER_ID ? 'flex-end' : 'flex-start',
                backgroundColor: msg.sender_id === USER_ID ? '#007bff' : '#e9ecef',
                color: msg.sender_id === USER_ID ? 'white' : 'black',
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
          <AIPromptButton conversationId={CONVERSATION_ID} profileId="profile-002" />
          <input
            type="text"
            value={inputText}
            onChange={(e) => setInputText(e.target.value)}
            onKeyPress={(e) => e.key === 'Enter' && !isLoading && handleSendMessage()}
            placeholder="Type a message..."
            style={styles.input}
            disabled={isLoading}
          />
          <button
            onClick={handleSendMessage}
            style={{
              ...styles.sendButton,
              opacity: isLoading ? 0.5 : 1,
              cursor: isLoading ? 'not-allowed' : 'pointer',
            }}
            disabled={isLoading}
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
  },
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
