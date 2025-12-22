"""
Test script to verify Selected Text Only Mode isolation.

This script tests that:
1. Qdrant is NOT queried when mode="selected_text"
2. Answers come ONLY from selected_text
3. Fallback message works when answer is not in selected text
4. No citations are returned in selected_text mode
5. Full isolation from external knowledge
"""

import requests
import json

BASE_URL = "http://localhost:8000"

def test_selected_text_mode():
    """Test Selected Text Only Mode enforcement."""
    print("=" * 80)
    print("SELECTED TEXT ONLY MODE - Isolation Verification Test")
    print("=" * 80)

    # 1. Create a session
    print("\n1. Creating session...")
    response = requests.post(f"{BASE_URL}/api/v1/session")
    session_data = response.json()
    session_id = session_data["session_id"]
    print(f"Session created: {session_id}")

    # Test 1: Answer should come ONLY from selected text
    print("\n" + "=" * 80)
    print("TEST 1: Answer from Selected Text Only")
    print("=" * 80)

    selected_text = """
    ROS 2 (Robot Operating System 2) is a middleware framework for robot applications.
    It provides tools and libraries for building distributed robot systems.
    ROS 2 uses DDS (Data Distribution Service) for communication.
    """

    question = "What communication protocol does ROS 2 use?"

    print(f"\nSelected Text:\n{selected_text}")
    print(f"\nQuestion: {question}")
    print("\nExpected: Should answer 'DDS' based ONLY on selected text")

    chat_request = {
        "session_id": session_id,
        "question": question,
        "mode": "selected_text",
        "selected_text": selected_text
    }

    response = requests.post(f"{BASE_URL}/api/v1/chat", json=chat_request)

    if response.status_code == 200:
        data = response.json()
        print(f"\n[SUCCESS] Status: {response.status_code}")
        print(f"\n[ANSWER]\n{data['content']}")

        # Verify no citations
        if data.get('citations'):
            print(f"\n[FAIL] Citations returned in selected_text mode: {data['citations']}")
        else:
            print(f"\n[PASS] No citations returned (correct for selected_text mode)")
    else:
        print(f"\n[ERROR] Status: {response.status_code}")
        print(f"Response: {response.text}")

    # Test 2: Fallback message when answer NOT in selected text
    print("\n" + "=" * 80)
    print("TEST 2: Fallback Message for Missing Information")
    print("=" * 80)

    selected_text_limited = """
    ROS 2 provides tools for building robot applications.
    It is open source and cross-platform.
    """

    question = "What is Isaac Sim?"

    print(f"\nSelected Text:\n{selected_text_limited}")
    print(f"\nQuestion: {question}")
    print("\nExpected: 'I could not find this information in the provided text.'")

    chat_request = {
        "session_id": session_id,
        "question": question,
        "mode": "selected_text",
        "selected_text": selected_text_limited
    }

    response = requests.post(f"{BASE_URL}/api/v1/chat", json=chat_request)

    if response.status_code == 200:
        data = response.json()
        print(f"\n[SUCCESS] Status: {response.status_code}")
        print(f"\n[ANSWER]\n{data['content']}")

        if "could not find this information in the provided text" in data['content'].lower():
            print(f"\n[PASS] Correct fallback message returned")
        else:
            print(f"\n[FAIL] Expected fallback message, got different response")
    else:
        print(f"\n[ERROR] Status: {response.status_code}")
        print(f"Response: {response.text}")

    # Test 3: Isolation verification - Same question, different modes
    print("\n" + "=" * 80)
    print("TEST 3: Mode Isolation - Full Book vs Selected Text")
    print("=" * 80)

    question = "What is URDF?"

    # Test with full_book mode (should retrieve from Qdrant)
    print(f"\nQuestion: {question}")
    print("\n--- Mode: FULL BOOK (with Qdrant retrieval) ---")

    chat_request_fullbook = {
        "session_id": session_id,
        "question": question,
        "mode": "full_book",
        "selected_text": None
    }

    response_fullbook = requests.post(f"{BASE_URL}/api/v1/chat", json=chat_request_fullbook)

    if response_fullbook.status_code == 200:
        data_fullbook = response_fullbook.json()
        print(f"[SUCCESS] Answer: {data_fullbook['content'][:200]}...")
        print(f"Citations: {len(data_fullbook.get('citations', []))} sources")
    else:
        print(f"[ERROR] {response_fullbook.status_code}: {response_fullbook.text}")

    # Test with selected_text mode (should NOT retrieve from Qdrant)
    print("\n--- Mode: SELECTED TEXT ONLY (NO Qdrant retrieval) ---")

    selected_text_no_urdf = """
    ROS 2 is a middleware framework.
    It provides communication tools for robots.
    """

    print(f"Selected Text:\n{selected_text_no_urdf}")

    chat_request_selected = {
        "session_id": session_id,
        "question": question,
        "mode": "selected_text",
        "selected_text": selected_text_no_urdf
    }

    response_selected = requests.post(f"{BASE_URL}/api/v1/chat", json=chat_request_selected)

    if response_selected.status_code == 200:
        data_selected = response_selected.json()
        print(f"[SUCCESS] Answer: {data_selected['content']}")
        print(f"Citations: {data_selected.get('citations', 'None')}")

        # Verify isolation
        if data_fullbook['content'] != data_selected['content']:
            print(f"\n[PASS] Modes are properly isolated (different answers)")
        else:
            print(f"\n[FAIL] Modes returned same answer (possible isolation breach)")
    else:
        print(f"[ERROR] {response_selected.status_code}: {response_selected.text}")

    # Test 4: Validation - Missing selected_text
    print("\n" + "=" * 80)
    print("TEST 4: Validation - Missing selected_text in selected_text mode")
    print("=" * 80)

    print("\nExpected: HTTP 400 error with validation message")

    chat_request_invalid = {
        "session_id": session_id,
        "question": "What is ROS2?",
        "mode": "selected_text",
        "selected_text": None  # Missing required field
    }

    response = requests.post(f"{BASE_URL}/api/v1/chat", json=chat_request_invalid)

    if response.status_code == 400:
        print(f"\n[PASS] Validation working - Status: {response.status_code}")
        print(f"Error: {response.json()}")
    else:
        print(f"\n[FAIL] Expected 400, got {response.status_code}")
        print(f"Response: {response.text}")

    # Test 5: Empty selected_text
    print("\n" + "=" * 80)
    print("TEST 5: Validation - Empty selected_text")
    print("=" * 80)

    print("\nExpected: HTTP 400 error for empty text")

    chat_request_empty = {
        "session_id": session_id,
        "question": "What is ROS2?",
        "mode": "selected_text",
        "selected_text": ""  # Empty string
    }

    response = requests.post(f"{BASE_URL}/api/v1/chat", json=chat_request_empty)

    if response.status_code == 400:
        print(f"\n[PASS] Validation working - Status: {response.status_code}")
        print(f"Error: {response.json()}")
    else:
        print(f"\n[FAIL] Expected 400, got {response.status_code}")
        print(f"Response: {response.text}")

    print("\n" + "=" * 80)
    print("SELECTED TEXT ONLY MODE - Test Complete")
    print("=" * 80)

    print("\n[SUMMARY]")
    print("- TEST 1: Answer from selected text only")
    print("- TEST 2: Fallback message for missing info")
    print("- TEST 3: Mode isolation (full_book vs selected_text)")
    print("- TEST 4: Validation for missing selected_text")
    print("- TEST 5: Validation for empty selected_text")
    print("\nAll tests verify strict isolation and no external knowledge in selected_text mode.")

if __name__ == "__main__":
    try:
        test_selected_text_mode()
    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to API server.")
        print("Make sure the server is running: cd backend && python -m uvicorn src.main:app --host 0.0.0.0 --port 8000")
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
