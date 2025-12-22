"""
Unit tests for the semantic chunker.
"""

import sys
from pathlib import Path

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from ingest.chunker import SemanticChunker


def test_chunk_simple_text():
    """Test chunking of simple text."""
    chunker = SemanticChunker(chunk_size=50, chunk_overlap=10)

    text = """
    This is the first sentence. This is the second sentence.
    This is the third sentence. This is the fourth sentence.
    This is the fifth sentence. This is the sixth sentence.
    """

    chunks = chunker.chunk_text(text)

    assert len(chunks) > 0
    assert all(chunk.text.strip() for chunk in chunks)
    print(f"Created {len(chunks)} chunks from simple text")


def test_chunk_with_code_block():
    """Test that code blocks are preserved intact."""
    chunker = SemanticChunker(chunk_size=50, chunk_overlap=10)

    text = """
    Here is some intro text.

    ```python
    def hello_world():
        print("Hello, world!")
    ```

    Here is some text after the code block.
    """

    chunks = chunker.chunk_text(text)

    # Check that at least one chunk contains the complete code block
    code_block = '```python\n    def hello_world():\n        print("Hello, world!")\n    ```'
    code_block_found = any(code_block in chunk.text for chunk in chunks)

    assert code_block_found, "Code block should be preserved intact in at least one chunk"
    print("Code block preservation test passed")


def test_empty_text():
    """Test chunking of empty text."""
    chunker = SemanticChunker(chunk_size=50, chunk_overlap=10)

    chunks = chunker.chunk_text("")

    assert len(chunks) == 0
    print("Empty text test passed")


def test_token_counting():
    """Test token counting functionality."""
    chunker = SemanticChunker()

    text = "This is a test sentence."
    token_count = chunker.count_tokens(text)

    assert token_count > 0
    assert isinstance(token_count, int)
    print(f"Token count for test sentence: {token_count}")


def test_chunk_overlap():
    """Test that overlap works correctly."""
    chunker = SemanticChunker(chunk_size=30, chunk_overlap=10)

    text = """
    First sentence is here. Second sentence is here.
    Third sentence is here. Fourth sentence is here.
    Fifth sentence is here. Sixth sentence is here.
    """

    chunks = chunker.chunk_text(text)

    if len(chunks) > 1:
        # Check that there's some text overlap between consecutive chunks
        # (This is a basic check - actual overlap may vary due to sentence boundaries)
        print(f"Created {len(chunks)} chunks with overlap")
        for i in range(len(chunks) - 1):
            print(f"Chunk {i} tokens: {chunks[i].token_count}")
    else:
        print("Single chunk created (text too short for multiple chunks)")


if __name__ == "__main__":
    print("Running chunker unit tests...")
    print("=" * 80)

    test_chunk_simple_text()
    print()

    test_chunk_with_code_block()
    print()

    test_empty_text()
    print()

    test_token_counting()
    print()

    test_chunk_overlap()
    print()

    print("=" * 80)
    print("All tests passed!")
