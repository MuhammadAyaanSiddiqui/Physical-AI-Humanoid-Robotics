/**
 * Chat Management Hook
 * Handles message sending, loading history, and chat state
 */

import { useState, useEffect } from 'react';
import { apiClient } from '../utils/apiClient';

export function useChat(sessionId) {
  const [messages, setMessages] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  // Load chat history on mount or when sessionId changes
  useEffect(() => {
    if (!sessionId) return;

    async function loadHistory() {
      try {
        const { messages: historyMessages } = await apiClient.getChatHistory(sessionId);
        setMessages(historyMessages);
        console.log('[ChatbotWidget] Loaded chat history:', historyMessages.length, 'messages');
      } catch (err) {
        console.error('[ChatbotWidget] Failed to load chat history:', err);
        // Don't set error for history load failure - just start with empty history
      }
    }

    loadHistory();
  }, [sessionId]);

  const sendMessage = async (question, mode, selectedText = null) => {
    if (!sessionId || !question.trim()) {
      console.warn('[ChatbotWidget] Cannot send message: missing sessionId or question');
      return;
    }

    // Validate selected_text mode
    if (mode === 'selected_text' && !selectedText) {
      setError('Please select text on the page before asking a question in Selected Text mode.');
      return;
    }

    // Add user message to UI immediately (optimistic update)
    const userMessage = {
      role: 'user',
      content: question,
      mode,
      selected_text: selectedText,
      created_at: new Date().toISOString(),
    };
    setMessages(prev => [...prev, userMessage]);
    setError(null);
    setIsLoading(true);

    try {
      console.log('[ChatbotWidget] Sending message:', { question, mode, hasSelectedText: !!selectedText });

      const response = await apiClient.sendMessage(
        sessionId,
        question,
        mode,
        selectedText
      );

      console.log('[ChatbotWidget] Received response:', response);

      // Add assistant response
      setMessages(prev => [...prev, response]);
    } catch (err) {
      console.error('[ChatbotWidget] Failed to send message:', err);
      setError(err.message);
      // Remove optimistic user message on error
      setMessages(prev => prev.slice(0, -1));
    } finally {
      setIsLoading(false);
    }
  };

  const clearMessages = () => {
    setMessages([]);
    setError(null);
  };

  return {
    messages,
    isLoading,
    error,
    sendMessage,
    clearMessages,
  };
}
