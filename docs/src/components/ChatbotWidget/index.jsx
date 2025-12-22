/**
 * Chatbot Widget
 * Main component that integrates all chatbot functionality
 */

import React, { useState } from 'react';
import { useChatSession } from './hooks/useChatSession';
import { useChat } from './hooks/useChat';
import { FloatingButton } from './components/FloatingButton';
import { ChatHeader } from './components/ChatHeader';
import { ChatMessages } from './components/ChatMessages';
import { ChatInput } from './components/ChatInput';
import styles from './ChatbotWidget.module.css';

export default function ChatbotWidget() {
  const [isOpen, setIsOpen] = useState(false);
  const [mode, setMode] = useState('full_book');

  // Session management
  const { sessionId, loading: sessionLoading, error: sessionError } = useChatSession();

  // Chat management
  const { messages, isLoading, error, sendMessage } = useChat(sessionId);

  const handleSendMessage = (question) => {
    // Get selected text if in selected_text mode
    const selectedText = mode === 'selected_text'
      ? window.getSelection().toString().trim()
      : null;

    sendMessage(question, mode, selectedText);
  };

  // Don't render anything while session is loading
  if (sessionLoading) {
    return null;
  }

  // Show error if session failed to initialize
  if (sessionError) {
    console.error('[ChatbotWidget] Session error:', sessionError);
    return null;
  }

  return (
    <>
      {/* Floating button - shown when chat is closed */}
      {!isOpen && (
        <FloatingButton
          onClick={() => setIsOpen(true)}
          hasUnread={false}
        />
      )}

      {/* Chat window - shown when chat is open */}
      {isOpen && (
        <div className={styles.chatWindow}>
          <ChatHeader
            mode={mode}
            onModeChange={setMode}
            onClose={() => setIsOpen(false)}
          />

          <ChatMessages
            messages={messages}
            isLoading={isLoading}
          />

          {error && (
            <div className={styles.errorMessage}>
              ⚠️ {error}
            </div>
          )}

          <ChatInput
            onSend={handleSendMessage}
            isLoading={isLoading}
            mode={mode}
          />
        </div>
      )}
    </>
  );
}
