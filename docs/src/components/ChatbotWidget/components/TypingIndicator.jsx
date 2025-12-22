/**
 * Typing Indicator Component
 * Animated loading indicator shown while waiting for response
 */

import React from 'react';
import styles from '../ChatbotWidget.module.css';

export function TypingIndicator() {
  return (
    <div className={styles.typingIndicator}>
      <span></span>
      <span></span>
      <span></span>
    </div>
  );
}
