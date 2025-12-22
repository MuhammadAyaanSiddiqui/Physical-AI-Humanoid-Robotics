"""
Metadata extractor for extracting headings, sections, and URL paths from Markdown.
"""

import re
from typing import List, Dict, Optional
from pathlib import Path
from markdown_it import MarkdownIt


class DocumentMetadata:
    """Metadata extracted from a Markdown document."""

    def __init__(
        self,
        file_path: str,
        relative_path: str,
        chapter: str,
        headings: List[Dict],
        url_base: str = ""
    ):
        self.file_path = file_path
        self.relative_path = relative_path
        self.chapter = chapter
        self.headings = headings  # List of {level, text, anchor}
        self.url_base = url_base

    def get_section_hierarchy(self, chunk_start_index: int, chunk_end_index: int, full_text: str) -> str:
        """
        Get section hierarchy for a chunk based on headings.

        Args:
            chunk_start_index: Start character index of chunk in document
            chunk_end_index: End character index of chunk in document
            full_text: Full document text

        Returns:
            Section hierarchy string (e.g., "Introduction > Getting Started")
        """
        # Find headings that appear before this chunk
        relevant_headings = []

        for heading in self.headings:
            heading_pos = full_text.find(heading['text'], 0)
            if heading_pos != -1 and heading_pos < chunk_start_index:
                relevant_headings.append(heading)

        if not relevant_headings:
            return self.chapter

        # Build hierarchy from most recent headings of each level
        hierarchy = {}
        for heading in relevant_headings:
            level = heading['level']
            if level not in hierarchy or heading in relevant_headings:
                hierarchy[level] = heading['text']

        # Build hierarchy string (H1 > H2 > H3...)
        sorted_levels = sorted(hierarchy.keys())
        section_parts = [hierarchy[level] for level in sorted_levels if level > 1]

        if section_parts:
            return " > ".join(section_parts)
        else:
            return self.chapter

    def get_url_path(self, heading_anchor: Optional[str] = None) -> str:
        """
        Get URL path for this document or a specific heading.

        Args:
            heading_anchor: Optional heading anchor

        Returns:
            URL path (e.g., "/module-1-ros2/introduction#getting-started")
        """
        # Convert file path to URL path
        # Remove .md/.mdx extension and convert to URL format
        path = Path(self.relative_path)
        path_parts = list(path.parts)

        # Remove file extension
        if path_parts:
            filename = path_parts[-1]
            path_parts[-1] = Path(filename).stem

        # Join with slashes
        url_path = "/" + "/".join(path_parts)

        # Add anchor if provided
        if heading_anchor:
            url_path += f"#{heading_anchor}"

        return url_path


