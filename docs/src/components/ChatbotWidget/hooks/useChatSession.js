/**
 * Session Management Hook
 * Handles session creation, persistence, and validation
 */

import { useState, useEffect } from 'react';
import { apiClient } from '../utils/apiClient';

const SESSION_STORAGE_KEY = 'chatbot_session_id';

export function useChatSession() {
  const [sessionId, setSessionId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    async function initializeSession() {
      try {
        // Try to restore session from localStorage
        const storedSessionId = localStorage.getItem(SESSION_STORAGE_KEY);

        if (storedSessionId) {
          // Verify session is still valid by fetching history
          try {
            await apiClient.getChatHistory(storedSessionId);
            setSessionId(storedSessionId);
            console.log('[ChatbotWidget] Restored session:', storedSessionId);
          } catch (error) {
            // Session invalid, create new one
            console.log('[ChatbotWidget] Session invalid, creating new session');
            localStorage.removeItem(SESSION_STORAGE_KEY);
            const newSession = await createNewSession();
            setSessionId(newSession);
          }
        } else {
          // No stored session, create new one
          console.log('[ChatbotWidget] No stored session, creating new session');
          const newSession = await createNewSession();
          setSessionId(newSession);
        }
      } catch (error) {
        console.error('[ChatbotWidget] Failed to initialize session:', error);
        setError(error.message);
      } finally {
        setLoading(false);
      }
    }

    async function createNewSession() {
      const { session_id } = await apiClient.createSession();
      localStorage.setItem(SESSION_STORAGE_KEY, session_id);
      console.log('[ChatbotWidget] Created new session:', session_id);
      return session_id;
    }

    initializeSession();
  }, []);

  const resetSession = async () => {
    try {
      setLoading(true);
      localStorage.removeItem(SESSION_STORAGE_KEY);
      const { session_id } = await apiClient.createSession();
      localStorage.setItem(SESSION_STORAGE_KEY, session_id);
      setSessionId(session_id);
      console.log('[ChatbotWidget] Reset session:', session_id);
    } catch (error) {
      console.error('[ChatbotWidget] Failed to reset session:', error);
      setError(error.message);
    } finally {
      setLoading(false);
    }
  };

  return {
    sessionId,
    loading,
    error,
    resetSession,
  };
}
