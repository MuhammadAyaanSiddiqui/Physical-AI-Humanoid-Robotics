/**
 * Chat Message Component
 * Individual message display with citations
 */

import React from 'react';
import styles from '../ChatbotWidget.module.css';

export function ChatMessage({ message }) {
  const isUser = message.role === 'user';

  return (
    <div className={isUser ? styles.userMessage : styles.assistantMessage}>
      <div className={styles.messageContent}>
        {message.content}
      </div>

      {message.citations && message.citations.length > 0 && (
        <div className={styles.citations}>
          <strong>Sources:</strong>
          {message.citations.map((citation, index) => (
            <a
              key={index}
              href={citation.url}
              className={styles.citationLink}
              title={`${citation.file} - ${citation.section}`}
            >
              📄 {citation.section}
            </a>
          ))}
        </div>
      )}
    </div>
  );
}
