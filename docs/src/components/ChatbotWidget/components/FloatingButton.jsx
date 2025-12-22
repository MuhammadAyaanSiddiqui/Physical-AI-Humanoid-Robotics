/**
 * Floating Button Component
 * Trigger button that opens the chat window
 */

import React from 'react';
import styles from '../ChatbotWidget.module.css';

export function FloatingButton({ onClick, hasUnread }) {
  return (
    <button
      className={styles.floatingButton}
      onClick={onClick}
      aria-label="Open chatbot"
      title="Open Book Assistant"
    >
      <svg width="24" height="24" viewBox="0 0 24 24" fill="currentColor">
        <path d="M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2z"/>
      </svg>
      {hasUnread && <span className={styles.unreadBadge} />}
    </button>
  );
}
