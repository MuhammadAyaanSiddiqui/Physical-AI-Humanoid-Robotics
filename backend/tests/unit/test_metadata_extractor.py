"""
Unit tests for the metadata extractor.
"""

import sys
from pathlib import Path

# Add parent directories to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from ingest.metadata_extractor import MetadataExtractor


def test_extract_chapter_from_h1():
    """Test extracting chapter from H1 heading."""
    extractor = MetadataExtractor()

    content = """
# Module 1: Introduction to ROS2

This is the introduction text.
"""

    metadata = extractor.extract_metadata(
        content=content,
        file_path="/path/to/file.md",
        relative_path="module-1/intro.md",
        frontmatter={}
    )

    assert metadata.chapter == "Module 1: Introduction to ROS2"
    print(f"Extracted chapter from H1: {metadata.chapter}")


def test_extract_chapter_from_frontmatter():
    """Test extracting chapter from frontmatter."""
    extractor = MetadataExtractor()

    content = """
Some content without H1.
"""

    frontmatter = {
        'title': 'Custom Title from Frontmatter'
    }

    metadata = extractor.extract_metadata(
        content=content,
        file_path="/path/to/file.md",
        relative_path="module-1/intro.md",
        frontmatter=frontmatter
    )

    assert metadata.chapter == "Custom Title from Frontmatter"
    print(f"Extracted chapter from frontmatter: {metadata.chapter}")


def test_extract_headings():
    """Test extracting headings hierarchy."""
    extractor = MetadataExtractor()

    content = """
# Main Title

## Section 1

Some content here.

### Subsection 1.1

More content.

## Section 2

Final content.
"""

    metadata = extractor.extract_metadata(
        content=content,
        file_path="/path/to/file.md",
        relative_path="test.md",
        frontmatter={}
    )

    assert len(metadata.headings) == 4
    assert metadata.headings[0]['level'] == 1
    assert metadata.headings[0]['text'] == "Main Title"
    assert metadata.headings[1]['level'] == 2
    assert metadata.headings[1]['text'] == "Section 1"

    print(f"Extracted {len(metadata.headings)} headings")
    for heading in metadata.headings:
        print(f"  H{heading['level']}: {heading['text']} (#{heading['anchor']})")


def test_create_anchor():
    """Test anchor creation from heading text."""
    extractor = MetadataExtractor()

    test_cases = [
        ("Getting Started", "getting-started"),
        ("What is ROS2?", "what-is-ros2"),
        ("Installation & Setup", "installation-setup"),
        ("API Reference", "api-reference"),
    ]

    for heading_text, expected_anchor in test_cases:
        anchor = extractor._create_anchor(heading_text)
        assert anchor == expected_anchor, f"Expected '{expected_anchor}', got '{anchor}'"
        print(f"'{heading_text}' → '#{anchor}'")


def test_get_url_path():
    """Test URL path generation."""
    extractor = MetadataExtractor()

    metadata = extractor.extract_metadata(
        content="# Test",
        file_path="/full/path/docs/module-1/intro.md",
        relative_path="module-1/intro.md",
        frontmatter={}
    )

    url_path = metadata.get_url_path()
    assert url_path == "/module-1/intro"
    print(f"URL path: {url_path}")

    url_path_with_anchor = metadata.get_url_path("getting-started")
    assert url_path_with_anchor == "/module-1/intro#getting-started"
    print(f"URL path with anchor: {url_path_with_anchor}")


def test_infer_doc_type():
    """Test document type inference."""
    extractor = MetadataExtractor()

    test_cases = [
        ("module-1/tutorial.md", "tutorial"),
        ("api/reference.md", "reference"),
        ("guides/setup.md", "guide"),
        ("blog/post.md", "blog"),
        ("docs/other.md", "documentation"),
    ]

    for relative_path, expected_type in test_cases:
        doc_type = extractor._infer_doc_type(relative_path)
        assert doc_type == expected_type, f"Expected '{expected_type}', got '{doc_type}'"
        print(f"'{relative_path}' → type: {doc_type}")


if __name__ == "__main__":
    print("Running metadata extractor unit tests...")
    print("=" * 80)

    test_extract_chapter_from_h1()
    print()

    test_extract_chapter_from_frontmatter()
    print()

    test_extract_headings()
    print()

    test_create_anchor()
    print()

    test_get_url_path()
    print()

    test_infer_doc_type()
    print()

    print("=" * 80)
    print("All tests passed!")
