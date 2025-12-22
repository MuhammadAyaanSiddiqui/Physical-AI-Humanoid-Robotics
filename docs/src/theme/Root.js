/**
 * Root Component
 * Wraps the entire Docusaurus app to add global components
 *
 * This is a Docusaurus theme wrapper that allows us to inject
 * the chatbot widget on all pages
 */

import React from 'react';
import ChatbotWidget from '@site/src/components/ChatbotWidget';

export default function Root({ children }) {
  return (
    <>
      {children}
      <ChatbotWidget />
    </>
  );
}