class MetadataExtractor:
    """Extracts metadata from Markdown documents."""

    def __init__(self):
        self.md_parser = MarkdownIt()

    def extract_metadata(
        self,
        content: str,
        file_path: str,
        relative_path: str,
        frontmatter: Dict
    ) -> DocumentMetadata:
        """
        Extract metadata from a Markdown document.

        Args:
            content: Markdown content (without frontmatter)
            file_path: Absolute file path
            relative_path: Relative path from docs directory
            frontmatter: Parsed frontmatter dict

        Returns:
            DocumentMetadata object
        """
        # Extract chapter from frontmatter title or first H1
        chapter = self._extract_chapter(content, frontmatter)

        # Extract headings
        headings = self._extract_headings(content)

        return DocumentMetadata(
            file_path=file_path,
            relative_path=relative_path,
            chapter=chapter,
            headings=headings
        )

    def _extract_chapter(self, content: str, frontmatter: Dict) -> str:
        """
        Extract chapter name from frontmatter or first H1.

        Args:
            content: Markdown content
            frontmatter: Frontmatter dict

        Returns:
            Chapter name
        """
        # Try frontmatter title first
        if 'title' in frontmatter:
            return frontmatter['title']

        # Try sidebar_label
        if 'sidebar_label' in frontmatter:
            return frontmatter['sidebar_label']

        # Fall back to first H1
        h1_match = re.search(r'^#\s+(.+)$', content, re.MULTILINE)
        if h1_match:
            return h1_match.group(1).strip()

        # Default to file name
        return "Untitled"

    def _extract_headings(self, content: str) -> List[Dict]:
        """
        Extract all headings from Markdown content.

        Args:
            content: Markdown content

        Returns:
            List of heading dicts with {level, text, anchor}
        """
        headings = []

        # Use regex to find headings (# Header)
        heading_pattern = r'^(#{1,6})\s+(.+)$'

        for match in re.finditer(heading_pattern, content, re.MULTILINE):
            level = len(match.group(1))
            text = match.group(2).strip()
            anchor = self._create_anchor(text)

            headings.append({
                'level': level,
                'text': text,
                'anchor': anchor
            })

        return headings

    def _create_anchor(self, heading_text: str) -> str:
        """
        Create URL anchor from heading text (Docusaurus style).

        Args:
            heading_text: Heading text

        Returns:
            URL anchor (e.g., "getting-started")
        """
        # Convert to lowercase
        anchor = heading_text.lower()

        # Remove special characters except hyphens and alphanumeric
        anchor = re.sub(r'[^a-z0-9\s-]', '', anchor)

        # Replace spaces with hyphens
        anchor = re.sub(r'\s+', '-', anchor)

        # Remove multiple consecutive hyphens
        anchor = re.sub(r'-+', '-', anchor)

        # Strip leading/trailing hyphens
        anchor = anchor.strip('-')

        return anchor

    def get_chunk_metadata(
        self,
        chunk_text: str,
        chunk_index: int,
        document_metadata: DocumentMetadata,
        full_document_text: str
    ) -> Dict:
        """
        Get metadata for a specific chunk.

        Args:
            chunk_text: Chunk text
            chunk_index: Index of chunk in document
            document_metadata: Document metadata
            full_document_text: Full document text

        Returns:
            Metadata dict for the chunk
        """
        # Find chunk position in full document
        chunk_start = full_document_text.find(chunk_text)
        chunk_end = chunk_start + len(chunk_text) if chunk_start != -1 else 0

        # Get section hierarchy
        section = document_metadata.get_section_hierarchy(chunk_start, chunk_end, full_document_text)

        # Find nearest heading anchor
        heading_anchor = None
        for heading in reversed(document_metadata.headings):
            heading_pos = full_document_text.find(heading['text'], 0)
            if heading_pos != -1 and heading_pos <= chunk_start:
                heading_anchor = heading['anchor']
                break

        # Get URL path
        url_path = document_metadata.get_url_path(heading_anchor)

        # Infer doc type from path
        doc_type = self._infer_doc_type(document_metadata.relative_path)

        # Get heading level for this chunk
        heading_level = 0
        for heading in reversed(document_metadata.headings):
            heading_pos = full_document_text.find(heading['text'], 0)
            if heading_pos != -1 and heading_pos <= chunk_start:
                heading_level = heading['level']
                break

        return {
            'file_path': document_metadata.relative_path,
            'chapter': document_metadata.chapter,
            'section': section,
            'url_path': url_path,
            'doc_type': doc_type,
            'heading_level': heading_level,
            'chunk_index': chunk_index
        }

    def _infer_doc_type(self, relative_path: str) -> str:
        """
        Infer document type from file path.

        Args:
            relative_path: Relative file path

        Returns:
            Document type (tutorial, reference, guide, etc.)
        """
        path_lower = relative_path.lower()

        if 'tutorial' in path_lower or 'module' in path_lower:
            return 'tutorial'
        elif 'reference' in path_lower or 'api' in path_lower:
            return 'reference'
        elif 'guide' in path_lower:
            return 'guide'
        elif 'blog' in path_lower:
            return 'blog'
        else:
            return 'documentation'
