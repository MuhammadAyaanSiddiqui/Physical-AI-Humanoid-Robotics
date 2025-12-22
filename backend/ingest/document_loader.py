"""
Document loader for reading Markdown files from the docs directory.
"""

import os
from pathlib import Path
from typing import List, Dict, Optional
import re
import yaml


class MarkdownDocument:
    """Represents a loaded Markdown document with metadata."""

    def __init__(
        self,
        file_path: str,
        content: str,
        frontmatter: Optional[Dict] = None,
        relative_path: str = ""
    ):
        self.file_path = file_path
        self.content = content
        self.frontmatter = frontmatter or {}
        self.relative_path = relative_path

    def __repr__(self):
        return f"MarkdownDocument(file_path='{self.file_path}', content_length={len(self.content)})"


class DocumentLoader:
    """Loads Markdown documents from a directory."""

    def __init__(self, docs_directory: str):
        """
        Initialize the document loader.

        Args:
            docs_directory: Path to the docs directory
        """
        self.docs_directory = Path(docs_directory).resolve()
        if not self.docs_directory.exists():
            raise ValueError(f"Docs directory does not exist: {self.docs_directory}")

    def load_documents(self) -> List[MarkdownDocument]:
        """
        Load all Markdown documents from the docs directory.

        Returns:
            List of MarkdownDocument objects

        Excludes:
            - node_modules/
            - build/
            - .docusaurus/
            - Hidden files (starting with .)
        """
        documents = []
        exclude_dirs = {'node_modules', 'build', '.docusaurus', '.git'}

        for root, dirs, files in os.walk(self.docs_directory):
            # Filter out excluded directories
            dirs[:] = [d for d in dirs if d not in exclude_dirs and not d.startswith('.')]

            for file in files:
                if file.endswith(('.md', '.mdx')) and not file.startswith('.'):
                    file_path = Path(root) / file
                    try:
                        doc = self._load_single_document(file_path)
                        if doc:
                            documents.append(doc)
                    except Exception as e:
                        print(f"Warning: Failed to load {file_path}: {e}")
                        continue

        return documents

    def _load_single_document(self, file_path: Path) -> Optional[MarkdownDocument]:
        """
        Load a single Markdown document.

        Args:
            file_path: Path to the markdown file

        Returns:
            MarkdownDocument object or None if file is empty
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        if not content.strip():
            return None

        # Extract frontmatter if present
        frontmatter, body = self._extract_frontmatter(content)

        # Calculate relative path from docs directory
        relative_path = str(file_path.relative_to(self.docs_directory))

        return MarkdownDocument(
            file_path=str(file_path),
            content=body,
            frontmatter=frontmatter,
            relative_path=relative_path
        )

    def _extract_frontmatter(self, content: str) -> tuple[Dict, str]:
        """
        Extract YAML frontmatter from Markdown content.

        Args:
            content: Raw markdown content

        Returns:
            Tuple of (frontmatter dict, body content)
        """
        # Match frontmatter pattern: ---\n...\n---
        pattern = r'^---\s*\n(.*?)\n---\s*\n(.*)$'
        match = re.match(pattern, content, re.DOTALL)

        if match:
            try:
                frontmatter_yaml = match.group(1)
                body = match.group(2)
                frontmatter = yaml.safe_load(frontmatter_yaml) or {}
                return frontmatter, body
            except yaml.YAMLError:
                # If YAML parsing fails, treat entire content as body
                return {}, content
        else:
            return {}, content

    def get_document_count(self) -> int:
        """
        Get count of markdown files without loading them.

        Returns:
            Number of markdown files
        """
        count = 0
        exclude_dirs = {'node_modules', 'build', '.docusaurus', '.git'}

        for root, dirs, files in os.walk(self.docs_directory):
            dirs[:] = [d for d in dirs if d not in exclude_dirs and not d.startswith('.')]
            count += sum(1 for f in files if f.endswith(('.md', '.mdx')) and not f.startswith('.'))

        return count
