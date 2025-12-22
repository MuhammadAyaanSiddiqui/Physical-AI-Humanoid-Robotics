/**
 * API Client for RAG Chatbot Backend
 * Handles all HTTP requests to the FastAPI backend
 */

const API_BASE_URL = 'http://localhost:8000';

export const apiClient = {
  /**
   * Create a new chat session
   * @returns {Promise<{session_id: string, created_at: string}>}
   */
  async createSession() {
    const response = await fetch(`${API_BASE_URL}/api/v1/session`, {
      method: 'POST',
    });

    if (!response.ok) {
      throw new Error('Failed to create session');
    }

    return response.json();
  },

  /**
   * Send a chat message
   * @param {string} sessionId - Session UUID
   * @param {string} question - User's question
   * @param {string} mode - 'full_book' or 'selected_text'
   * @param {string|null} selectedText - Selected text (required for selected_text mode)
   * @returns {Promise<{message_id: string, role: string, content: string, citations: Array|null, created_at: string}>}
   */
  async sendMessage(sessionId, question, mode, selectedText = null) {
    const response = await fetch(`${API_BASE_URL}/api/v1/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        session_id: sessionId,
        question,
        mode,
        selected_text: selectedText,
      }),
    });

    if (!response.ok) {
      if (response.status === 429) {
        throw new Error('Rate limit exceeded. Please wait before sending more messages.');
      }
      if (response.status === 400) {
        const error = await response.json();
        throw new Error(error.detail || 'Bad request');
      }
      throw new Error('Failed to send message');
    }

    return response.json();
  },

  /**
   * Get chat history for a session
   * @param {string} sessionId - Session UUID
   * @param {number} limit - Maximum number of messages to retrieve
   * @param {number} offset - Number of messages to skip
   * @returns {Promise<{messages: Array, total_count: number}>}
   */
  async getChatHistory(sessionId, limit = 50, offset = 0) {
    const response = await fetch(
      `${API_BASE_URL}/api/v1/chat/history/${sessionId}?limit=${limit}&offset=${offset}`
    );

    if (!response.ok) {
      throw new Error('Failed to fetch chat history');
    }

    return response.json();
  },

  /**
   * Health check
   * @returns {Promise<{status: string, dependencies: object}>}
   */
  async healthCheck() {
    const response = await fetch(`${API_BASE_URL}/api/v1/health`);

    if (!response.ok) {
      throw new Error('Health check failed');
    }

    return response.json();
  },
};
