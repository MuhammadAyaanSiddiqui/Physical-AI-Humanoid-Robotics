"""
Simple test script for the RAG chatbot API.
"""

import requests
import json

BASE_URL = "http://localhost:8000"

def test_api():
    """Test the API endpoints."""
    print("=" * 80)
    print("RAG Chatbot API Test")
    print("=" * 80)

    # 1. Test health check
    print("\n1. Testing health check...")
    response = requests.get(f"{BASE_URL}/api/v1/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

    # 2. Create a new session
    print("\n2. Creating new session...")
    response = requests.post(f"{BASE_URL}/api/v1/session")
    print(f"Status: {response.status_code}")
    session_data = response.json()
    print(f"Response: {json.dumps(session_data, indent=2)}")
    session_id = session_data["session_id"]

    # 3. Send a chat message (Full Book Mode)
    print("\n3. Sending chat message (Full Book Mode)...")
    chat_request = {
        "session_id": session_id,
        "question": "What is ROS2?",
        "mode": "full_book",
        "selected_text": None
    }
    response = requests.post(f"{BASE_URL}/api/v1/chat", json=chat_request)
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        chat_response = response.json()
        print(f"Answer: {chat_response['content'][:200]}...")
        citations = chat_response.get('citations')
        if citations:
            print(f"Citations: {len(citations)} sources")
        else:
            print("Citations: None (no relevant content found)")
    else:
        print(f"Error: {response.text}")

    # 4. Get chat history
    print("\n4. Getting chat history...")
    response = requests.get(f"{BASE_URL}/api/v1/chat/history/{session_id}")
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        history = response.json()
        print(f"Total messages: {history['total_count']}")
        for msg in history['messages']:
            print(f"- [{msg['role']}]: {msg['content'][:50]}...")

    print("\n" + "=" * 80)
    print("Test completed!")
    print("=" * 80)

if __name__ == "__main__":
    try:
        test_api()
    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to API server.")
        print("Make sure the server is running: python backend/src/main.py")
    except Exception as e:
        print(f"Error: {e}")
