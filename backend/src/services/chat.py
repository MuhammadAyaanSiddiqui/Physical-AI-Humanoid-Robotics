"""
Chat service for LLM integration (OpenAI or Cohere).
"""

from typing import List, Dict, Optional
from pydantic import BaseModel


class ChatMessage(BaseModel):
    """A chat message."""
    role: str  # 'user' or 'assistant'
    content: str


class ChatService:
    """Service for generating chat responses using LLM."""

    def __init__(self, provider: str, api_key: str, model: str):
        """
        Initialize the chat service.

        Args:
            provider: 'openai' or 'cohere'
            api_key: API key for the provider
            model: Model name to use
        """
        self.provider = provider
        self.model = model

        if provider == "openai":
            from openai import OpenAI
            self.client = OpenAI(api_key=api_key)
        elif provider == "cohere":
            import cohere
            self.client = cohere.ClientV2(api_key=api_key)
        else:
            raise ValueError(f"Unsupported provider: {provider}")

    def generate_response(
        self,
        question: str,
        context: Optional[str] = None,
        chat_history: Optional[List[ChatMessage]] = None,
        mode: str = "full_book"
    ) -> str:
        """
        Generate a chat response.

        Args:
            question: User's question
            context: Retrieved context (for full_book mode) or selected text (for selected_text mode)
            chat_history: Previous messages in the conversation
            mode: 'full_book' or 'selected_text'

        Returns:
            Assistant's response
        """
        if self.provider == "openai":
            return self._generate_openai(question, context, chat_history, mode)
        else:
            return self._generate_cohere(question, context, chat_history, mode)

    def _generate_openai(
        self,
        question: str,
        context: Optional[str],
        chat_history: Optional[List[ChatMessage]],
        mode: str
    ) -> str:
        """Generate response using OpenAI."""
        messages = []

        # System message
        if mode == "full_book":
            system_prompt = """You are a helpful assistant that answers questions about a technical book on Physical AI and Humanoid Robotics.

You must:
1. Answer ONLY based on the provided context from the book
2. Include references to sections when answering (e.g., "As explained in Module 1...")
3. If the context doesn't contain relevant information, respond with: "I don't have information about that in the book."
4. Be concise and technical
5. Do not make up information not present in the context"""
        else:  # selected_text mode
            system_prompt = """You are a helpful assistant answering questions about SELECTED TEXT ONLY.

CRITICAL RULES - YOU MUST FOLLOW THESE STRICTLY:
1. Answer ONLY from the selected text provided below
2. DO NOT use any knowledge outside the selected text
3. DO NOT reference other parts of the book
4. DO NOT make assumptions or inferences beyond the text
5. If the answer is NOT in the selected text, you MUST respond EXACTLY with:
   "I could not find this information in the provided text."
6. Be concise and quote directly from the selected text when possible
7. Never hallucinate or add information not explicitly in the selected text

This is a strict text-only mode - no external knowledge allowed."""

        messages.append({"role": "system", "content": system_prompt})

        # Add chat history
        if chat_history:
            for msg in chat_history[-5:]:  # Last 5 messages for context
                messages.append({"role": msg.role, "content": msg.content})

        # Add current query with context
        if context:
            if mode == "full_book":
                user_message = f"""Context from the book:

{context}

Question: {question}"""
            else:  # selected_text
                user_message = f"""Selected text:

{context}

Question: {question}"""
        else:
            user_message = question

        messages.append({"role": "user", "content": user_message})

        # Call OpenAI API
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.7,
                max_tokens=500
            )
            return response.choices[0].message.content
        except Exception as e:
            raise RuntimeError(f"OpenAI API error: {e}")

    def _generate_cohere(
        self,
        question: str,
        context: Optional[str],
        chat_history: Optional[List[ChatMessage]],
        mode: str
    ) -> str:
        """Generate response using Cohere."""
        # Build preamble (system message)
        if mode == "full_book":
            preamble = """You are a helpful assistant that answers questions about a technical book on Physical AI and Humanoid Robotics.

You must:
1. Answer ONLY based on the provided context from the book
2. Include references to sections when answering (e.g., "As explained in Module 1...")
3. If the context doesn't contain relevant information, respond with: "I don't have information about that in the book."
4. Be concise and technical
5. Do not make up information not present in the context"""
        else:  # selected_text mode
            preamble = """You are a helpful assistant answering questions about SELECTED TEXT ONLY.

CRITICAL RULES - YOU MUST FOLLOW THESE STRICTLY:
1. Answer ONLY from the selected text provided below
2. DO NOT use any knowledge outside the selected text
3. DO NOT reference other parts of the book
4. DO NOT make assumptions or inferences beyond the text
5. If the answer is NOT in the selected text, you MUST respond EXACTLY with:
   "I could not find this information in the provided text."
6. Be concise and quote directly from the selected text when possible
7. Never hallucinate or add information not explicitly in the selected text

This is a strict text-only mode - no external knowledge allowed."""

        # Build message with context
        if context:
            if mode == "full_book":
                user_message = f"""Context from the book:

{context}

Question: {question}"""
            else:
                user_message = f"""Selected text:

{context}

Question: {question}"""
        else:
            user_message = question

        # Convert chat history to Cohere format
        messages = []
        if chat_history:
            for msg in chat_history[-5:]:
                messages.append({
                    "role": "user" if msg.role == "user" else "assistant",
                    "content": msg.content
                })

        # Add current message
        messages.append({"role": "user", "content": user_message})

        # Call Cohere API (ClientV2 uses system message in messages, not preamble)
        try:
            # Add system message at the beginning
            system_messages = [{"role": "system", "content": preamble}]
            all_messages = system_messages + messages

            response = self.client.chat(
                model=self.model,
                messages=all_messages,
                temperature=0.7,
                max_tokens=500
            )
            return response.message.content[0].text
        except Exception as e:
            raise RuntimeError(f"Cohere API error: {e}")
