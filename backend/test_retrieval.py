"""
Test script to verify Qdrant retrieval is working properly.
"""

import requests
import json

BASE_URL = "http://localhost:8000"

def test_retrieval():
    """Test retrieval and display detailed results."""
    print("=" * 80)
    print("RAG Retrieval Verification Test")
    print("=" * 80)

    # 1. Create a session
    print("\n1. Creating session...")
    response = requests.post(f"{BASE_URL}/api/v1/session")
    session_data = response.json()
    session_id = session_data["session_id"]
    print(f"Session created: {session_id}")

    # 2. Test query
    test_queries = [
        "What is ROS2?",
        "How do I install ROS2?",
        "What is Isaac Sim?",
        "Explain URDF"
    ]

    for i, question in enumerate(test_queries, 1):
        print(f"\n{'=' * 80}")
        print(f"Test Query {i}: {question}")
        print("=" * 80)

        chat_request = {
            "session_id": session_id,
            "question": question,
            "mode": "full_book",
            "selected_text": None
        }

        response = requests.post(f"{BASE_URL}/api/v1/chat", json=chat_request)

        if response.status_code == 200:
            data = response.json()

            print(f"\n[SUCCESS] Status: {response.status_code} OK")
            print(f"\n[ANSWER]")
            print(f"{data['content']}")

            if data.get('citations'):
                print(f"\n[CITATIONS] {len(data['citations'])} sources:")
                for idx, citation in enumerate(data['citations'], 1):
                    print(f"  {idx}. Section: {citation['section']}")
                    print(f"     File: {citation['file']}")
                    print(f"     URL: {citation['url']}")
                    print()
            else:
                print("\n[WARNING] No citations (no relevant content found)")
        else:
            print(f"\n[ERROR] Status: {response.status_code}")
            print(f"Response: {response.text}")

        print()

    print("=" * 80)
    print("Test completed!")
    print("=" * 80)

if __name__ == "__main__":
    try:
        test_retrieval()
    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to API server.")
        print("Make sure the server is running: cd backend && python -m uvicorn src.main:app --host 0.0.0.0 --port 8000")
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
