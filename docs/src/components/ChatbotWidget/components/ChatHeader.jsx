/**
 * Chat Header Component
 * Header with mode toggle and close button
 */

import React from 'react';
import styles from '../ChatbotWidget.module.css';

export function ChatHeader({ mode, onModeChange, onClose }) {
  return (
    <div className={styles.chatHeader}>
      <div className={styles.headerTitle}>
        <span>📚 Book Assistant</span>
      </div>

      <div className={styles.modeToggle}>
        <button
          className={mode === 'full_book' ? styles.modeActive : ''}
          onClick={() => onModeChange('full_book')}
          title="Search entire book"
        >
          Full Book
        </button>
        <button
          className={mode === 'selected_text' ? styles.modeActive : ''}
          onClick={() => onModeChange('selected_text')}
          title="Ask about selected text only"
        >
          Selected Text
        </button>
      </div>

      <button
        className={styles.closeButton}
        onClick={onClose}
        aria-label="Close chatbot"
        title="Close"
      >
        ×
      </button>
    </div>
  );
}
