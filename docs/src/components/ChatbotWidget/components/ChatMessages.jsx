/**
 * Chat Messages List Component
 * Container for all messages with auto-scroll
 */

import React, { useEffect, useRef } from 'react';
import { ChatMessage } from './ChatMessage';
import { TypingIndicator } from './TypingIndicator';
import styles from '../ChatbotWidget.module.css';

export function ChatMessages({ messages, isLoading }) {
  const messagesEndRef = useRef(null);

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  return (
    <div className={styles.messagesContainer}>
      {messages.length === 0 && (
        <div className={styles.emptyState}>
          <p>👋 Hi! I can help you understand the book content.</p>
          <p>Try asking: "What is ROS2?" or "How do I install Isaac Sim?"</p>
        </div>
      )}

      {messages.map((message, index) => (
        <ChatMessage key={index} message={message} />
      ))}

      {isLoading && <TypingIndicator />}

      <div ref={messagesEndRef} />
    </div>
  );
}
