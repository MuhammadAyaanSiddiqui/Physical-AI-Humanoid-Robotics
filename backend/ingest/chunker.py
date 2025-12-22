"""
Text chunker for splitting documents into semantically meaningful segments.
Uses sentence-based chunking with configurable size and overlap.
"""

import re
import tiktoken
from typing import List


class TextChunk:
    """Represents a chunk of text with metadata."""

    def __init__(self, text: str, start_index: int, end_index: int):
        self.text = text
        self.start_index = start_index
        self.end_index = end_index
        self.token_count = 0

    def __repr__(self):
        return f"TextChunk(length={len(self.text)}, tokens={self.token_count})"


class SemanticChunker:
    """
    Chunks text using sentence boundaries with token-based size limits.
    Preserves code blocks, tables, and lists intact.
    """

    def __init__(
        self,
        chunk_size: int = 512,
        chunk_overlap: int = 50,
        model_name: str = "gpt-4"
    ):
        """
        Initialize the chunker.

        Args:
            chunk_size: Target chunk size in tokens
            chunk_overlap: Number of tokens to overlap between chunks
            model_name: Model name for tiktoken encoding
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.encoding = tiktoken.encoding_for_model(model_name)

    def chunk_text(self, text: str) -> List[TextChunk]:
        """
        Chunk text into semantically meaningful segments.

        Args:
            text: Input text to chunk

        Returns:
            List of TextChunk objects
        """
        if not text.strip():
            return []

        # First, extract and preserve code blocks and tables
        preserved_blocks, text_with_placeholders = self._extract_preserved_blocks(text)

        # Split into sentences
        sentences = self._split_sentences(text_with_placeholders)

        # Group sentences into chunks
        chunks = self._group_sentences_into_chunks(sentences)

        # Restore preserved blocks
        final_chunks = self._restore_preserved_blocks(chunks, preserved_blocks)

        return final_chunks

    def _extract_preserved_blocks(self, text: str) -> tuple[dict, str]:
        """
        Extract code blocks and tables that should not be split.

        Returns:
            Tuple of (preserved_blocks dict, text with placeholders)
        """
        preserved_blocks = {}
        placeholder_id = 0

        # Extract code blocks (```...```)
        def replace_code_block(match):
            nonlocal placeholder_id
            placeholder = f"__CODE_BLOCK_{placeholder_id}__"
            preserved_blocks[placeholder] = match.group(0)
            placeholder_id += 1
            return placeholder

        text_with_placeholders = re.sub(
            r'```[\s\S]*?```',
            replace_code_block,
            text
        )

        # Extract markdown tables (lines starting with |)
        def replace_table(match):
            nonlocal placeholder_id
            placeholder = f"__TABLE_{placeholder_id}__"
            preserved_blocks[placeholder] = match.group(0)
            placeholder_id += 1
            return placeholder

        text_with_placeholders = re.sub(
            r'(?:^\|.+\|$\n?)+',
            replace_table,
            text_with_placeholders,
            flags=re.MULTILINE
        )

        return preserved_blocks, text_with_placeholders

    def _split_sentences(self, text: str) -> List[str]:
        """
        Split text into sentences using regex.

        Args:
            text: Input text

        Returns:
            List of sentences
        """
        # Split on sentence endings: . ! ?
        # But preserve decimals (e.g., 3.14) and abbreviations (e.g., Dr., Mr.)
        sentence_pattern = r'(?<!\w\.\w.)(?<![A-Z][a-z]\.)(?<=\.|\?|\!)\s+'
        sentences = re.split(sentence_pattern, text)

        # Filter out empty sentences
        sentences = [s.strip() for s in sentences if s.strip()]

        return sentences

    def _group_sentences_into_chunks(self, sentences: List[str]) -> List[TextChunk]:
        """
        Group sentences into chunks based on token count.

        Args:
            sentences: List of sentences

        Returns:
            List of TextChunk objects
        """
        chunks = []
        current_chunk_text = []
        current_chunk_tokens = 0
        start_index = 0

        for i, sentence in enumerate(sentences):
            sentence_tokens = len(self.encoding.encode(sentence))

            # If single sentence exceeds chunk size, create it as its own chunk
            if sentence_tokens > self.chunk_size:
                # Save current chunk if any
                if current_chunk_text:
                    chunk_text = ' '.join(current_chunk_text)
                    chunk = TextChunk(chunk_text, start_index, i)
                    chunk.token_count = current_chunk_tokens
                    chunks.append(chunk)

                # Add large sentence as single chunk
                chunk = TextChunk(sentence, i, i + 1)
                chunk.token_count = sentence_tokens
                chunks.append(chunk)

                # Reset
                current_chunk_text = []
                current_chunk_tokens = 0
                start_index = i + 1
                continue

            # Check if adding this sentence would exceed chunk size
            if current_chunk_tokens + sentence_tokens > self.chunk_size and current_chunk_text:
                # Save current chunk
                chunk_text = ' '.join(current_chunk_text)
                chunk = TextChunk(chunk_text, start_index, i)
                chunk.token_count = current_chunk_tokens
                chunks.append(chunk)

                # Start new chunk with overlap
                overlap_text, overlap_tokens = self._get_overlap_text(current_chunk_text)
                current_chunk_text = overlap_text
                current_chunk_tokens = overlap_tokens
                start_index = i

            # Add sentence to current chunk
            current_chunk_text.append(sentence)
            current_chunk_tokens += sentence_tokens

        # Add final chunk if any
        if current_chunk_text:
            chunk_text = ' '.join(current_chunk_text)
            chunk = TextChunk(chunk_text, start_index, len(sentences))
            chunk.token_count = current_chunk_tokens
            chunks.append(chunk)

        return chunks

    def _get_overlap_text(self, chunk_sentences: List[str]) -> tuple[List[str], int]:
        """
        Get overlap text from end of previous chunk.

        Args:
            chunk_sentences: Sentences from previous chunk

        Returns:
            Tuple of (overlap sentences, overlap token count)
        """
        overlap_sentences = []
        overlap_tokens = 0

        # Take sentences from the end until we reach overlap size
        for sentence in reversed(chunk_sentences):
            sentence_tokens = len(self.encoding.encode(sentence))
            if overlap_tokens + sentence_tokens > self.chunk_overlap:
                break
            overlap_sentences.insert(0, sentence)
            overlap_tokens += sentence_tokens

        return overlap_sentences, overlap_tokens

    def _restore_preserved_blocks(
        self,
        chunks: List[TextChunk],
        preserved_blocks: dict
    ) -> List[TextChunk]:
        """
        Restore code blocks and tables in chunks.

        Args:
            chunks: List of chunks with placeholders
            preserved_blocks: Dict mapping placeholders to original content

        Returns:
            List of chunks with restored content
        """
        for chunk in chunks:
            for placeholder, original in preserved_blocks.items():
                chunk.text = chunk.text.replace(placeholder, original)
            # Recalculate token count with restored content
            chunk.token_count = len(self.encoding.encode(chunk.text))

        return chunks

    def count_tokens(self, text: str) -> int:
        """
        Count tokens in text.

        Args:
            text: Input text

        Returns:
            Number of tokens
        """
        return len(self.encoding.encode(text))
